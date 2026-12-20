#!/usr/bin/env python3
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
"""Fast local & CI guardrail check for `rattle-async`.

Verifies:
  1. All TOML manifests (`Seed.toml`, `Rattle.toml`, `maraca.toml`) parse cleanly and match version.
  2. `MODULE.bazel` and all `crates/*/BUILD.bazel` exist.
  3. Plain `.rt` roots only (zero `.rs` files in `crates/` or `examples/`).
  4. Every crate under `crates/*/src/` stays strictly `<= 1,000 LOC`.
  5. Zero banned patterns (`Pin::new_unchecked`, `get_unchecked_mut`, `Waker::from_raw`, `RawWaker`,
     `sorry`, `admit`) in crate sources or AnTT proofs.
"""

import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CRATES = ["core", "sync", "channels", "metrics", "executor", "sim", "sim_net", "io", "reactor", "net", "dns", "fs", "rattle_async", "uring"]
MAX_CRATE_LOC = 1000
BANNED_RT_TOKENS = [
    "Pin::new_unchecked",
    "get_unchecked_mut",
    "Waker::from_raw",
    "RawWaker",
]
BANNED_ANTT_TOKENS = ["sorry", "admit", "postulate"]


def check_manifests() -> str:
    root_seed = tomllib.loads((ROOT / "Seed.toml").read_text(encoding="utf-8"))
    version = root_seed["seed"]["version"]
    manifests = [
        "Seed.toml",
        "Rattle.toml",
        "maraca.toml",
        "crates/core/Rattle.toml",
        "crates/core/maraca.toml",
    ] + [f"crates/{c}/Seed.toml" for c in CRATES]
    for rel in manifests:
        p = ROOT / rel
        if not p.exists():
            raise SystemExit(f"[ci] FAIL: missing manifest {rel}")
        data = tomllib.loads(p.read_text(encoding="utf-8"))
        if rel.endswith("Seed.toml"):
            assert data["seed"]["version"] == version, f"{rel} version mismatch"
            assert "toolchain" in data, f"{rel} missing [toolchain]"
        elif rel.endswith("Rattle.toml"):
            assert data["package"]["version"] == version, f"{rel} version mismatch"
        elif rel.endswith("maraca.toml"):
            assert data["seed"]["version"] == version, f"{rel} version mismatch"
    assert (ROOT / "rattlebell.json").exists(), "missing rattlebell.json"
    assert (ROOT / "snekpm.toml").exists(), "missing snekpm.toml"
    print(f"[ci] PASS: {len(manifests)} TOML manifests + rattlebell.json + snekpm.toml valid (version={version})")
    return version


def check_crates_and_budgets() -> None:
    if not (ROOT / "MODULE.bazel").exists():
        raise SystemExit("[ci] FAIL: missing MODULE.bazel")
    rs_files = list((ROOT / "crates").rglob("*.rs")) + list((ROOT / "examples").rglob("*.rs"))
    if rs_files:
        raise SystemExit(f"[ci] FAIL: found .rs files (must use plain .rt roots): {rs_files}")

    total_loc = 0
    for c in CRATES:
        cdir = ROOT / "crates" / c
        if not (cdir / "BUILD.bazel").exists():
            raise SystemExit(f"[ci] FAIL: missing crates/{c}/BUILD.bazel")
        if not (cdir / "src" / "lib.rt").exists():
            raise SystemExit(f"[ci] FAIL: missing crates/{c}/src/lib.rt")
        loc = 0
        for rt in sorted((cdir / "src").rglob("*.rt")):
            text = rt.read_text(encoding="utf-8")
            lines = text.splitlines()
            loc += len(lines)
            for idx, line in enumerate(lines, start=1):
                code = line.split("//", 1)[0]
                for tok in BANNED_RT_TOKENS:
                    if tok in code:
                        raise SystemExit(
                            f"[ci] FAIL: banned token {tok!r} in {rt.relative_to(ROOT)}:{idx}"
                        )
        if loc > MAX_CRATE_LOC:
            raise SystemExit(f"[ci] FAIL: crates/{c} is {loc} LOC (> {MAX_CRATE_LOC})")
        total_loc += loc
        print(f"[ci] PASS: crates/{c:<13} {loc:>4} / {MAX_CRATE_LOC} LOC")

    for antt in sorted((ROOT / "crates").rglob("*.antt")):
        text = antt.read_text(encoding="utf-8")
        for tok in BANNED_ANTT_TOKENS:
            for line in text.splitlines():
                stripped = line.split("--", 1)[0]
                if tok in stripped.split():
                    raise SystemExit(f"[ci] FAIL: banned proof token {tok!r} in {antt.relative_to(ROOT)}")
    print(f"[ci] PASS: all {len(CRATES)} crates <= {MAX_CRATE_LOC} LOC (total={total_loc} LOC), 0 banned tokens, 0 .rs roots")


def main() -> None:
    check_manifests()
    check_crates_and_budgets()


if __name__ == "__main__":
    main()
