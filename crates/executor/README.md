# rattle_async_executor

Pure-Rattle async executors (`961 LOC`): `CurrentThreadRuntime`, `MultiThreadRuntime`, `spawn_blocking`, and 1-word zero-allocation `core::task::Task` wakers (zero `Waker::from_raw`, zero `thread_local!`).

## Install

```bash
maraca add rattle_async_executor
```

## Highlights

- **`TaskWaker` / `SignalWaker`** — Inline 8-byte `core::task::Task` on `Arc<TaskWake>` with exact `Task::id()` for `will_wake()`.
- **`CurrentThreadRuntime`** — Single-threaded local executor (`!Send` / `Rc` tasks, fair batch turns, `AbortHandle`, `run_on_threads`).
- **`MultiThreadRuntime`** — Multi-worker executor (`Mutex<_, Leveled>`, wake-outside-lock, proved lifecycle transitions, `spawn_blocking`).
- **`block_on(fut)`** — Zero-TLS top-level convenience runner.

## Repository

[danieljohnmorris/rattle-async](https://github.com/danieljohnmorris/rattle-async) — Apache-2.0.
