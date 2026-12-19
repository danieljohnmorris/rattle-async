#!/usr/bin/env python3
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
"""AnTT formal verification & negative-mutation driver for `rattle-async`.

Reuses the local self-hosted Rattle compiler + embedded `libantt_facade.dylib`
(via `rattle/bootstrap/macos/prove_macos.py`) to:
  1. Prove standalone `#![total]` core theorems (`0 axioms`, `0 holes`).
  2. Emit verified executables via `rattle verdict` for `arm64-macos`, `aarch64-linux`,
     and `x86_64-linux`.
  3. Run automated negative proof checks (mutate invariants/code and assert AnTT
     rejects the broken theorem with exit code != 0 and emits no executable).
"""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RATTLE_ROOT = Path(os.environ.get("RATTLE_ROOT", "/Users/dan/code/rattle"))


def run_prove(
    source: Path,
    proof: Path,
    output: Path,
    crate_name: str,
    target: str,
    rattle_root: Path,
    threads: int,
    expect_fail: bool = False,
) -> bool:
    prove_script = rattle_root / "rattle" / "bootstrap" / "macos" / "prove_macos.py"
    rattle_bin = rattle_root / "build" / "rattle"
    logic_cache = rattle_root / "build" / "logic-cache"
    work_dir = ROOT / "build" / "verify" / f"{crate_name}-{target}"
    work_dir.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()

    cmd = [
        sys.executable,
        str(prove_script),
        "--rattle",
        str(rattle_bin),
        "--logic-cache",
        str(logic_cache),
        "--work",
        str(work_dir),
        "--crate-name",
        crate_name,
        "--target",
        target,
        "-j",
        str(threads),
        "--proof",
        f"Lib.antt={proof.resolve()}",
        str(source.resolve()),
        str(output.resolve()),
    ]
    res = subprocess.run(cmd, capture_output=expect_fail, text=True)
    if expect_fail:
        rejected = res.returncode != 0 and not output.exists()
        if rejected:
            print(f"[negative-proof] PASS: AnTT rejected mutated `{crate_name}` (exit={res.returncode}, no binary emitted)")
            return True
        print(f"[negative-proof] FAIL: AnTT unexpectedly accepted mutated `{crate_name}`!", file=sys.stderr)
        print(res.stdout, file=sys.stderr)
        print(res.stderr, file=sys.stderr)
        return False

    if res.returncode != 0:
        raise SystemExit(res.returncode)
    return True


def run_negative_suite(source: Path, proof: Path, crate_name: str, rattle_root: Path, threads: int) -> None:
    text = source.read_text(encoding="utf-8")
    mutations = [
        (
            "lost-wakeup-during-poll",
            "Transition { next: STATE_NOTIFIED, flag: 0 }",
            "Transition { next: STATE_POLLING, flag: 0 }",
        ),
        (
            "ring-push-off-by-one",
            "RingPush { next: RingState { head, len: len + 1, cap }, slot, ok: 1 }",
            "RingPush { next: RingState { head, len: len, cap }, slot, ok: 1 }",
        ),
        (
            "deadline-underflow-guard",
            "if deadline_ms <= now_ms { 0 } else { deadline_ms - now_ms }",
            "if deadline_ms < now_ms { 1 } else { deadline_ms - now_ms }",
        ),
    ]
    with tempfile.TemporaryDirectory(prefix="rattle-async-neg-") as tmp:
        tmp_dir = Path(tmp)
        for label, old, new in mutations:
            if old not in text:
                raise SystemExit(f"[negative-proof] pattern not found for {label}: {old!r}")
            mutated = tmp_dir / f"{label}.rt"
            mutated.write_text(text.replace(old, new, 1), encoding="utf-8")
            out_bin = tmp_dir / f"{label}.bin"
            print(f"[negative-proof] testing mutation `{label}` ...", flush=True)
            ok = run_prove(mutated, proof, out_bin, crate_name, "arm64-macos", rattle_root, threads, expect_fail=True)
            if not ok:
                raise SystemExit(1)
    print("[negative-proof] ALL 3 NEGATIVE MUTATIONS REJECTED BY AnTT!")


def main() -> None:
    ap = argparse.ArgumentParser(description="Formally prove rattle-async core with AnTT")
    ap.add_argument("--source", type=Path, default=ROOT / "crates/core/tests/verify_core.rt")
    ap.add_argument("--proof", type=Path, default=ROOT / "crates/core/tests/proofs.antt")
    ap.add_argument("--crate-name", default="rattle_async_verify_core")
    ap.add_argument("--target", default="arm64-macos", choices=["arm64-macos", "aarch64-linux", "arm64-linux", "x86_64-linux"])
    ap.add_argument("-o", "--output", type=Path, default=None)
    ap.add_argument("--negative", action="store_true", help="Run negative mutation proof tests")
    ap.add_argument("-j", "--threads", type=int, default=8)
    ap.add_argument("--rattle-root", type=Path, default=DEFAULT_RATTLE_ROOT)
    args = ap.parse_args()

    out = args.output or (ROOT / "build" / f"{args.crate_name}-{args.target}")
    run_prove(args.source, args.proof, out, args.crate_name, args.target, args.rattle_root, args.threads)
    if args.negative:
        run_negative_suite(args.source, args.proof, args.crate_name, args.rattle_root, args.threads)


if __name__ == "__main__":
    main()
