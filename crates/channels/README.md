# `rattle_async_channels`

Tokio-parity multi-consumer channels and async locks for `rattle-async`: `broadcast` (with exact lag detection), `watch` (monotonic version tracking), `AsyncMutex<T>`, `AsyncRwLock<T>`, and `Barrier` — paired with the `#![total]` AnTT protocol proof kernel `crates/sync/tests/verify_channels.rt` (`0 axioms`, `0 holes`).
