# `rattle-async` — Planning & PM Board

> Interactive visual version: open [`docs/pm-board.html`](docs/pm-board.html) in a browser (`open docs/pm-board.html`).
> Visual architecture decision walkthrough: [`docs/design-walkthrough.pdf`](docs/design-walkthrough.pdf).

---

## Milestones Overview

| Milestone | Goal | Target Exit Gate | Status |
|---|---|---|---|
| **M0 — Repo & Tooling** | Repo scaffold, build/prove scripts, CI, Bazel/manifest skeletons, visual architecture docs | Local repo + public GitHub `danieljohnmorris/rattle-async` + smoke compile | **Done** |
| **M1 — Proved Async Core** | `crates/core`: AnTT-proved task lifecycle, native-`pin` combinators, traits, bounded channels & timer wheel | **Gate 1**: `rattle verdict` passes (`0 axioms`, `0 holes`) on `arm64-macos` & `aarch64-linux` + negative proof tests | **Done** |
| **M2 — Local, Pool & Sim Executors** | `crates/{sync,executor,sim}`: `CurrentThreadRuntime`, `MultiThreadRuntime`, `SimRuntime`, `sync` primitives | **Gate 2**: Deterministic sim tests + cancellation/drop-order + pool/waker/channel tests pass natively | **Done** |
| **M3 — Cross-Platform Reactor & Net** | `crates/{reactor,net,rattle_async}` (`PollReactor`, `EpollReactor`, `AsyncTcp*`, `AsyncUdp*`, `sleep`/`timeout`, umbrella) | **Gates 3–5**: Live TCP/UDP/timer loopback verified on `arm64-macos` (`PollReactor`) & `aarch64-linux` Docker (`EpollReactor`) | **Done** |
| **M4 — Flagship Examples & v0.1.0 Release** | `examples/{tcp_echo,http_server,sim_deterministic}`, `Rattle.toml`, `maraca.toml`, all 6 gates, `v0.1.0` tag | **Gates 1–6**: All 6 gates verified with real command output and tagged `v0.1.0` | **Done** |
| **M5 — Release, CI & Benchmarks (`E5`)** | GitHub Release `v0.1.0`, `maraca.dev` `Seed.toml`, GitHub Actions CI, reproducible `async_bench` vs `coil`/`ratio`/`rokio` | **Gate A**: Live `v0.1.0` release, CI green, measured benchmarks | **Done** |
| **M6 — `v0.2.0` (`kqueue`, Proved `sync`, Completion I/O) (`E6`)** | Upstream Darwin `_kqueue`/`_kevent` PR (`xymoxy/rattle#4`), `KqueueReactor`, AnTT-proved `crates/sync` (`0 axioms`, 3 neg tests), `OwnedRead`/`OwnedWrite` | **Gate B**: `v0.2.0` live with 6/6 verdicts, 6/6 neg tests, `KqueueReactor` 4.4× HTTP win | **Done** |
| **M7 — Ecosystem Survey & Next Project (`E7`)** | Live GitHub survey, compiler gap audit, scored opportunity matrix + executive PDF (`RA-028`) | **Gate C**: `docs/ecosystem-roadmap.md` + verified 3-page PDF | **Done** |
| **M8 — `v0.3.0` Pure-Rattle Linux `io_uring` & `maraca.dev` (`E8`)** | Upstream `io_uring` PR (`xymoxy/rattle#5`), proved `verify_uring` (`0 axioms`, 3 neg tests), `rattle_async_uring` (`IoUringReactor`), 7/7 `maraca.dev` verified seeds, `awesome-rattle` PRs | **Gate D**: Live Linux 6.12 `io_uring`, 9/9 verdicts, 9/9 neg tests, `v0.3.0` live | **Done** |
| **M9 — `v0.4.0` Tokio Parity & Proved Scale (`E9`)** | `broadcast`/`watch`/`RwLock`/`Barrier`/`JoinSet`/`CancellationToken`/`TaskTracker`, `BufReader`/`BufWriter`/`copy_bidirectional`/`LengthDelimitedCodec`, `into_split`/IPv6/Unix/DNS/fs/`Interval`/`signal`, O(1) `Slab` & `Epoll` fd table, 2 new AnTT kernels (`scale` + `channels`) | **Parity Gate**: `test_v04_tokio_parity` (`200/200` conns) + 5/5 AnTT kernels | **Done** |
| **M10 — `v0.4.0` 6-Mode Runtime, Runtime Laws, Telemetry & Full Ecosystem Launch (`E10`)** | Unified `RuntimeBuilder` (all 6 modes incl. `ThreadPerCore` `SO_REUSEPORT`, `IoUring` O(1) fd + `OP_ACCEPT`, `SimCluster` fault lab), built-in `RuntimeMetrics` + `TaskDump`, 6th AnTT kernel (`laws` -> `18/18` verdicts, `18/18` neg), `-O3` benches, `12/12` `maraca.dev` verified, all awesome lists & `v0.4.0` release | **Gates 1–4**: `18/18` verdicts, `1,000`-conn stress, `-O3` benches, `12/12` `maraca.dev` verified, `v0.4.0` live | **Done** |
| **M11 — `v0.5.0` Inline Reactor, Lock-Free Deque, `LocalIoUring`, Direct Proofs & Docs Site (`E11`)** | Inline same-thread reactor parking (0 bg threads), lock-free Vyukov `WorkerRing` + `num_searching` (**13.5×** 4T MPSC), lock-free ring-per-thread `LocalIoUring` (**13.11M ops/s**), automatic `CoopBudget=128`, reusable `BlockingPool` (`ghost pre_ok`), live `record_poll_us` + all-task `TaskDump`, direct proof-to-code `laws`, GitHub Pages docs site, `12/12` `0.5.0` `maraca.dev` verified, Release `v0.5.0` | **Gate 1**: `18/18` verdicts, `54/54` neg mutations, `6/6` `FROM scratch`, `v0.5.0` vs `v0.4.0` `-O3` benches, `12/12` `maraca.dev`, live Pages site & Release `v0.5.0` | **Done** |

---

## Kanban Board

### Done
- [x] **RA-001** `[M0]` Research Rattle async internals (`Future`, `pin`, `Task`, `Waker`, AnTT clauses, coroutine lowering)
- [x] **RA-002** `[M0]` Audit OS syscall readiness across `x86_64-linux`, `aarch64-linux`, and `arm64-macos`
- [x] **RA-003** `[M0]` Landscape survey of Rattle async runtimes (`coil`, `rokio`, `ratio`) & package managers (`maraca`, `shed`, `snekpm`, `rattlebell`)
- [x] **RA-004** `[M0]` Author `PLAN.md`, `PM_BOARD.md`, visual decision PDFs (`docs/design-walkthrough.pdf`, `docs/api-decisions.pdf`), and interactive HTML board (`docs/pm-board.html`)
- [x] **RA-005** `[M0]` **APPROVED (`1B, 2A, 3B`)** — Locked monorepo umbrella (`rattle_async`) + independently publishable `rattle_async_core`, borrowed `AsyncRead`/`AsyncWrite`/`Stream` for v0.1, zero-TLS sugar + explicit `Handle`, and first-class `MultiThreadRuntime` + `CurrentThreadRuntime` + `SimRuntime`
- [x] **RA-006** `[M0]` Create public GitHub repo `danieljohnmorris/rattle-async`, add `LICENSE` (Apache-2.0), `scripts/build.py`, `scripts/prove.py`, `scripts/check_aarch64_elf.py`, `MODULE.bazel` / `BUILD.bazel` skeletons, and smoke test across `arm64-macos`, `aarch64-linux`, `x86_64-linux`
- [x] **RA-007** `[M1]` **`crates/core` — Task Lifecycle State Machine (`lifecycle.rt` + AnTT proofs):** Proved single-poller exclusivity, no-lost-wakeups, terminal `Completed`/`Cancelled`, and safe cancellation (`0 axioms`, `0 holes`) on `arm64-macos` & `aarch64-linux`
- [x] **RA-008** `[M1]` **`crates/core` — Native-`pin` Combinators (`combinators.rt`):** Zero-`unsafe` `Stage<F, T>`, `Either<A, B>`, `Join<A, B>`, `Race<A, B>`, `Fuse<F>`, `YieldNow`, `join!`, `select!` (cancellation drop-order verified)
- [x] **RA-009** `[M1]` **`crates/core` — Runtime-Agnostic Traits (`traits.rt`):** `AsyncRead`, `AsyncWrite`, `Stream`, `Spawner`, `LocalSpawner`, `TimerDriver`, `ReactorDriver`, `read_exact`, `write_all`, `SliceReader`, `VecWriter`
- [x] **RA-010** `[M1]` **`crates/core` — Proved Ring & Timer Wheel Math (`ring.rt`, `wheel.rt`):** Bounded FIFO ring queue math + overflow-free hashed timer wheel & deadline arithmetic (912 LOC total)
- [x] **RA-013** `[M1]` **Negative Proof Suite (`scripts/prove.py --negative`):** All 3 core invariant mutations rejected by AnTT with exit != 0 and zero binary emitted
- [x] **RA-011** `[M2]` **`CurrentThreadRuntime` (`crates/executor`):** Single-threaded event loop (`block_on`, `spawn` → `JoinHandle<T>`, `AbortHandle`), fair batch turns, `!Send` support, `run_on_threads(n, start)`
- [x] **RA-012** `[M2]` **`SimRuntime` (`crates/sim`):** Deterministic virtual-clock executor with seeded scheduler (60s virtual timers in <5ms, seed-identical determinism)
- [x] **RA-018** `[M2]` **`MultiThreadRuntime` & `sync` (`crates/executor`, `crates/sync`):** 1-word `core::task::Task` on `Arc<TaskWake>` (`will_wake` via `Task::id()`), `Mutex<RunQueue, Leveled>` wake-outside-lock discipline, `spawn_blocking`, plus `oneshot`, bounded `mpsc`, `Notify`, `Semaphore`
- [x] **RA-014** `[M3]` **`PollReactor` (`poll` + `pipe2`):** Portable reactor verified on `arm64-macos` and `aarch64-linux`
- [x] **RA-015** `[M3]` **`EpollReactor` (`epoll` + `eventfd2`):** Edge-triggered Linux reactor with self-probing 12B/16B `epoll_event` ABI verified in `linux/arm64` Docker (`0` LSE opcodes)
- [x] **RA-016** `[M3]` **`crates/net` & `crates/rattle_async`:** `AsyncTcpListener`, `AsyncTcpStream`, `AsyncUdpSocket`, `sleep_ms`, `timeout_ms`, `Deadline`, plus Tokio-familiar umbrella facade (`Runtime`, `Handle`, `block_on`, `task`, `time`, `sync`, `net`, `io`, `sim`, `join!`, `select!`)
- [x] **RA-017** `[M4]` **Flagship Examples & Stress Suite:** `examples/tcp_echo` (48/48 concurrent clients, 192 frames byte-for-byte, timeout cancel), `examples/http_server` (16/16 HTTP/1.1 requests + graceful `Notify` shutdown), `examples/sim_deterministic` (6 × 120s in 2ms) — verified natively on `arm64-macos`, `FROM scratch` `linux/arm64` Docker, and `qemu-aarch64 -cpu cortex-a53`
- [x] **RA-020** `[M4]` **Packaging, Cross-Target Verification & `v0.1.0` Release:** `x86_64-linux` static-PIE ELF64 verified (`verify_core` + `tcp_echo`), `Rattle.toml` (`shed`), `maraca.toml` (`maraca.dev`), `BUILD.bazel`, measured `README.md` & PM board synced, tagged `v0.1.0`
- [x] **RA-021** `[E5]` **GitHub Release `v0.1.0`:** Published live release with 10 verified binaries across all 3 targets + `SHA256SUMS.txt`
- [x] **RA-022** `[E5]` **`maraca.dev` `Seed.toml` & `docs/packaging.md`:** Aligned all 7 crates + root with real `maraca.dev` `Seed.toml` schema (`apenugon/maraca`) and documented authenticated `maraca publish` workflow
- [x] **RA-023** `[E5]` **GitHub Actions CI (`.github/workflows/ci.yml` + `scripts/ci_check.py`):** Automated manifest, LOC (`<=1000`), plain-`.rt`, zero-`unsafe`-pin, LSE self-test, and Linux AnTT verification workflow
- [x] **RA-024** `[E5]` **Benchmarks & Comparison (`benches/async_bench`, `docs/benchmarks.md`):** Measured 1T/4T MPSC (`1.39M msg/s`), `SimRuntime` (`20,408x`), TCP echo, and HTTP/1.1 across `arm64-macos` & `aarch64-linux` + honest comparison vs `coil`, `ratio`, `rokio`

- [x] **RA-019** `[E6]` **Darwin `_kqueue`/`_kevent` + Non-Blocking Socket Upstream PR & `KqueueReactor`:** Opened [`xymoxy/rattle#4`](https://github.com/xymoxy/rattle/pull/4) (`feat/darwin-kqueue-nonblock`, 210/210 bootstrap), added O(1) `KqueueReactor` + sticky edge latches + `PollReactor` fallback on `arm64-macos` (**4.4× median HTTP speedup**: `7,111` vs `1,600 req/s`)
- [x] **RA-025** `[E6]` **Proved `crates/sync` AnTT Kernel:** `verify_sync.rt` + `proofs.antt` proved (`0 axioms`, `0 holes`) across all 3 targets + `FROM scratch` + **3/3 negative mutations rejected**
- [x] **RA-026** `[E6]` **Completion-Based I/O (`OwnedRead`/`OwnedWrite` — `2A -> v0.2`):** Borrow-free owned-buffer traits (`poll_*`, zero `async fn` in traits, `0 unsafe`) + `OwnedMemIo` & `AsyncTcpStream` adapters verified on `arm64-macos` & `aarch64-linux`
- [x] **RA-027** `[E6]` **Release `rattle-async v0.2.0`:** Bumped all 12 manifests to `0.2.0`, updated `README.md`, `docs/benchmarks.md`, `docs/assets/banner.svg`, tagged `v0.2.0`, published GitHub Release with verified 3-target binaries + `SHA256SUMS.txt`
- [x] **RA-028** `[E7]` **Rattle Ecosystem Research & Contribution Map:** Live GitHub survey of 35+ repos, compiler/stdlib gap audit, 10-candidate scored opportunity matrix, concrete top-3 specs (`rattle-tls`, `rattle-h2`, `rattle-cli`) in [`docs/ecosystem-roadmap.md`](docs/ecosystem-roadmap.md) + visually verified 3-page executive PDF [`docs/rattle-ecosystem-opportunities.pdf`](docs/rattle-ecosystem-opportunities.pdf)
- [x] **RA-029** `[E8]` **Pure-Rattle Native Linux `io_uring` Backend, Proved Ring Kernel & Community Distribution (`v0.3.0`):**
  - Opened upstream Linux `io_uring` + `mmap_fd`/`munmap_raw` syscall PR [`xymoxy/rattle#5`](https://github.com/xymoxy/rattle/pull/5) (`feat/linux-io-uring`, zero C)
  - Published all 7 `v0.2.0` crates as server-side AnTT-verified (`VERIFIED: yes`) seeds on [`maraca.dev`](https://maraca.dev), plus PRs [`lahavi/awesome-rattle#8`](https://github.com/lahavi/awesome-rattle/pull/8) & [`rattlelang/awesome-rattle#13`](https://github.com/rattlelang/awesome-rattle/pull/13)
  - Proved `crates/uring/tests/verify_uring.rt` (`0 axioms`, `0 holes`, `3/3` negative mutations rejected) across all 3 targets (`FROM scratch`, `0` LSE)
  - Shipped `crates/uring` (`rattle_async_uring`, 599 LOC): `IoUringReactor` (`IORING_OP_READ`/`WRITE`/`SEND`/`RECV`/`NOP`/`POLL_ADD_MULTI`/`TIMEOUT`) wired into `OwnedRead`/`OwnedWrite` with automatic `Epoll`/`Kqueue`/`Poll` fallback, verified live on Linux 6.12 Docker (`--security-opt seccomp=unconfined`) and released as `v0.3.0`
- [x] **RA-030..RA-036** `[E9]` **Tokio-Parity Channels, Buffered I/O, O(1) Scaling, IPv6/Unix/DNS/FS/Signal & Proved `scale` + `channels` Kernels:**
  - Shipped `crates/channels` (`broadcast` with `Lagged(n)`, `watch`, `AsyncMutex`, `AsyncRwLock`, `Barrier`), `crates/sync` extensions (`unbounded_channel`, `CancellationToken`, `TaskTracker`), `crates/io` (`BufReader`, `BufWriter`, `read_until`, `read_line_bytes`, `copy`, `copy_bidirectional`, `LengthDelimitedCodec`), `crates/reactor` O(1) `Slab` + 64-slot wheel + O(1) `Epoll` fd table + `CustomReactorBackend`, `crates/net` (`into_split`, `set_nodelay`, `set_keepalive`, `peer_addr`, `Interval`), and `crates/fs` (IPv6, Unix sockets, RFC-1035 DNS, async `fs`, `SignalHandle`/`ctrl_c`).
  - Proved `verify_scale.rt` and `verify_channels.rt` (`0 axioms`, `0 holes`, `6/6` negative mutations rejected).
- [x] **RA-037** `[E10]` **Unified Fluent `RuntimeBuilder` & All 6 Execution Modes:** `CurrentThread`, `Local`/`LocalSet`, `MultiThread` (LIFO slot + half-stealing + bounded blocking gate + `block_in_place` + `unconstrained`), `ThreadPerCore` (`SO_REUSEPORT` share-nothing 4-core), `IoUring` (O(1) fd slot table + native `IORING_OP_ACCEPT` opcode 13), and `SimCluster` (`crates/sim_net` FoundationDB/Turmoil multi-host TCP fault simulator).
- [x] **RA-038** `[E10]` **Built-in Zero-Dep `RuntimeMetrics` & Live `TaskDump` (`crates/metrics`):** Atomic counters, queue gauges, latency buckets, `spawn_named`, `dump_tasks()`, and `format_task_dump()`.
- [x] **RA-039** `[E10]` **6th Proved AnTT Kernel (`verify_runtime_laws.rt`):** Proves LIFO starvation bound (`<= 3`), half-steal batch conservation, bounded blocking pool cap, and coop budget termination (`18/18` verdicts across all 3 targets, `18/18` negative mutations rejected, `6/6` `FROM scratch` Docker exit `0`).
- [x] **RA-040** `[E10]` **6-Mode Stress, 1,000-Conn TCP Scale & Dev vs `-O3` Benchmarks:** Verified `test_six_modes` (`1000/1000` TCP conns in `112 ms` Linux / `161 ms` macOS), live Linux 6.12 `io_uring` `OP_ACCEPT`, and `-O3` benchmarks (`12.5M msg/s` MPSC, `250,000×` `SimRuntime`, `200k RPC/s` `SimCluster`).
- [x] **RA-041** `[E10]` **`maraca.dev` `12/12` Verified Publishing + All Package Managers:** All 12 base `v0.4.0` crates live & `VERIFIED: yes` on `https://maraca.dev`; `rattlebell.json`, `snekpm.toml`, `Rattle.toml`, and Bazel manifests validated.
- [x] **RA-042** `[E10]` **Community Awesome Lists & `rattle-lang.org` PRs:** Updated `lahavi/awesome-rattle#8` & `rattlelang/awesome-rattle#13`; opened PRs on `linyiru/awesome-rattle`, `mikamika06/awesome-rattle`, and `rattle-community/rattle-lang.org`.
- [x] **RA-043** `[E10]` **Docs, Visual Banner & GitHub Release `v0.4.0`:** Synced `README.md`, `docs/benchmarks.md`, `docs/packaging.md`, visually verified `docs/assets/banner.svg`, `PM_BOARD.md`, `docs/pm-board.html`, tagged `v0.4.0`, and published GitHub Release with verified 3-target binaries + `SHA256SUMS.txt`.
- [x] **RA-044** `[E11]` **Inline Same-Thread Reactor Parking:** Added `Reactor::new_inline()`, `ParkWaker`, `IoDriver`, `driver_lock` + `event_interval = 61` — eliminated dedicated background reactor thread across `LocalRuntime`, `ThreadPerCore`, and `MultiThreadRuntime` (**3.25×** Kqueue TCP, **4.80×** Linux `SO_REUSEPORT`).
- [x] **RA-045** `[E11]` **Lock-Free Ring-per-Thread `LocalIoUring`:** Shipped `!Send` `LocalIoUring` (0 Mutex, 0 eventfd) + `run_thread_per_core_uring` hitting **13.11M ops/s** on Linux 6.12 `-O3` + `start_io_uring_reactor_inline()`.
- [x] **RA-046** `[E11]` **Lock-Free Bounded Vyukov Worker Deque + `num_searching`:** Replaced `Mutex<WorkerShard>` with 256-slot sequence-numbered `WorkerRing<T>` + `num_searching` cap (**13.5×** 4T MPSC speedup: `114k -> 1.54M msg/s`).
- [x] **RA-047** `[E11]` **Full Tokio Plumbing & Live Telemetry:** Automatic `CoopBudget=128`, reusable `BlockingPool::submit_fn` (`ghost pre_ok`), real `Handle::block_in_place`, `Runtime::shutdown_timeout`, live `record_poll_us`, `LocalRuntime::metrics()`, and zero-lock all-task `TaskDump`.
- [x] **RA-048** `[E11]` **Direct Proof-to-Code Wiring:** Live runtime paths call `#![total]` proved `rattle_async_core::laws` (`lifo_step`, `steal_half`, `coop_consume`, `broadcast_lag`, `slab_slot_valid`, `uring_op_on_drop`, `uring_op_on_cqe`).
- [x] **RA-049..RA-051** `[E11]` **Benchmarks, GitHub Pages Docs Site, `maraca.dev` `0.5.0` & Release `v0.5.0`:** Live 5-page `site/`, visually inspected `banner.svg` & `1280×640` `social-preview.png`, full OSS templates, `12/12` `maraca.dev` `VERIFIED: yes`, and GitHub Release `v0.5.0`.

### Backlog
- _All 51 planned tickets complete (`51/51`)! Paired with the Rattle Verified Stack (`rattle-cli`, `rattle-tls`, `rattle-h2`)._

---

## Dependency Graph

```text
RA-005 (Sign-off)
  └─▶ RA-006 (Public Repo + Build/Prove Harness)
        ├─▶ RA-007 (Proved Lifecycle) ──┐
        ├─▶ RA-008 (Pin Combinators) ───┼─▶ RA-011 (LocalRuntime) ──┐
        ├─▶ RA-009 (Async Traits) ──────┼─▶ RA-012 (SimRuntime)     ├─▶ RA-016 (Async Net) ─▶ RA-017 (Cross-Target Suite)
        └─▶ RA-010 (Channels + Wheel) ──┘                           │                                 │
                                            RA-014 (PollReactor) ───┤                                 ├─▶ RA-018 (PoolRuntime)
                                            RA-015 (EpollReactor) ──┘                                 └─▶ RA-020 (v0.1.0 Release)
```
