# `rattle-async` — Architecture & Verification Plan

## 1. Mission & Locked Architecture Decisions (`1B, 2A, 3B`)

Build the **adoption-first, formally verified async stack** for Anthropic's Rattle language — combining **Tokio's winning batteries-included UX on the outside** with **Rattle's AnTT-verified pure-Rattle architecture on the inside**:

- **Locked Decision 1B (Packaging):** One monorepo (`rattle-async`) exporting a single batteries-included umbrella crate (`rattle_async`: `Runtime`, `block_on`, `task`, `time`, `sync`, `net`, `io`, `select!`, `join!`) **AND** an independently publishable, zero-OS-dep, `#![total]`/`0 axioms` core crate (`rattle_async_core`) for `maraca.dev`, Bazel, `shed`, and other runtimes (`coil`, `rokio`, `ratio`).
- **Locked Decision 2A (I/O Traits):** Nail borrowed readiness (`AsyncRead`, `AsyncWrite`, `Stream` via `poll_*(&pin mut self)` + `ghost` contracts + `final fn` helpers) in v0.1; add owned completion (`OwnedRead` / linear `Op` for `io_uring`) cleanly in v0.2 with zero breaking changes.
- **Locked Decision 3B (API Sugar):** Primary verified API uses explicit `Handle` / `Spawner` (zero `thread_local!` prover walls), paired with zero-TLS top-level convenience sugar (`rattle_async::block_on(fut)`, `Runtime::new_multi_thread(n)`, `Runtime::new_current_thread()`, `spawn_blocking`).
- **Zero C deps, all 3 targets:** Native **`arm64-macos`** (Apple Silicon), **`aarch64-linux`** (Raspberry Pi / Graviton / `FROM scratch` Docker), and **`x86_64-linux`**.

---

## 2. Why NOT "Full Tokio Style" by Default?

"Full Tokio style" means: a monolithic crate bundling traits + timers + channels + reactor + a **global work-stealing multi-threaded executor** with implicit TLS (`tokio::spawn`) and `Send + 'static` tasks.

In Rattle, adopting that model as the foundation creates six compounding penalties:

| # | Full Tokio Pattern | Why It Hurts in Rattle | `rattle-async` Solution |
|---|---|---|---|
| 1 | **Work-stealing forces `Send + 'static` everywhere** | Every value held across `.await` must be `Send`, and every `&T` held across `.await` must also prove `T: Sync`. Bans `Rc`, `RefCell`, and stack borrows; forces `Arc<Mutex<T>>` everywhere. | **Thread-per-core (`LocalRuntime`) by default** — tasks stay on their core (`!Send` allowed, zero hot-path locks), scaled across cores via `SO_REUSEPORT`. Add optional `Send` pool in M4. |
| 2 | **Atomic work-stealing proofs explode in AnTT** | Proving lock-free Chase-Lev deques + bit-packed CAS task state under weak memory (x86-TSO / ARMv8.0 LL/SC) is huge; `Waker` calls also have no visible postconditions in AnTT today. | **Decoupled proved state machine** in `crates/core` (pure `#[total]` transitions: no lost wakeups, single-poller exclusivity, terminal `Done`), executed without races in `LocalRuntime`. |
| 3 | **Monolithic runtime lock-in** | Rust's biggest async regret: bundling `AsyncRead`/`AsyncWrite`, timers, and executor split the ecosystem. Rattle already has 3 incompatible runtimes (`coil`, `rokio`, `ratio`). | **Strict 4-crate layering** — `core` has zero OS deps so libraries depend only on `rattle_async_core`. |
| 4 | **Implicit global TLS (`tokio::spawn`)** | Rattle `thread_local!` `with()` is `#[partial]`, main thread doesn't run TLS drops, and TLS causes prover friction (documented in `xuckless/ratio`). | **Explicit capability handles** (`Handle` / `Spawner` passed explicitly, matching Rattle's effect discipline). |
| 5 | **Non-deterministic testing** | Real OS threads + random work stealing + wall-clock `Instant` make race/timeout/cancellation bugs hard to reproduce. | **First-class `SimRuntime`** with virtual clock + seeded deterministic polling over the exact same `async` code. |
| 6 | **Missing Rust internals (`union`, `Pin::*_unchecked`, unwinding)** | Tokio relies on `union`, `Pin::get_unchecked_mut`, `RawWaker` pointer tagging, and `catch_unwind` (`JoinError::is_panic()`). In Rattle panics abort (`SIGILL`), `Pin::*_unchecked` is refused, and `Waker::from_raw` boxes every clone. | **Rattle-native idioms**: `pin` enum fields (`Stage<F, T>`), 1-word inline `core::task::Task` (`Arc<TaskNode>`), explicit `Result` + `#[never_panics]` proofs. |

---

## 3. Crate Architecture (4 Clean Layers)

### Crate 1: `rattle_async_core` (Pure Rattle `.rt`, `#![total]` where possible, AnTT-verified)
- **Task Lifecycle State Machine (`lifecycle.rt`)**: Pure state transition function (`Idle`, `Scheduled`, `Polling`, `Notified`, `Completed`, `Cancelled`) with machine-checked AnTT theorems:
  1. *Single-poller exclusivity*: Only `Scheduled → Polling` enters poll.
  2. *No lost wakeups*: Waking during `Polling` transitions to `Notified`, guaranteeing a re-schedule on `Pending`.
  3. *Terminal finality*: `Completed` and `Cancelled` never re-enter `Scheduled` or `Polling`.
  4. *Safe cancellation*: Dropping mid-flight transitions cleanly without double-drop.
- **Native-`pin` Combinators (`combinators.rt`)**: Zero `unsafe`!
  - `Stage<F, T>` (`Waiting(pin F)` / `Finished(Option<T>)` / `Abandoned`)
  - `Either<A, B>` (`Left(pin A)` / `Right(pin B)`)
  - `Join<A, B>`, `Race<A, B>`, `Fuse<F>`, `YieldNow`
- **Runtime-Agnostic Traits (`traits.rt`)**:
  - `AsyncRead`, `AsyncWrite`, `Stream`, `Spawner`, `TimerDriver`, `ReactorDriver`
- **Verified Data Structures (`sync/`, `wheel.rt`)**:
  - Bounded ring buffer & `oneshot` / `mpsc` / `Notify` / `Semaphore`
  - Pure hashed/hierarchical timer wheel index & deadline math (proved overflow-free & monotonic)

### Crate 2: `rattle_async_executor` (`.rt`, AnTT memory-safe + leveled-lock deadlock checks)
- **`CurrentThreadRuntime` (`Runtime::new_current_thread()`):** Single-threaded / thread-per-core executor (`block_on`, `spawn` → `JoinHandle<T>`, `AbortHandle`, `run_on_threads(n, factory)`). Fair turn-based polling (`!Send` allowed, zero hot-path locks).
- **`MultiThreadRuntime` (`Runtime::new_multi_thread(n)` — First-Class Pillar!):** Multi-core `Send` worker pool using Rattle's native 1-word `core::task::Task` on `Arc<TaskNode>` (zero-alloc `Waker` with `Task::id()` for `will_wake`) + `Mutex<Q, Leveled>` (statically proving no `wake()` or `drop(Waker)` while holding the scheduler lock!) + `spawn_blocking` offload pool.
- **`SimRuntime`:** Deterministic executor with virtual monotonic `Clock` + seeded task ordering — zero syscalls, fast exhaustive testing of timeouts, cancellation, and races.

### Umbrella Crate: `rattle_async` (`crates/rattle_async` — Tokio-Familiar Batteries Facade)
- Re-exports `Runtime`, `block_on` (zero-TLS local wrapper), `task`, `time`, `sync`, `net`, `io`, `select!`, and `join!` under one coherent import for apps & AI agents.

### Crate 3: `rattle_async_reactor` (Thin `#[unconfined]` OS Edge)
- **`PollReactor` (Portable — M2a)**: Built on `std::os::linux::poll` + `pipe2` self-pipe wakeup. Runs **today** with zero compiler changes on **`arm64-macos`**, **`aarch64-linux`**, and **`x86_64-linux`**.
- **`EpollReactor` (Linux High-Scale — M2b)**: Built on `epoll_create1` / `epoll_ctl_{add,mod,del}` / `epoll_pwait` (edge-triggered `EPOLLET`) + `eventfd2`. Runs on **`x86_64-linux`** and **`aarch64-linux`** (leveraging `linux_runtime.rt`'s 12B↔16B `epoll_event` translation).
- **`KqueueReactor` (macOS High-Scale — M5 Optional)**: Wire `_kqueue`/`_kevent` into `darwin.rt` (or `epoll`-on-`kqueue` shim in `runtime.rt`) for O(1) native Apple Silicon scaling.

### Crate 4: `rattle_async_net` (`.rt` over `std::net` + `ReactorDriver`)
- `AsyncTcpListener`, `AsyncTcpStream`, `AsyncUdpSocket` (non-blocking sockets via `set_nonblocking(true)` / `ioctl_fionbio`, try-first-then-register-on-`WouldBlock` fast path, implementing `AsyncRead`/`AsyncWrite`).
- `sleep(Duration)`, `timeout(Duration, F)`, `Deadline` (single reusable timer slot per connection).

---

## 4. Build, Test & Verification Matrix

| Mode | Command / Tool | Targets | Proof Level |
|---|---|---|---|
| **Core Formal Proofs (Zero-Bazel)** | `scripts/prove.py` (`build/rattle theorem` + `verdict`) | `arm64-macos`, `aarch64-linux`, `x86_64-linux` | Full AnTT (`0 axioms`, `0 holes`) |
| **Cross-Target Build & Test** | `scripts/build.py` (`build/rattle build --unproved`) | `arm64-macos` (native), `aarch64-linux` (Docker + `qemu-aarch64 -cpu cortex-a53`), `x86_64-linux` | Runtime integration + differential tests |
| **Upstream Bazel** | `bazel build //...` / `bazel run //crates/core:core.dev` | `x86_64-linux` | Full multi-crate AnTT verification |
| **Package Manifests** | `BUILD.bazel`, `Rattle.toml` (`shed`), `maraca.toml` (`maraca`) | Cross-ecosystem ready | `proved = true` for `core` |

---

## 5. Verification Gates (Before Tagging v0.1.0)

1. **Gate 1 (AnTT Core Verdict):** `crates/core` formal verification passes with **0 axioms, 0 holes** via `rattle theorem` + `rattle verdict` for both `arm64-macos` and `aarch64-linux`, plus negative proof tests (intentionally mutated invariants MUST be rejected by AnTT).
2. **Gate 2 (Deterministic Simulation):** `SimRuntime` test suite verifies `Join`, `Race`, `Either`, cancellation drop order, timer wheel wrap/ordering, and bounded `mpsc`/`oneshot` backpressure across seeded schedules.
3. **Gate 3 (Native Apple Silicon `arm64-macos`):** Async TCP echo server + concurrent clients + `timeout` + `sleep` runs natively via `PollReactor` (`poll` + `pipe2`) with zero C compiler / LLVM / `ld`.
4. **Gate 4 (ARM64 Linux `aarch64-linux`):** Same async TCP echo + timers + `EpollReactor` (`epoll` + `eventfd2`) passes inside `linux/arm64` Docker (`FROM scratch`) and under `qemu-aarch64 -cpu cortex-a53` (`0` LSE opcodes).
5. **Gate 5 (x86-64 Linux ELF):** Clean cross-compiled `x86_64-linux` static-PIE ELF emission + Bazel rule validation.
