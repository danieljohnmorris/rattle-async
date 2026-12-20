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

### Backlog
- _All 29 planned tickets complete (`29/29`)! See [`docs/ecosystem-roadmap.md`](docs/ecosystem-roadmap.md) for the next standalone Rattle ecosystem projects (`rattle-tls`, `rattle-h2`, `rattle-cli`)._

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
