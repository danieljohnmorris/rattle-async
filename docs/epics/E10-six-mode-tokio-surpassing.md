# Epic E10 — `rattle-async v0.4.0`: Unified 6-Mode Runtime, Proved Runtime Laws, Live Telemetry & Full Ecosystem Publishing

**Goal:** Deliver a single pure-Rattle, zero-C, formally verified async runtime that unifies all 6 async execution paradigms (`CurrentThread`, `Local`, `MultiThread` with LIFO slot + half-stealing + bounded blocking pool + `block_in_place`, `ThreadPerCore` share-nothing with `SO_REUSEPORT`, native Linux `IoUring`, and `SimCluster` deterministic network fault simulator), paired with built-in zero-dep `RuntimeMetrics` + `TaskDump`, **6 `#![total]` AnTT kernels (`18/18` verdicts across 3 targets, `18/18` negative mutations rejected)**, `-O3` benchmarks, `maraca.dev` server-side AnTT verification across all base crates, manifests for every Rattle package manager, and listings across all active awesome lists & ecosystem indexes.

## Tickets

- **`RA-037` — Unified Fluent `RuntimeBuilder` & All 6 Runtime Flavors:**
  - `RuntimeFlavor::{CurrentThread, Local, MultiThread, ThreadPerCore, IoUring, SimCluster}`
  - Fluent Tokio knobs: `worker_threads`, `max_blocking_threads`, `event_interval` (61), `global_queue_interval` (31), `lifo_slot`, `enable_metrics`, `seed`
  - True per-worker LIFO slot (`MAX_LIFO_POLLS = 3` fairness cap), batch half-stealing (`ceil(len / 2)`), bounded reusable blocking pool, `block_in_place`, `LocalSet`, `task::unconstrained`, `ThreadPerCore` + `SO_REUSEPORT`, `IoUring` O(1) fd table + `IORING_OP_ACCEPT`, and `SimCluster` virtual multi-host TCP with latency/drop/partition/heal/crash/restart.
- **`RA-038` — Built-in Zero-Dep `RuntimeMetrics` & Live `TaskDump` (`crates/metrics`):**
  - Atomic telemetry counters, queue depths, poll latency buckets, `spawn_named`, `rt.dump_tasks()`, and `format_task_dump()`.
- **`RA-039` — 6th Proved AnTT Kernel (`verify_runtime_laws.rt`):**
  - Proves LIFO starvation bound (`<= 3`), half-steal batch conservation, bounded blocking pool permit safety, and cooperative budget termination (`0 axioms`, `0 holes`, `3/3` negative mutations rejected -> `18/18` total).
- **`RA-040` — 6-Mode Verification, 1,000-Conn Stress & `-O3` Benchmarks:**
  - `test_v04_tokio_parity`, `test_six_modes`, `test_uring`, 1,000-connection concurrent TCP stress test, and dev vs `-O3` benchmarks (`arm64-macos` + `aarch64-linux` Docker).
- **`RA-041` — `maraca.dev` Live Server-Verified Publishing (`v0.4.0`) + All Package Managers:**
  - Publish every base `v0.4.0` crate to `https://maraca.dev` (`VERIFIED: yes`), validate `rattlebell.json`, `snekpm.toml`, `Rattle.toml`, and `BUILD.bazel`.
- **`RA-042` — Community Awesome Lists & `rattle-lang.org` PRs:**
  - Update `lahavi/awesome-rattle#8` & `rattlelang/awesome-rattle#13`; open PRs on `linyiru/awesome-rattle`, `mikamika06/awesome-rattle`, and `rattle-community/rattle-lang.org`.
- **`RA-043` — Docs, Visual Banner & GitHub Release `v0.4.0`:**
  - Sync `README.md`, `docs/benchmarks.md`, `docs/packaging.md`, visually verified `docs/assets/banner.svg`, `PM_BOARD.md`, `docs/pm-board.html`, tag `v0.4.0`, and publish GitHub Release with verified 3-target binaries + `SHA256SUMS.txt`.
