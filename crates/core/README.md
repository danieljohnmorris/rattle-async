# rattle_async_core

Zero-OS-dependency, AnTT-verified async core standard for [Rattle](https://github.com/anthropics/rattle) (`985 LOC`, `0 unsafe` pinning, `0 axioms`, `0 holes`).

Designed to be shared across any Rattle async runtime (`rattle-async`, `coil`, `rokio`, `ratio`).

## Install

```bash
maraca add rattle_async_core
```

## Included Modules

- **`lifecycle`** — `#![total]` 6-state task transition model (`Idle`, `Scheduled`, `Polling`, `Notified`, `Completed`, `Cancelled`) formally proved in AnTT (`0 axioms`, `0 holes`, single-poller exclusivity, no lost wakeups, terminal finality, safe cancellation).
- **`ring` & `wheel`** — Proved bounded FIFO ring buffer math and overflow-free hashed timer wheel / deadline arithmetic.
- **`combinators`** — Zero-`unsafe` native-`pin` `Stage<F, T>`, `Either<A, B>`, `Join<A, B>`, `Race<A, B>`, `Fuse<F>`, `YieldNow`, plus `join!` and `select!` macros.
- **`traits`** — Runtime-agnostic `AsyncRead`, `AsyncWrite`, `Stream`, `Spawner`, `LocalSpawner`, `TimerDriver`, `ReactorDriver`, plus `read_exact`, `write_all`, `SliceReader`, `VecWriter`.
- **`owned_io`** — Completion-oriented `OwnedBuf`, `BufResult<T, B>`, `OwnedRead`, `OwnedWrite`, `owned_read`, `owned_write` (zero `async fn` in traits, zero `unsafe`).

## Repository & Formal Proofs

Full source, AnTT proofs (`crates/core/tests/verify_core.rt`), and 3-mutation negative test suite: [danieljohnmorris/rattle-async](https://github.com/danieljohnmorris/rattle-async).

## License

Apache-2.0
