# `rattle-async` — Planning & PM Board

> Interactive visual version: open [`docs/pm-board.html`](docs/pm-board.html) in a browser (`open docs/pm-board.html`).
> Visual architecture decision walkthrough: [`docs/design-walkthrough.pdf`](docs/design-walkthrough.pdf).

---

## Milestones Overview

| Milestone | Goal | Target Exit Gate | Status |
|---|---|---|---|
| **M0 — Repo & Tooling** | Repo scaffold, build/prove scripts, CI, Bazel/manifest skeletons, visual architecture docs | Local repo + public GitHub `danieljohnmorris/rattle-async` + smoke compile | **Done** |
| **M1 — Proved Async Core** | `crates/core`: AnTT-proved task lifecycle, native-`pin` combinators, traits, bounded channels & timer wheel | **Gate 1**: `rattle verdict` passes (`0 axioms`, `0 holes`) on `arm64-macos` & `aarch64-linux` + negative proof tests | **In Progress** |
| **M2 — Local & Sim Executors** | `crates/executor`: `LocalRuntime` (current-thread + `run_on_threads`) & `SimRuntime` (virtual clock) | **Gate 2**: Deterministic sim tests + cancellation/drop-order + fairness tests pass natively | **Backlog** |
| **M3 — Cross-Platform Reactor & Net** | `crates/reactor` (`PollReactor` + `EpollReactor`) & `crates/net` (`AsyncTcp*`, `AsyncUdp*`, `sleep`/`timeout`) | **Gates 3–5**: Async TCP echo server passes on `arm64-macos`, `aarch64-linux` (Docker + `cortex-a53`), and compiles to `x86_64-linux` | **Backlog** |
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

### In Progress
- [ ] **RA-007** `[M1]` **`crates/core` — Task Lifecycle State Machine (`lifecycle.rt` + AnTT proofs):** Prove single-poller exclusivity, no-lost-wakeups, terminal `Completed`/`Cancelled`, and safe cancellation (`0 axioms`, `0 holes`)
- [ ] **RA-008** `[M1]` **`crates/core` — Native-`pin` Combinators (`combinators.rt`):** Zero-`unsafe` `Stage<F, T>`, `Either<A, B>`, `Join<A, B>`, `Race<A, B>`, `Fuse<F>`, `YieldNow`
- [ ] **RA-009** `[M1]` **`crates/core` — Runtime-Agnostic Traits (`traits.rt`):** `AsyncRead`, `AsyncWrite`, `Stream`, `Spawner`, `TimerDriver`, `ReactorDriver`
- [ ] **RA-010** `[M1]` **`crates/core` — Proved Channels & Timer Wheel (`ring.rt`, `wheel.rt`):** Bounded ring queue math (`oneshot`, `mpsc`, `Notify`, `Semaphore`) + overflow-free hashed timer wheel math

### Ready (Next Up)

### Backlog — Milestone 2 (Executors)
- [ ] **RA-011** `[M2]` **`LocalRuntime`:** Current-thread event loop (`block_on`, `spawn` → `JoinHandle<T>`, `AbortHandle`), fair batch turns, `!Send` support, `run_on_threads(n, start)`
- [ ] **RA-012** `[M2]` **`SimRuntime`:** Deterministic virtual-clock executor with seeded scheduler for reproducible timeout/race/cancellation testing
- [ ] **RA-013** `[M2]` **Negative Proof Suite:** Automated CI script that mutates core invariants and asserts AnTT rejects every mutation

### Backlog — Milestone 3 (Cross-Platform Reactor & Net)
- [ ] **RA-014** `[M3]` **`PollReactor` (`poll` + `pipe2`):** Portable reactor working immediately on `arm64-macos`, `aarch64-linux`, and `x86_64-linux`
- [ ] **RA-015** `[M3]` **`EpollReactor` (`epoll` + `eventfd2`):** High-scale edge-triggered Linux reactor (`x86_64-linux` + `aarch64-linux` 12B↔16B shim)
- [ ] **RA-016** `[M3]` **`crates/net`:** `AsyncTcpListener`, `AsyncTcpStream`, `AsyncUdpSocket` (try-first + `WouldBlock` register), `sleep`, `timeout`, `Deadline`
- [ ] **RA-017** `[M3]` **Cross-Target Echo & Stress Suite:** Run 64+ concurrent async TCP clients + timeouts on native `arm64-macos`, `linux/arm64` Docker (`FROM scratch`), and `qemu-aarch64 -cpu cortex-a53`

### Backlog — Milestone 4 & 5 (Multi-Thread Pool, `kqueue`, Release)
- [ ] **RA-018** `[M4]` **`PoolRuntime` (Optional `Send` Pool):** 1-word `core::task::Task` on `Arc<TaskNode>` (zero-alloc `Waker`, `will_wake` via `Task::id()`) + `Mutex<Q, Leveled>` wake-outside-lock proof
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
