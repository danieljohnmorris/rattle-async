# rattle_async_sync

Async synchronization primitives for [Rattle](https://github.com/anthropics/rattle) (`614 LOC`, wake-outside-lock leveled mutexes, AnTT-verified protocol kernel with `0 axioms`, `0 holes`).

## Install

```bash
maraca add rattle_async_sync
```

## Primitives

- **`oneshot`** — Single-shot value channel (proved single delivery, no double-send, dropped-sender value preservation).
- **`mpsc_channel`** — Bounded FIFO multi-producer single-consumer channel backed by `rattle_async_core::ring`.
- **`Semaphore`** — Permit-conserving async semaphore (proved zero underflow/overflow, exact waiter wakeups).
- **`Notify`** — Coalesced single-permit `notify_one()` and monotonic broadcast-epoch `notify_waiters()`.

## Repository & Formal Proofs

Source, AnTT proofs (`crates/sync/tests/verify_sync.rt`), and negative mutation suite: [danieljohnmorris/rattle-async](https://github.com/danieljohnmorris/rattle-async).

## License

Apache-2.0
