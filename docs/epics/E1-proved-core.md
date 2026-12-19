# Epic E1 — AnTT-Verified Async Core (`crates/core` / `rattle_async_core`)

**Milestone:** M1 — Proved Async Core
**Goal:** Ship a zero-OS-dependency, confined, pure-Rattle crate (`<= 1,000 LOC`) that serves as the runtime-agnostic async standard for the Rattle ecosystem — formally proved in AnTT with **0 axioms and 0 holes**.

---

## Ticket `RA-007`: Proved Task Lifecycle State Machine (`lifecycle.rt`)

### User Story
As an executor author, I want a machine-checked 6-state task lifecycle transition function so that lost wakeups, concurrent double-polling, and post-completion re-scheduling are mathematically impossible.

### Technical Specification
- States (`u8` encoded for atomic CAS compatibility in executors):
  - `STATE_IDLE = 0` — Suspended, waiting for wakeup.
  - `STATE_SCHEDULED = 1` — In a run queue, awaiting a worker.
  - `STATE_POLLING = 2` — Exclusively owned by one polling worker.
  - `STATE_NOTIFIED = 3` — Woken while `POLLING`; must be re-scheduled if poll returns `Pending`.
  - `STATE_COMPLETED = 4` — Terminal: output stored, future dropped.
  - `STATE_CANCELLED = 5` — Terminal: aborted/dropped early.
- Pure `#![total]` transition functions:
  - `on_wake(state) -> Transition { next, should_enqueue }`
  - `on_begin_poll(state) -> Transition { next, may_poll }`
  - `on_poll_pending(state) -> Transition { next, should_requeue }`
  - `on_poll_ready(state) -> Transition { next, should_notify_join }`
  - `on_cancel(state) -> Transition { next, should_drop_now }`
- AnTT Contracts (`requires` / `ensures`):
  1. **State closure:** Every transition from a valid state (`<= 5`) yields a valid state (`<= 5`).
  2. **Single-poller exclusivity:** `on_begin_poll(s).may_poll == 1` iff `s == STATE_SCHEDULED`, and then `next == STATE_POLLING`.
  3. **No lost wakeups:**
     - `on_wake(STATE_IDLE)` yields `next == STATE_SCHEDULED` and `should_enqueue == 1`.
     - `on_wake(STATE_POLLING)` yields `next == STATE_NOTIFIED` and `should_enqueue == 0`.
     - `on_poll_pending(STATE_NOTIFIED)` yields `next == STATE_SCHEDULED` and `should_requeue == 1`.
     - `on_poll_pending(STATE_POLLING)` yields `next == STATE_IDLE` and `should_requeue == 0`.
  4. **Terminal finality:** `COMPLETED` and `CANCELLED` never transition to `SCHEDULED` or `POLLING`, never enqueue, and never enter poll.

### Acceptance Criteria
- [ ] All transitions are `#[total]` and proved with 0 axioms / 0 holes in AnTT.
- [ ] Standalone verification binary `crates/core/tests/verify_core.rt` compiles via `rattle verdict` on `arm64-macos` and `aarch64-linux` and exits `0`.
- [ ] Negative proof test: changing `on_wake(STATE_POLLING)` to drop the wake fails AnTT verification.

---

## Ticket `RA-008`: Zero-`unsafe` Native-`pin` Combinators (`combinators.rt`)

### User Story
As an async Rattle developer, I want Tokio/futures-style combinators (`Stage`, `Either`, `Join`, `Race`, `Fuse`, `YieldNow`, `join!`, `select!`) built with native Rattle `pin` fields and zero `unsafe`.

### Technical Specification
- `Stage<F, T>`: `Waiting(pin F) | Finished(Option<T>) | Abandoned` — structurally pinned task storage replacing `union` + `pin-project`.
- `Either<A, B>`: `Left(pin A) | Right(pin B)` implementing `Future`.
- `Join<A, B>`: polls both `pin` sub-futures concurrently until both resolve to `(A::Output, B::Output)`.
- `Race<A, B>`: polls both `pin` sub-futures concurrently; returns `EitherOut<A::Output, B::Output>` as soon as either completes (canceling the loser on drop).
- `Fuse<F>`: tracks completion so polling after `Ready` returns `Pending` instead of panicking.
- `YieldNow`: yields once (`Pending`), then `Ready(())`.
- Declarative `join!` and `select!` macros wrapping `Join` and `Race`.

### Acceptance Criteria
- [ ] Zero `unsafe` blocks in `combinators.rt`.
- [ ] Works with non-`Unpin` `async fn` and `async` blocks that hold self-borrows across `.await`.
- [ ] Drop-order tests confirm canceled loser futures are dropped in place.

---

## Ticket `RA-009`: Runtime-Agnostic Async Traits (`traits.rt`)

### User Story
As a protocol library author (HTTP, Postgres, TLS, Redis), I want runtime-agnostic `AsyncRead`, `AsyncWrite`, and `Stream` traits that carry AnTT contracts and don't force `async fn` in traits.

### Technical Specification
- `#[default_in_dyn] pub trait AsyncRead`:
  - `ghost read_gives` (default `⊤`)
  - `fn poll_read(&pin mut self, cx: &mut Context<'_>, buf: &mut [u8]) -> Poll<io::Result<usize>>` (or generic error in `core`)
  - Standalone `ReadFuture` / `ReadExactFuture` (and `final fn` helpers) to avoid re-verifying default methods in every impl.
- `#[default_in_dyn] pub trait AsyncWrite`:
  - `ghost write_gives`
  - `fn poll_write(&pin mut self, cx: &mut Context<'_>, buf: &[u8]) -> Poll<io::Result<usize>>`
  - `fn poll_flush(&pin mut self, cx: &mut Context<'_>) -> Poll<io::Result<()>>`
  - `fn poll_shutdown(&pin mut self, cx: &mut Context<'_>) -> Poll<io::Result<()>>`
- `#[default_in_dyn] pub trait Stream`:
  - `type Item;`
  - `fn poll_next(&pin mut self, cx: &mut Context<'_>) -> Poll<Option<Self::Item>>;`
- `ReactorDriver` / `Interest` / `ReadyEvent` / `TimerDriver` core abstractions.

### Acceptance Criteria
- [ ] Zero `async fn` inside trait definitions (100% compatible with AnTT contract generation).
- [ ] In-memory `SliceReader` and `VecWriter` test impls pass async read/write/stream unit tests.

---

## Ticket `RA-010`: Proved Bounded Ring Buffer & Hashed Timer Wheel Math (`ring.rt`, `wheel.rt`)

### User Story
As an async systems engineer, I want overflow-free, bounds-proved ring-buffer and timer-wheel arithmetic backing channels (`oneshot`, `mpsc`, `Notify`, `Semaphore`) and deadlines.

### Technical Specification
- `RingState { head: u32, len: u32, cap: u32 }` (`0 < cap`, `head < cap`, `len <= cap`):
  - `ring_push(s) -> PushOutcome { next, slot, ok }` — proves `slot < cap`, `next.len == len + 1` when `len < cap`, and unchanged when full.
  - `ring_pop(s) -> PopOutcome { next, slot, ok }` — proves `slot == head < cap`, `next.len == len - 1` when `len > 0`, wrap-around `(head + 1) % cap < cap`.
- `WheelMath` (`SLOTS = 64` per level):
  - `wheel_slot(tick, slots) -> u32` — proves `result < slots`.
  - `deadline_remaining(now_ms, deadline_ms) -> u64` — proves `0` when `deadline <= now`, exact difference `deadline - now` otherwise (no underflow).
  - `clamp_poll_timeout(remaining_ms) -> u32` — clamps safely to `i32::MAX` (`0x7FFF_FFFF`) for POSIX `poll`/`epoll_wait`.

### Acceptance Criteria
- [ ] Proved `#![total]` in AnTT with `0 axioms, 0 holes` inside `verify_core.rt`.
- [ ] Negative proof test: introducing an off-by-one bug in `ring_push` or `deadline_remaining` is rejected by AnTT.
