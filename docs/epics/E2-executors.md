# Epic E2 — Executors, Async Sync Primitives & Deterministic `SimRuntime`

**Milestone:** M2 — Executors (`crates/executor`)
**Goal:** Deliver Rattle-native 1-word `core::task::Task` wakers, `CurrentThreadRuntime`, `MultiThreadRuntime` (with `Mutex<Q, Leveled>` wake-outside-lock discipline & `spawn_blocking`), `SimRuntime` (virtual monotonic clock + seeded replay), and async sync primitives (`oneshot`, `mpsc`, `Notify`, `Semaphore`).

---

## Ticket `RA-011`: Zero-Alloc 1-Word `Task` Waker & `CurrentThreadRuntime`

### Technical Specification
- `waker.rt`: Implement `core::task::Task` directly on `Arc<TaskWake>` (1-word inline `Waker::new`, zero heap alloc per create/clone, exact `id() -> usize` from `Arc::as_ptr` so `Waker::will_wake` returns `true` for clones of the same task and `false` for distinct tasks).
- `local.rt`: `CurrentThreadRuntime` (`Runtime::new_current_thread()`):
  - `block_on<F>(fut) -> F::Output` and `block_on_with(|handle| fut)`
  - `handle.spawn<F>(fut) -> JoinHandle<F::Output>` + `JoinHandle::abort_handle()` / `abort()` / `is_finished()`
  - Fair batch turns: snapshot ready queue length at turn start so self-waking tasks never starve I/O or timers.
  - Supports `!Send` local futures + `run_on_threads(n, factory)` for thread-per-core scaling.

### Acceptance Criteria
- [ ] `Waker::will_wake` verified true for same-task clones and false for different tasks.
- [ ] Spawning 100+ tasks with yields, joins, and aborts completes deterministically without lost wakeups.

---

## Ticket `RA-012`: Deterministic Virtual-Clock `SimRuntime` & Async Sync (`sync/`)

### Technical Specification
- `sync/`: `oneshot::channel()`, `mpsc::channel(cap)` (backed by proved `RingState`), `Notify`, `Semaphore` — all runtime-agnostic, waking waiters via standard `Waker`s (NEVER while holding an internal mutex!).
- `sim.rt`: `SimRuntime::new(seed)`:
  - Virtual monotonic clock (`now_ms: u64`, advances automatically to next timer deadline when no task is runnable — zero wall-clock sleeps!).
  - Seeded pseudo-random (xorshift64) task polling order to catch order-dependent bugs and test `Join`, `Race`, `Either`, cancellation drop orders, bounded `mpsc` backpressure, `Semaphore` fairness, and `timeout` expiry deterministically.

### Acceptance Criteria
- [ ] Simulated 10-second timeout test executes in `< 5 ms` wall time.
- [ ] Same seed produces identical event trace; 10+ distinct seeds all pass invariants.

---

## Ticket `RA-013`: Automated Negative Proof Suite

### Technical Specification
- `scripts/prove.py --negative`: clones `verify_core.rt` to a temp file, applies 3 targeted mutations (broken wake transition, broken ring capacity bound, broken deadline underflow guard), and asserts `rattle theorem` exits non-zero on EVERY mutation and emits zero binaries.

### Acceptance Criteria
- [ ] All 3 negative mutations are rejected by AnTT with non-zero exit codes.

---

## Ticket `RA-018`: First-Class `MultiThreadRuntime` & `spawn_blocking`

### Technical Specification
- `pool.rt`: `Runtime::new_multi_thread(workers)`:
  - Shared work queue protected by `Mutex<RunQueue, Leveled>` (strict discipline: push/pop under lock, release guard BEFORE polling or calling `Waker::wake` or dropping a `Waker`!).
  - Worker threads park on `Condvar` (or reactor wait) when queue is empty and wake immediately on enqueue.
  - Task state transitions driven by `crates/core::lifecycle` (`AtomicU8` CAS loop matching the AnTT-proved transition table).
  - `handle.spawn_blocking(f)` offloads blocking/CPU closures onto an OS worker thread and delivers the output via `oneshot`.

### Acceptance Criteria
- [ ] 4-worker `MultiThreadRuntime` completes 200 concurrent tasks + `spawn_blocking` jobs + cross-thread `mpsc` fan-in/fan-out on `arm64-macos` and `aarch64-linux` with zero hangs or data races.
