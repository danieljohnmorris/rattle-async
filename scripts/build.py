#!/usr/bin/env python3
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
"""Cross-target zero-Bazel build driver for `rattle-async`.

Supports two modes:
  1. Fast incremental `arm64-link` (default for `arm64-macos` and `aarch64-linux` when
     precompiled stdlib `.interface`/`.rtc`/`.mir` exist in `$RATTLE_ROOT/build/stage_dev`):
     compiles ONLY `rattle-async` workspace crates + target binary in ~1-3 seconds!
  2. Whole-graph `rattle build --unproved` (for `x86_64-linux`, `-O3`, or `--full-rebuild`).
"""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RATTLE_ROOT = Path(os.environ.get("RATTLE_ROOT", "/Users/dan/code/rattle"))
DEFAULT_RATTLE_BIN = Path(os.environ.get("RATTLE_BIN", str(DEFAULT_RATTLE_ROOT / "build" / "rattle")))
LIBRARY_CRATES = "core,os,access,heap,global,alloc,std"
STD_ORDER = ["core", "os", "global", "access", "alloc", "heap", "std"]


def workspace_graph(layers: str) -> tuple[list[tuple[str, Path, list[str]]], list[str]]:
    """Return `(crates, app_deps)` where each crate is `(name, root_rt, deps)`."""
    crates_dir = ROOT / "crates"
    all_crates = [
        ("rattle_async_core", crates_dir / "core/src/lib.rt", ["core", "std"]),
        ("rattle_async_sync", crates_dir / "sync/src/lib.rt", ["core", "os", "std", "rattle_async_core"]),
        ("rattle_async_channels", crates_dir / "channels/src/lib.rt", ["core", "os", "std", "rattle_async_core"]),
        ("rattle_async_metrics", crates_dir / "metrics/src/lib.rt", ["core", "os", "std", "rattle_async_core"]),
        (
            "rattle_async_executor",
            crates_dir / "executor/src/lib.rt",
            ["core", "os", "std", "rattle_async_core", "rattle_async_sync", "rattle_async_metrics"],
        ),
        (
            "rattle_async_sim",
            crates_dir / "sim/src/lib.rt",
            ["core", "os", "std", "rattle_async_core", "rattle_async_sync", "rattle_async_executor"],
        ),
        (
            "rattle_async_sim_net",
            crates_dir / "sim_net/src/lib.rt",
            ["core", "os", "std", "rattle_async_core", "rattle_async_sim"],
        ),
        ("rattle_async_io", crates_dir / "io/src/lib.rt", ["core", "os", "std", "rattle_async_core"]),
        ("rattle_async_reactor", crates_dir / "reactor/src/lib.rt", ["core", "os", "std", "rattle_async_core"]),
        (
            "rattle_async_net",
            crates_dir / "net/src/lib.rt",
            ["core", "os", "std", "rattle_async_core", "rattle_async_reactor"],
        ),
        (
            "rattle_async_dns",
            crates_dir / "dns/src/lib.rt",
            ["core", "os", "std", "rattle_async_core", "rattle_async_reactor", "rattle_async_net"],
        ),
        (
            "rattle_async_fs",
            crates_dir / "fs/src/lib.rt",
            [
                "core",
                "os",
                "std",
                "rattle_async_core",
                "rattle_async_sync",
                "rattle_async_executor",
                "rattle_async_reactor",
                "rattle_async_net",
            ],
        ),
        (
            "rattle_async",
            crates_dir / "rattle_async/src/lib.rt",
            [
                "core",
                "os",
                "std",
                "rattle_async_core",
                "rattle_async_sync",
                "rattle_async_channels",
                "rattle_async_metrics",
                "rattle_async_executor",
                "rattle_async_sim",
                "rattle_async_sim_net",
                "rattle_async_io",
                "rattle_async_reactor",
                "rattle_async_net",
                "rattle_async_dns",
                "rattle_async_fs",
            ],
        ),
    ]
    uring_crate = (
        "rattle_async_uring",
        crates_dir / "uring/src/lib.rt",
        ["core", "os", "std", "rattle_async_core", "rattle_async_reactor"],
    )
    if layers == "none":
        return [], ["core", "os", "std"]
    if layers == "core":
        return all_crates[:1], ["core", "os", "std", "rattle_async_core"]
    if layers == "executor":
        return all_crates[:7], [
            "core",
            "os",
            "std",
            "rattle_async_core",
            "rattle_async_sync",
            "rattle_async_channels",
            "rattle_async_metrics",
            "rattle_async_executor",
            "rattle_async_sim",
            "rattle_async_sim_net",
        ]
    if layers == "reactor":
        return all_crates[:9], [
            "core",
            "os",
            "std",
            "rattle_async_core",
            "rattle_async_sync",
            "rattle_async_channels",
            "rattle_async_metrics",
            "rattle_async_executor",
            "rattle_async_sim",
            "rattle_async_sim_net",
            "rattle_async_io",
            "rattle_async_reactor",
        ]
    if layers == "net":
        return all_crates[:12], [
            "core",
            "os",
            "std",
            "rattle_async_core",
            "rattle_async_sync",
            "rattle_async_channels",
            "rattle_async_metrics",
            "rattle_async_executor",
            "rattle_async_sim",
            "rattle_async_sim_net",
            "rattle_async_io",
            "rattle_async_reactor",
            "rattle_async_net",
            "rattle_async_dns",
            "rattle_async_fs",
        ]
    if layers == "full":
        return all_crates, [
            "core",
            "os",
            "std",
            "rattle_async_core",
            "rattle_async_sync",
            "rattle_async_channels",
            "rattle_async_metrics",
            "rattle_async_executor",
            "rattle_async_sim",
            "rattle_async_sim_net",
            "rattle_async_io",
            "rattle_async_reactor",
            "rattle_async_net",
            "rattle_async_dns",
            "rattle_async_fs",
            "rattle_async",
        ]
    if layers == "uring":
        return all_crates + [uring_crate], [
            "core",
            "os",
            "std",
            "rattle_async_core",
            "rattle_async_sync",
            "rattle_async_channels",
            "rattle_async_metrics",
            "rattle_async_executor",
            "rattle_async_sim",
            "rattle_async_sim_net",
            "rattle_async_io",
            "rattle_async_reactor",
            "rattle_async_net",
            "rattle_async_dns",
            "rattle_async_fs",
            "rattle_async",
            "rattle_async_uring",
        ]
    raise SystemExit(f"unknown layers: {layers}")


STD_SPEC = [
    ("core", "core/src/lib.rt", []),
    ("os", "os/src/lib.rt", ["core"]),
    ("global", "global/src/lib.rt", ["core"]),
    ("access", "access/src/lib.rt", ["core", "os"]),
    ("alloc", "alloc/src/lib.rt", ["core", "global"]),
    ("heap", "heap/src/lib.rt", ["core", "os", "access", "alloc"]),
    ("std", "std/src/lib.rt", ["core", "os", "access", "heap", "global", "alloc"]),
]


def ensure_stdlib_cache(rattle_root: Path, rattle_bin: Path, threads: int) -> Path:
    cache_dir = ROOT / "build" / "stdlib-cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    st = rattle_bin.stat()
    stamp = f"{rattle_bin.resolve()}:{st.st_size}:{st.st_mtime_ns}"
    stamp_file = cache_dir / ".compiler-stamp"
    ready = (
        stamp_file.exists()
        and stamp_file.read_text(encoding="utf-8").strip() == stamp
        and all(
            (cache_dir / f"{c}.interface").exists()
            and (cache_dir / f"{c}.rtc").exists()
            and (cache_dir / f"{c}.mir").exists()
            for c in STD_ORDER
        )
    )
    if ready:
        return cache_dir

    t0 = time.monotonic()
    print("[build:cache] warming local stdlib MIR cache (one-time)...", flush=True)
    rattle_cwd = rattle_root / "rattle"
    lib_dir = rattle_cwd / "library"
    for name, rel_src, deps in STD_SPEC:
        src_path = lib_dir / rel_src
        dep_flags: list[str] = []
        for d in deps:
            dep_flags += [
                "--interface",
                str(cache_dir / f"{d}.interface"),
                "--codegen-interface",
                str(cache_dir / f"{d}.rtc"),
            ]
        cmd_if = [
            str(rattle_bin),
            "interface",
            "--library-crates",
            LIBRARY_CRATES,
            "--threads",
            str(threads),
            "--crate-name",
            name,
            "--output",
            str(cache_dir / f"{name}.interface"),
            "--codegen-output",
            str(cache_dir / f"{name}.rtc"),
            *dep_flags,
            str(src_path),
        ]
        subprocess.run(cmd_if, cwd=rattle_cwd, check=True)
        cmd_mir = [
            str(rattle_bin),
            "mir",
            "--library-crates",
            LIBRARY_CRATES,
            "--threads",
            str(threads),
            "--crate-name",
            name,
            "--output",
            str(cache_dir / f"{name}.mir"),
            *dep_flags,
            str(src_path),
        ]
        subprocess.run(cmd_mir, cwd=rattle_cwd, check=True)
    stamp_file.write_text(stamp + "\n", encoding="utf-8")
    dt = time.monotonic() - t0
    print(f"[build:cache] ready in {dt:.1f}s ({cache_dir})", flush=True)
    return cache_dir


def build_fast_arm64(
    entry: Path,
    output: Path,
    crate_name: str,
    target: str,
    layers: str,
    rattle_root: Path,
    rattle_bin: Path,
    threads: int,
) -> None:
    std_cache = ensure_stdlib_cache(rattle_root, rattle_bin, threads)
    t0 = time.monotonic()
    work_dir = ROOT / "build" / "fast-mir"
    work_dir.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)

    ws_crates, app_deps = workspace_graph(layers)
    targets = list(ws_crates) + [(crate_name, entry.resolve(), app_deps)]

    def artifact_dir(name: str) -> Path:
        return std_cache if name in STD_ORDER else work_dir

    def crate_is_fresh(name: str, src_path: Path, deps: list[str]) -> bool:
        outs = [work_dir / f"{name}.interface", work_dir / f"{name}.rtc", work_dir / f"{name}.mir"]
        src_stamp = work_dir / f"{name}.src"
        if not all(p.exists() for p in outs) or not src_stamp.exists():
            return False
        if src_stamp.read_text(encoding="utf-8").strip() != str(src_path.resolve()):
            return False
        out_mtime = min(p.stat().st_mtime_ns for p in outs)
        src_dir = src_path.parent
        # Check all .rt files under crate src dir (or just entry file for single-file tests).
        if src_path.name == "lib.rt":
            for rt in src_dir.rglob("*.rt"):
                if rt.stat().st_mtime_ns > out_mtime:
                    return False
        else:
            if src_path.stat().st_mtime_ns > out_mtime:
                return False
        for d in deps:
            ad = artifact_dir(d)
            for ext in ("interface", "rtc"):
                dp = ad / f"{d}.{ext}"
                if not dp.exists() or dp.stat().st_mtime_ns > out_mtime:
                    return False
        return True

    rattle_cwd = rattle_root / "rattle"
    for name, src_path, deps in targets:
        if crate_is_fresh(name, src_path, deps):
            continue
        dep_flags: list[str] = []
        for d in deps:
            ad = artifact_dir(d)
            dep_flags += [
                "--interface",
                str(ad / f"{d}.interface"),
                "--codegen-interface",
                str(ad / f"{d}.rtc"),
            ]
        # 1. interface + codegen-interface
        cmd_if = [
            str(rattle_bin),
            "interface",
            "--library-crates",
            LIBRARY_CRATES,
            "--threads",
            str(threads),
            "--crate-name",
            name,
            "--output",
            str(work_dir / f"{name}.interface"),
            "--codegen-output",
            str(work_dir / f"{name}.rtc"),
            *dep_flags,
            str(src_path),
        ]
        res = subprocess.run(cmd_if, cwd=rattle_cwd)
        if res.returncode != 0:
            raise SystemExit(res.returncode)

        # 2. mir
        cmd_mir = [
            str(rattle_bin),
            "mir",
            "--library-crates",
            LIBRARY_CRATES,
            "--threads",
            str(threads),
            "--crate-name",
            name,
            "--output",
            str(work_dir / f"{name}.mir"),
            *dep_flags,
            str(src_path),
        ]
        res = subprocess.run(cmd_mir, cwd=rattle_cwd)
        if res.returncode != 0:
            raise SystemExit(res.returncode)
        (work_dir / f"{name}.src").write_text(str(src_path.resolve()) + "\n", encoding="utf-8")

    mir_files = [str(std_cache / f"{c}.mir") for c in STD_ORDER] + [
        str(work_dir / f"{name}.mir") for name, _, _ in targets
    ]
    cmd_link = [
        str(rattle_bin),
        "arm64-link",
        "--unproved",
        "--target",
        target,
        "--library-crates",
        LIBRARY_CRATES,
        "--crate-name",
        crate_name,
        "--output",
        str(output.resolve()),
        *mir_files,
    ]
    res = subprocess.run(cmd_link, cwd=rattle_cwd)
    if res.returncode != 0:
        raise SystemExit(res.returncode)
    dt = time.monotonic() - t0
    print(f"[build:fast] {crate_name} -> {output} ({output.stat().st_size:,} bytes in {dt:.2f}s, target={target})", flush=True)


def build_whole(
    entry: Path,
    output: Path,
    crate_name: str,
    target: str,
    layers: str,
    rattle_root: Path,
    rattle_bin: Path,
    threads: int,
    o3: bool,
) -> None:
    t0 = time.monotonic()
    rattle_lib = rattle_root / "rattle" / "library"
    specs = [
        f"core={rattle_lib / 'core/src/lib.rt'}",
        f"os={rattle_lib / 'os/src/lib.rt'},core",
        f"global={rattle_lib / 'global/src/lib.rt'},core",
        f"access={rattle_lib / 'access/src/lib.rt'},core,os",
        f"alloc={rattle_lib / 'alloc/src/lib.rt'},core,global",
        f"heap={rattle_lib / 'heap/src/lib.rt'},core,os,access,alloc",
        f"std={rattle_lib / 'std/src/lib.rt'},core,os,access,heap,global,alloc",
    ]
    ws_crates, app_deps = workspace_graph(layers)
    for name, src_path, deps in ws_crates:
        specs.append(f"{name}={src_path.resolve()},{','.join(deps)}")
    specs.append(f"{crate_name}={entry.resolve()},{','.join(app_deps)}")

    output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(rattle_bin),
        "build",
        "--unproved",
        "--target",
        target,
        "--crate-name",
        crate_name,
        "--output",
        str(output.resolve()),
        "--threads",
        str(threads),
        "--library-crates",
        LIBRARY_CRATES,
    ]
    if o3:
        cmd.append("-O3")
    cmd.extend(specs)

    print(f"[build:whole] {crate_name} -> {output} (target={target}, layers={layers}, o3={o3})", flush=True)
    subprocess.run(cmd, cwd=rattle_root / "rattle", check=True)
    dt = time.monotonic() - t0
    print(f"[build:whole] OK ({output.stat().st_size:,} bytes in {dt:.2f}s)", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="Build rattle-async targets across arm64-macos, aarch64-linux, x86_64-linux")
    ap.add_argument("entry", nargs="?", type=Path, help="Entry .rt file")
    ap.add_argument("-o", "--output", type=Path, help="Output executable path")
    ap.add_argument("--crate-name", default=None)
    ap.add_argument("--target", default="arm64-macos", choices=["arm64-macos", "aarch64-linux", "arm64-linux", "x86_64-linux"])
    ap.add_argument("--layers", default="full", choices=["none", "core", "executor", "reactor", "net", "full", "uring"])
    ap.add_argument("--smoke", action="store_true", help="Build examples/smoke/src/main.rt")
    ap.add_argument("--o3", action="store_true", help="Enable -O3 optimization (uses whole build)")
    ap.add_argument("--full-rebuild", action="store_true", help="Rebuild stdlib from source instead of using stage_dev cache")
    ap.add_argument("-j", "--threads", type=int, default=8)
    ap.add_argument("--rattle-root", type=Path, default=DEFAULT_RATTLE_ROOT)
    ap.add_argument("--rattle-bin", type=Path, default=DEFAULT_RATTLE_BIN)
    args = ap.parse_args()

    if not args.rattle_bin.exists():
        raise SystemExit(f"rattle compiler not found: {args.rattle_bin}")

    if args.smoke:
        entry = ROOT / "examples/smoke/src/main.rt"
        out = args.output or (ROOT / "build" / f"smoke-{args.target}")
        crate = args.crate_name or "smoke"
        layers = "none"
    else:
        if not args.entry or not args.output:
            ap.error("provide entry and -o/--output (or pass --smoke)")
        entry = args.entry
        out = args.output
        if args.crate_name:
            crate = args.crate_name
        elif entry.stem == "main" and entry.parent.name == "src" and entry.parent.parent.name:
            crate = entry.parent.parent.name.replace("-", "_")
        else:
            crate = entry.stem
        layers = args.layers

    use_fast = (
        not args.full_rebuild
        and not args.o3
        and args.target in ("arm64-macos", "aarch64-linux", "arm64-linux")
    )
    if use_fast:
        build_fast_arm64(entry, out, crate, args.target, layers, args.rattle_root, args.rattle_bin, args.threads)
    else:
        build_whole(entry, out, crate, args.target, layers, args.rattle_root, args.rattle_bin, args.threads, args.o3)


if __name__ == "__main__":
    main()
