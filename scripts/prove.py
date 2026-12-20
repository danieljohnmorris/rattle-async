#!/usr/bin/env python3
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
"""AnTT formal verification & negative-mutation driver for `rattle-async`.

Supports all three formally verified kernels (`0 axioms`, `0 holes`):
  - `core` (`crates/core/tests/verify_core.rt`): 6-state task lifecycle, ring & timer wheel math.
  - `sync` (`crates/sync/tests/verify_sync.rt`): oneshot, bounded MPSC, Semaphore, and Notify protocols.
  - `uring` (`crates/reactor/tests/verify_uring.rt`): io_uring SQ/CQ ring & cancelled-in-flight buffer ownership.
"""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RATTLE_ROOT = Path(os.environ.get("RATTLE_ROOT", "/Users/dan/code/rattle"))

SUITES = {
    "core": {
        "source": ROOT / "crates/core/tests/verify_core.rt",
        "proof": ROOT / "crates/core/tests/proofs.antt",
        "crate_name": "rattle_async_verify_core",
        "mutations": [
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
        ],
    },
    "sync": {
        "source": ROOT / "crates/sync/tests/verify_sync.rt",
        "proof": ROOT / "crates/sync/tests/proofs.antt",
        "crate_name": "rattle_async_verify_sync",
        "mutations": [
            (
                "oneshot-drop-clobbers-sent",
                "if state == OS_EMPTY {\n        OsStep { next: OS_CLOSED, status: 1 }",
                "if state <= OS_SENT {\n        OsStep { next: OS_CLOSED, status: 1 }",
            ),
            (
                "semaphore-permit-leak",
                "SemModel { permits: permits + 1, max_permits, waiters: waiters - 1 }",
                "SemModel { permits: permits, max_permits, waiters: waiters - 1 }",
            ),
            (
                "notify-broadcast-missed-epoch",
                "NotifyModel { permit, epoch: epoch + 1, waiters: 0 }",
                "NotifyModel { permit, epoch: epoch, waiters: 0 }",
            ),
        ],
    },
    "uring": {
        "source": ROOT / "crates/uring/tests/verify_uring.rt",
        "proof": ROOT / "crates/uring/tests/proofs.antt",
        "crate_name": "rattle_async_verify_uring",
        "mutations": [
            (
                "uring-sq-overflow",
                "if tail - head >= cap {",
                "if tail - head > cap {",
            ),
            (
                "uring-uaf-on-cancel",
                "OpStep { next: OP_CANCELLED_INFLIGHT, action: ACT_NONE }",
                "OpStep { next: OP_FREE, action: ACT_FREE_BUF }",
            ),
            (
                "uring-cqe-lost-delivery",
                "OpStep { next: OP_COMPLETED, action: ACT_DELIVER }",
                "OpStep { next: OP_COMPLETED, action: ACT_NONE }",
            ),
        ],
    },
    "scale": {
        "source": ROOT / "crates/executor/tests/verify_scale.rt",
        "proof": ROOT / "crates/executor/tests/proofs_scale.antt",
        "crate_name": "rattle_async_verify_scale",
        "mutations": [
            (
                "steal-deque-overflow",
                "if bottom - top >= cap {",
                "if bottom - top > cap {",
            ),
            (
                "slab-aba-no-epoch-bump",
                "SlabStep { next: SlabSlot { occupied: 0, epoch: epoch + 1 }, key_epoch: epoch + 1, ok: 1 }",
                "SlabStep { next: SlabSlot { occupied: 0, epoch }, key_epoch: epoch, ok: 1 }",
            ),
            (
                "wheel-wrong-rounds",
                "let rounds = delta / 64;",
                "let rounds = delta / 32;",
            ),
        ],
    },
    "channels": {
        "source": ROOT / "crates/sync/tests/verify_channels.rt",
        "proof": ROOT / "crates/sync/tests/proofs_channels.antt",
        "crate_name": "rattle_async_verify_channels",
        "mutations": [
            (
                "broadcast-missed-lag",
                "BcastRecvStep { next_cursor: oldest, lagged: oldest - cursor, status: 2 }",
                "BcastRecvStep { next_cursor: oldest, lagged: 0, status: 2 }",
            ),
            (
                "watch-stale-version",
                "ver + 1",
                "ver",
            ),
            (
                "rwlock-reader-writer-race",
                "if writer == 0 && readers == 0 {",
                "if writer == 0 {",
            ),
        ],
    },
    "laws": {
        "source": ROOT / "crates/executor/tests/verify_runtime_laws.rt",
        "proof": ROOT / "crates/executor/tests/proofs_laws.antt",
        "crate_name": "rattle_async_verify_laws",
        "mutations": [
            (
                "lifo-starvation-uncapped",
                "if has_lifo == 1 && (streak < MAX_LIFO_POLLS || fifo_nonempty == 0) {",
                "if has_lifo == 1 {",
            ),
            (
                "steal-loses-task",
                "victim_after: victim_len - stolen,",
                "victim_after: victim_len - stolen - 1,",
            ),
            (
                "blocking-pool-overflow",
                "if active < max_threads {",
                "if active <= max_threads {",
            ),
        ],
    },
    "dns": {
        "source": ROOT / "crates/dns/tests/verify_dns.rt",
        "proof": ROOT / "crates/dns/tests/proofs.antt",
        "crate_name": "rattle_async_verify_dns",
        "mutations": [
            (
                "dns-forward-ptr-cycle",
                "if target_off < cur_off && hops < DNS_MAX_PTR_HOPS {",
                "if target_off <= cur_off && hops < DNS_MAX_PTR_HOPS {",
            ),
            (
                "dns-label-over-63",
                "if len >= 1 && len <= DNS_MAX_LABEL_LEN { 1 } else { 0 }",
                "if len >= 1 && len <= 64 { 1 } else { 0 }",
            ),
            (
                "dns-txid-mismatch",
                "if req_id == resp_id && qr_bit == 1 { 1 } else { 0 }",
                "if qr_bit == 1 { 1 } else { 0 }",
            ),
            (
                "dns-cname-over-8",
                "if hops < DNS_MAX_CNAME_HOPS { 1 } else { 0 }",
                "if hops <= DNS_MAX_CNAME_HOPS { 1 } else { 0 }",
            ),
        ],
    },
}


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


def run_negative_suite(
    source: Path,
    proof: Path,
    crate_name: str,
    mutations: list[tuple[str, str, str]],
    rattle_root: Path,
    threads: int,
) -> None:
    text = source.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix=f"rattle-async-neg-{crate_name}-") as tmp:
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
    print(f"[negative-proof] ALL {len(mutations)} NEGATIVE MUTATIONS FOR `{crate_name}` REJECTED BY AnTT!")


def main() -> None:
    ap = argparse.ArgumentParser(description="Formally prove rattle-async kernels with AnTT")
    ap.add_argument("--suite", default="core", choices=["core", "sync", "uring", "scale", "channels", "laws", "dns", "all"])
    ap.add_argument("--source", type=Path, default=None)
    ap.add_argument("--proof", type=Path, default=None)
    ap.add_argument("--crate-name", default=None)
    ap.add_argument("--target", default="arm64-macos", choices=["arm64-macos", "aarch64-linux", "arm64-linux", "x86_64-linux"])
    ap.add_argument("-o", "--output", type=Path, default=None)
    ap.add_argument("--negative", action="store_true", help="Run negative mutation proof tests")
    ap.add_argument("-j", "--threads", type=int, default=8)
    ap.add_argument("--rattle-root", type=Path, default=DEFAULT_RATTLE_ROOT)
    args = ap.parse_args()

    suites = ["core", "sync", "uring", "scale", "channels", "laws", "dns"] if args.suite == "all" else [args.suite]
    for s in suites:
        cfg = SUITES[s]
        src = args.source or cfg["source"]
        prf = args.proof or cfg["proof"]
        cname = args.crate_name or cfg["crate_name"]
        out = args.output or (ROOT / "build" / f"{cname}-{args.target}")
        run_prove(src, prf, out, cname, args.target, args.rattle_root, args.threads)
        if args.negative:
            run_negative_suite(src, prf, cname, cfg["mutations"], args.rattle_root, args.threads)


if __name__ == "__main__":
    main()
