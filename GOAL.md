/goal Build, formally verify in AnTT, cross-target test, and publish `danieljohnmorris/rattle-async` — a pure-Rattle, zero-C-dependency, Tokio-familiar async runtime and AnTT-verified async core supporting `arm64-macos`, `aarch64-linux`, and `x86_64-linux`.

## 0. Context & Locked Architecture Decisions (DO NOT DEVIATE)
Read these files FIRST before writing any Rattle or AnTT code:
- `/Users/dan/code/rattle/skills/rattle/SKILL.md`
- `/Users/dan/code/rattle/skills/antt/SKILL.md`
- `/Users/dan/code/rattle/skills/rattle/references/large.md`
- `/Users/dan/code/rattle-async/PLAN.md`
- `/Users/dan/code/rattle-async/PM_BOARD.md`

Environment on this machine:
- Repo workspace: `/Users/dan/code/rattle-async`
- Self-hosted native Apple Silicon Rattle compiler & AnTT prover: `/Users/dan/code/rattle/build/rattle` + `/Users/dan/code/rattle/build/libantt_facade.dylib`
- Rattle stdlib & logic root: `/Users/dan/code/rattle/rattle`
- Native macOS prove driver reference: `/Users/dan/code/rattle/rattle/bootstrap/macos/prove_macos.py` & `rattle-macos`
- GitHub CLI (`gh`) authenticated as `danieljohnmorris`

Locked Product/API Decisions (`1B, 2A, 3B`):
1. **Packaging (1B — Monorepo + Umbrella + Independent Core):**
   - Expose a single batteries-included Tokio-familiar umbrella crate (`crates/rattle_async`: `Runtime`, `block_on`, `task`, `time`, `sync`, `net`, `io`, `select!`, `join!`) for apps & AI agents.
   - Keep `crates/core` (`rattle_async_core`) independently publishable with **ZERO OS dependencies**, confined (`#![total]` / `#[never_panics]` where applicable), `0 axioms`, `0 holes`, `<= 1,000 LOC` so libraries, kernels, and other runtimes (`coil`, `rokio`, `ratio`) can depend on it directly.
   - Support upstream Bazel (`MODULE.bazel` + `BUILD.bazel`), zero-Bazel cross-target CLI (`scripts/build.py`, `scripts/prove.py`), and `shed`/`maraca.dev` manifest readiness.
2. **I/O Trait Model (2A — Borrowed Readiness in v0.1):**
   - Define `AsyncRead`, `AsyncWrite`, `Stream` using **`poll_*(&pin mut self, cx: &mut Context<'_>, ...)`** with `#[default_in_dyn]`, **`ghost` contract members** (e.g., `ghost read_gives` / `ghost write_gives` proving `count <= buf.len()`), and **`final fn` helper methods** (or standalone `async fn`s / future structs).
   - **NEVER** use `async fn` in traits (AnTT forbids clauses on trait `async fn` and rejects generic `async fn` bounded by traits with `async` methods).
   - Reserve `OwnedRead`/`OwnedWrite` (`io_uring`) cleanly for v0.2.
3. **API Sugar & Execution Modes (3B — Explicit Handle + Zero-TLS Sugar + Multi-Thread & Current-Thread):**
   - Primary API passes explicit `Handle` / `Spawner` capabilities (zero `thread_local!` prover walls).
   - Provide zero-TLS top-level convenience sugar: `rattle_async::block_on(fut)`, `Runtime::new_current_thread()`, `Runtime::new_multi_thread(workers)`, `handle.spawn(fut) -> JoinHandle<T>`, `handle.spawn_blocking(f) -> JoinHandle<T>`, `AbortHandle`.
   - Ship **`SimRuntime`** (virtual monotonic clock + seeded deterministic polling) as a first-class executor for deterministic testing.

## 1. Hard Engineering & Proof Discipline Rules
- **Plain `.rt` crate roots only** (never `.rs` roots, so confined verified callers can call library functions).
- **Zero `unsafe` pinning:** Use Rattle's native `pin` struct/enum fields (`Waiting(pin F)`, `&pin mut self`, `drop(&pin mut self)`). Never use `Pin::new_unchecked` / `get_unchecked_mut`.
- **Zero `Waker::from_raw`:** Implement `core::task::Task` directly on a 1-word `Send + Sync + 'static` handle (`Arc<TaskWake>` / `OneWord` inline — 0 heap alloc per wake/clone and exact `will_wake()` via `Task::id()`).
- **Zero C code & zero FFI axioms.**
- **Zero proof cheating:** NEVER weaken contracts, strengthen `requires`, add `axioms`, `sorry`, `admit`, or `proved = False` to a proved target to make a build pass. Every proved contract MUST be stress-tested with a **negative test** (mutate an invariant/body and assert AnTT rejects it!).
- **Keep every crate `<= 1,000 LOC`** and types shallow (avoid hitting `--max-type-depth` 128).
- Format `.rt` code consistently (100-col, 4-space indent, named `requires`/`ensures` clauses, labeled loops) and `.antt` files (2-space indent, explicit imports).

## 2. Milestones & Concrete Deliverables

### Milestone 0 — Public Repo & Build/Prove Harness (`RA-006`)
- Add `LICENSE` (Apache-2.0), `scripts/build.py` (wraps `/Users/dan/code/rattle/build/rattle build --unproved` for `--target arm64-macos|aarch64-linux|x86_64-linux` with multi-crate workspace wiring), and `scripts/prove.py` (wraps `/Users/dan/code/rattle/build/rattle logic/contracts/theorem/verdict` with cached logic in `/Users/dan/code/rattle/build/logic-cache` + negative proof runner).
- Add upstream-compatible `MODULE.bazel` and `BUILD.bazel` files across all crates (`crates/core`, `crates/executor`, `crates/reactor`, `crates/net`, `crates/rattle_async`).
- Verify a minimal hello-world smoke build compiles & executes on `arm64-macos` and cross-compiles to `aarch64-linux` & `x86_64-linux`.
- Commit initial scaffold and create public GitHub repo `danieljohnmorris/rattle-async` via `gh repo create danieljohnmorris/rattle-async --public --source=. --remote=origin --push` (add clear repo description & topics: `rattle`, `antt`, `async`, `formal-verification`, `arm64`, `systems-programming`).

### Milestone 1 — AnTT-Verified `crates/core` (`rattle_async_core`) (`RA-007`..`RA-010`)
Implement and formally verify in pure `.rt` + AnTT (`specs/`, `proofs/`, `0 axioms`, `0 holes`):
1. **`lifecycle.rt` (Task State Machine):** Pure `#![total]` 6-state transition model (`Idle`, `Scheduled`, `Polling`, `Notified`, `Completed`, `Cancelled`) with machine-checked AnTT theorems proving:
   - Single-poller exclusivity (only `Scheduled -> Polling` enters poll)
   - No lost wakeups (wake during `Polling -> Notified`; `Pending` from `Notified -> Scheduled`)
   - Terminal finality (`Completed` and `Cancelled` never re-enter `Scheduled` or `Polling`)
   - Safe cancellation & idempotent abort
2. **`ring.rt` & `wheel.rt` (Bounded Ring Buffer & Hashed Timer Wheel Math):**
   - Pure `#![total]` power-of-two ring buffer index/capacity arithmetic (proved in-bounds, FIFO count invariants, overflow-free wraparound) backing `oneshot`, bounded `mpsc`, `Notify`, and `Semaphore`.
   - Pure `#![total]` timer wheel tick/slot/deadline arithmetic (proved monotonic, in-range slot indices, overflow-free saturating deadline delta).
3. **`combinators.rt` (Zero-`unsafe` Native-`pin` Combinators):**
   - `Stage<F, T>` (`Waiting(pin F)` / `Finished(Option<T>)` / `Abandoned`)
   - `Either<A, B>` (`Left(pin A)` / `Right(pin B)`)
   - `Join<A, B>`, `Race<A, B>`, `Fuse<F>`, `YieldNow`
   - Declarative `join!` and `select!` macros (where supported by Rattle `macro_rules!`).
4. **`traits.rt` (Runtime-Agnostic Traits):**
   - `AsyncRead`, `AsyncWrite`, `Stream` (`poll_*(&pin mut self)` + `#[default_in_dyn]` + `ghost` members + `final fn` helpers)
   - `Spawner`, `TimerDriver`, `ReactorDriver`
5. **Standalone AnTT Proof Verification Binary (`crates/core/tests/verify_core.rt` + `proofs.antt`):**
   - Must pass `scripts/prove.py` (`rattle theorem` + `rattle verdict`) with **0 axioms, 0 holes** emitting BOTH a signed `arm64-macos` Mach-O AND a static-PIE `aarch64-linux` ELF that exit `0`!
   - Must pass a **negative proof test** (mutating a lifecycle/ring/wheel postcondition MUST cause AnTT to exit non-zero and emit no binary).

### Milestone 2 — Executors (`crates/executor`): `CurrentThread`, `MultiThread`, `SimRuntime` (`RA-011`..`RA-013`, `RA-018`)
1. **`Waker` (`waker.rt`):** Zero-alloc 1-word `core::task::Task` implementation on `Arc<TaskWake>` with exact `Task::id()` so `Waker::will_wake` works accurately (test `will_wake` true for clones, false for distinct tasks!).
2. **`CurrentThreadRuntime` (`local.rt`):**
   - `Runtime::new_current_thread()`, `block_on`, `handle.spawn(fut) -> JoinHandle<T>`, `AbortHandle`, `yield_now`, fair batch turns (tasks ready at turn start run once per turn so self-waking tasks never starve I/O or timers), `!Send` local task support, and `run_on_threads(n, factory)`.
3. **`MultiThreadRuntime` (`pool.rt`):**
   - `Runtime::new_multi_thread(workers)` with worker thread pool, `Mutex<RunQueue, Leveled>` (strict discipline: NEVER call `wake()` or drop a `Waker` while holding the queue lock!), atomic task state transitions driven by `crates/core::lifecycle`, cross-thread wakeups, `JoinHandle<T>`, `AbortHandle`, and `spawn_blocking` offload.
4. **`SimRuntime` (`sim.rt`):**
   - Virtual monotonic `Clock` + seeded deterministic scheduler replaying `Join`, `Race`, `Either`, cancellation drop orders, `sleep`/`timeout`, and bounded `mpsc`/`oneshot`/`Semaphore`/`Notify` backpressure deterministically with zero wall-clock sleeps!

### Milestone 3 — Cross-Platform Reactor (`crates/reactor`), Async Net (`crates/net`) & Umbrella (`crates/rattle_async`) (`RA-014`..`RA-017`)
1. **`PollReactor` (`crates/reactor/src/poll.rt`):**
   - Built on `std::os::linux::poll` + non-blocking `pipe2` self-pipe wakeup so the exact same pure-Rattle code runs natively on **`arm64-macos`**, **`aarch64-linux`**, AND **`x86_64-linux`** with zero compiler patches!
2. **`EpollReactor` (`crates/reactor/src/epoll.rt`):**
   - Built on `std::os::linux::{epoll_create1, epoll_ctl_add, epoll_ctl_mod, epoll_ctl_del, epoll_pwait, eventfd2}` (edge-triggered `EPOLLET` + `eventfd2` cross-thread wakeup) for **`aarch64-linux`** (leveraging `linux_runtime.rt`'s 12B<->16B `epoll_event` translation) and **`x86_64-linux`**.
   - Auto-select `EpollReactor` on Linux and `PollReactor` on macOS (or selectable via `ReactorKind`), sharing one `ReactorDriver` interface.
3. **`crates/net`:**
   - `AsyncTcpListener`, `AsyncTcpStream`, `AsyncUdpSocket` over non-blocking `std::net` (`set_nonblocking(true)`), try-first-then-register-on-`WouldBlock` fast path, implementing `AsyncRead` / `AsyncWrite`.
   - `time::sleep`, `time::timeout`, `time::Deadline` backed by the proved timer wheel + reactor poll timeout.
4. **Umbrella Crate (`crates/rattle_async`):**
   - Clean Tokio-familiar re-exports: `rattle_async::{Runtime, Handle, block_on, task, time, sync, net, io}` + `join!` / `select!`.

### Milestone 4 — Flagship Examples, Benchmarks, Cross-Target Gates & Packaging (`RA-017`, `RA-020`)
Build and run real flagship examples:
1. `examples/tcp_echo` — Concurrent async TCP echo server + test harness spawning 32–64 concurrent clients exchanging payloads + verifying byte-for-byte integrity and timeouts.
2. `examples/http_server` — Minimal async HTTP/1.1 server on `rattle_async` handling concurrent keep-alive / pipelined requests + graceful shutdown via `Notify` / `timeout`.
3. `examples/sim_deterministic` — Deterministic virtual-clock simulation proving cancellation drop order, channel backpressure, and timeout races across multiple seeds.

## 3. Mandatory Verification Gates (ALL MUST PASS WITH REAL COMMAND OUTPUT)
1. **Gate 1 (AnTT Formal Verification + Negative Check):**
   - `rattle theorem` + `rattle verdict` passes with **0 axioms, 0 holes** on `crates/core` for both `--target arm64-macos` and `--target aarch64-linux`; both emitted binaries run and exit `0`.
   - Negative test: mutating a proved contract causes AnTT to fail (`exit != 0`) and emit zero binary.
2. **Gate 2 (Deterministic `SimRuntime` + Executor Suite):**
   - All `SimRuntime`, `CurrentThreadRuntime`, `MultiThreadRuntime`, `spawn_blocking`, `Waker::will_wake`, `Join`, `Race`, `Either`, `AbortHandle`, `oneshot`, `mpsc`, `Notify`, and `Semaphore` tests pass natively on `arm64-macos`.
3. **Gate 3 (Native Apple Silicon `arm64-macos` Real Async Net):**
   - `examples/tcp_echo` and `examples/http_server` compile natively via `build/rattle` (`--target arm64-macos`, zero C compiler / LLVM / `ld`), pass `codesign -v -v`, and pass real loopback multi-client concurrency + timeout integration tests.
4. **Gate 4 (ARM64 Linux `aarch64-linux` Docker `FROM scratch` + Pi Zero 2 W `cortex-a53` Gate):**
   - Cross-compile proved `core` binary + `tcp_echo` + `EpollReactor` test to `--target aarch64-linux`.
   - Verify ELF64 static-PIE (`readelf` / `file`, zero `PT_INTERP`), verify **0 LSE opcodes** via disassembly (`objdump`), and execute successfully inside `linux/arm64` Docker (`FROM scratch` if available, or standard `linux/arm64` container) AND under `qemu-aarch64 -cpu cortex-a53` if installed (document exact environment results).
5. **Gate 5 (x86-64 Linux ELF + Packaging Hygiene):**
   - Cross-compile to `--target x86_64-linux` cleanly (verify valid ELF64 output).
   - Add `Rattle.toml` (`shed`) and `maraca.toml` (seed metadata for `rattle_async_core` and `rattle_async`) and verify `BUILD.bazel` consistency.
6. **Gate 6 (Docs, PM Board & Public GitHub Push):**
   - Update `README.md` (with quickstart, architecture summary, verified gate results, and binary sizes/benchmarks), `PM_BOARD.md`, and `docs/pm-board.html` to reflect every completed ticket.
   - Commit cleanly in logical commits, push `main` to `https://github.com/danieljohnmorris/rattle-async`, and tag `v0.1.0` once all gates are green.

Do not stop until every gate above has been executed and verified with real output, or clearly report any concrete compiler/environment blocker with exact repro steps.
