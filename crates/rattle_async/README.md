# rattle_async

Batteries-included, Tokio-familiar, pure-Rattle async runtime umbrella (`287 LOC` facade; `5,244 LOC` across 7 `<=1,000 LOC` crates, zero C code, zero `unsafe` pinning).

## Install

```bash
maraca add rattle_async
```

## Highlights

- **Tokio-Familiar API:** `Runtime::new_multi_thread(n)`, `Runtime::new_current_thread()`, `Handle`, `block_on`, `spawn`, `spawn_blocking`, `join!`, `select!`, `oneshot`, bounded `mpsc`, `Notify`, `Semaphore`, `AsyncTcp*`, `AsyncUdp*`, `sleep_ms`, `timeout_ms`.
- **Dual AnTT Verification:** Core lifecycle/ring/wheel kernel + sync primitives kernel formally proved (`0 axioms`, `0 holes`, `6/6` negative mutations rejected).
- **Cross-Platform:** Native `arm64-macos` (`KqueueReactor` / `PollReactor`), `aarch64-linux` static-PIE (`0` LSE / Cortex-A53 safe, `EpollReactor`), `x86_64-linux`, plus deterministic `SimRuntime`.

## Repository & Releases

[danieljohnmorris/rattle-async](https://github.com/danieljohnmorris/rattle-async) — Apache-2.0.
