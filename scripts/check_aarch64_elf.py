#!/usr/bin/env python3
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
"""Verify `aarch64-linux` ELF64 binaries emitted by Rattle:
  1. Valid ELF64 little-endian static-PIE (`ET_DYN`, `EM_AARCH64`, zero `PT_INTERP`).
  2. Zero ARMv8.1 LSE atomic opcodes (`cas*`, `casp*`, `swp*`, `ldadd*`..`ldumin*`)
     so binaries run unmodified on ARMv8.0-A Cortex-A53 (Raspberry Pi Zero 2 W).
"""

import struct
import sys
from pathlib import Path


def is_lse_opcode(insn: int) -> str | None:
    # CAS / CASB / CASH / CASA / CASL / CASAL: xx001000 1L1Rs o0 11111 Rn Rt
    if (insn & 0x3FA0_7C00) == 0x08A0_7C00:
        return "cas*"
    # CASP / CASPA / CASPL / CASPAL: 0x001000 0L1Rs o0 11111 Rn Rt
    if (insn & 0xBFA0_7C00) == 0x0820_7C00:
        return "casp*"
    # LSE atomic memory ops (LDADD..LDUMIN, SWP, STADD..STUMIN):
    # size[31:30] 111000 A[23] R[22] 1 Rs[20:16] o3[15] opc[14:12] 00 Rn[9:5] Rt[4:0]
    if (insn & 0x3F20_0C00) == 0x3820_0000:
        o3_opc = (insn >> 12) & 0xF
        if o3_opc <= 8:
            return "swp*" if o3_opc == 8 else "ld*/st* (LSE)"
    return None


def inspect_elf(path: Path) -> None:
    data = path.read_bytes()
    if data[:4] != b"\x7fELF":
        raise SystemExit(f"{path}: not an ELF binary")
    ei_class, ei_data = data[4], data[5]
    if ei_class != 2 or ei_data != 1:
        raise SystemExit(f"{path}: expected ELF64 little-endian (got class={ei_class}, data={ei_data})")

    e_type, e_machine = struct.unpack_from("<HH", data, 16)
    e_phoff = struct.unpack_from("<Q", data, 32)[0]
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 54)

    if e_type != 3:
        raise SystemExit(f"{path}: expected ET_DYN (PIE=3), got {e_type}")
    if e_machine != 183:
        raise SystemExit(f"{path}: expected EM_AARCH64 (183), got {e_machine}")

    has_interp = False
    exec_bytes = 0
    lse_hits: list[tuple[int, int, str]] = []
    ldxr_count = 0

    for i in range(e_phnum):
        p_type, p_flags, p_offset, p_vaddr, _, p_filesz, _, _ = struct.unpack_from(
            "<IIQQQQQQ", data, e_phoff + i * e_phentsize
        )
        if p_type == 3:  # PT_INTERP
            has_interp = True
        if p_type == 1 and (p_flags & 1):  # PT_LOAD + PF_X
            seg = data[p_offset : p_offset + p_filesz]
            exec_bytes += len(seg)
            for off in range(0, len(seg) - 3, 4):
                (insn,) = struct.unpack_from("<I", seg, off)
                hit = is_lse_opcode(insn)
                if hit is not None:
                    lse_hits.append((p_vaddr + off, insn, hit))
                # Count ARMv8.0-A LL/SC atomics (LDXR/LDAXR/STXR/STLXR) for confirmation
                if (insn & 0x3FA0_0000) == 0x0800_0000 and ((insn >> 22) & 1 == 1 or (insn >> 23) & 1 == 0):
                    if (insn & 0x3FE0_7C00) in (0x085F_7C00, 0x085F_FC00):
                        ldxr_count += 1

    if has_interp:
        raise SystemExit(f"{path}: FAIL — contains PT_INTERP (not static-PIE)")
    if lse_hits:
        sample = ", ".join(f"{hex(a)}:{hex(w)}({k})" for a, w, k in lse_hits[:5])
        raise SystemExit(f"{path}: FAIL — found {len(lse_hits)} ARMv8.1 LSE opcodes: {sample}")

    print(
        f"[elf-check] PASS {path.name}: ELF64 aarch64 static-PIE (0 PT_INTERP), "
        f"{exec_bytes // 4:,} exec insns, 0 LSE opcodes (ARMv8.0-A Cortex-A53 safe), "
        f"{ldxr_count} LL/SC ldxr/ldaxr insns"
    )


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("usage: check_aarch64_elf.py <binary>...")
    for arg in sys.argv[1:]:
        inspect_elf(Path(arg))


if __name__ == "__main__":
    main()
