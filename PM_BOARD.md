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
| **M3 — Cross-Platform Reactor & Net** | `crates/{reactor,net,rattle_async}` (`PollReactor`, `EpollReactor`, `AsyncTcp*`, `AsyncUdp*`, `sleep`/`timeout`, umbrella) | **Gates 3–5**: Async TCP echo & HTTP servers pass on `arm64-macos`, `aarch64-linux` (Docker), and compile to `x86_64-linux` | **In Progress** |
| **M4 — Multi-Threaded `PoolRuntime`** | Optional `Send` worker pool using 1-word `core::task::Task` (`Arc<TaskNode>`) + `Mutex<Q, Leveled>` | Zero-alloc waker tests + leveled-lock deadlock-freedom check + multi-core throughput bench | **Backlog** |
| **M5 — Native macOS `kqueue` & Release** | Optional `_kqueue`/`_kevent` in `rattle` `darwin.rt`, benchmarks vs `coil`/`ratio`, `v0.1.0` release & `maraca`/`shed` packaging | Tagged `v0.1.0` + published benchmarks + `maraca.dev` seed submission | **Backlog** |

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

### In Progress
- [ ] **RA-014** `[M3]` **`PollReactor` (`poll` + `pipe2`):** Portable reactor working on `arm64-macos`, `aarch64-linux`, and `x86_64-linux`
- [ ] **RA-015** `[M3]` **`EpollReactor` (`epoll` + `eventfd2`):** High-scale edge-triggered Linux reactor (`x86_64-linux` + `aarch64-linux` 12B↔16B shim)
- [ ] **RA-016** `[M3]` **`crates/net` & `crates/rattle_async`:** `AsyncTcpListener`, `AsyncTcpStream`, `AsyncUdpSocket`, `sleep`, `timeout`, `Deadline`, plus Tokio-familiar umbrella facade

### Ready (Next Up)
- [ ] **RA-017** `[M4]` **Cross-Target Echo, HTTP & Sim Suite:** Run 32–64 concurrent async TCP clients + HTTP/1.1 graceful shutdown on native `arm64-macos` and `linux/arm64` Docker (`FROM scratch`)

### Backlog — Milestone 4 & Release

### Backlog — Milestone 5 (`kqueue` & Release)
- [ ] **RA-019** `[M5]` **Optional Darwin `kqueue` Upgrade:** Wire `_kqueue`/`_kevent` into `rattle/compiler/backend/arm64/src/darwin.rt` for O(1) Apple Silicon scaling
- [ ] **RA-020** `[M5]` **Benchmarks & `v0.1.0` Packaging:** Loopback throughput/latency benchmarks, `Rattle.toml` (`shed`) + `maraca.dev` seed packaging, tag `v0.1.0`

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
