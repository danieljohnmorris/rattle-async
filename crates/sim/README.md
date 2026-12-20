# rattle_async_sim

Deterministic virtual-clock simulation runtime (`SimRuntime`, `438 LOC`) for testing Rattle async code with seeded scheduling and zero wall-clock sleeps.

## Install

```bash
maraca add rattle_async_sim
```

## Highlights

- **Virtual Monotonic Clock:** `SimHandle::sleep_ms` and `SimHandle::timeout_ms` advance virtual time instantaneously (**20,408× speedup**: 500 actors spanning 1,000,000 ms in 49 ms wall time).
- **Seed-Reproducible Replay:** Fixed seeds (`SimRuntime::new(42)`) deterministically replay `join!`, `select!`, cancellation drop orders, and channel backpressure.

## Repository

[danieljohnmorris/rattle-async](https://github.com/danieljohnmorris/rattle-async) — Apache-2.0.
