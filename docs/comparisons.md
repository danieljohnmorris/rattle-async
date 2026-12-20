# Comparisons

This page compares `rattle-async` against other async runtimes in the Rattle ecosystem and against Rust's `tokio`.

## Rattle ecosystem

| Project | Targets | Reactor backends | Execution modes | AnTT proofs | `maraca.dev` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `rattle-async` `0.7.0` | `arm64-macos`, `aarch64-linux` (0 LSE), `x86_64-linux` | Inline `Kqueue`, inline `Epoll`, `IoUring` + `LocalIoUring`, inline `Poll` | `CurrentThread`, `LocalSet`, `MultiThread`, `ThreadPerCore`, `LocalIoUring`, `SimCluster` | 7 `#![total]` kernels, 21/21 verdicts, 22 negative mutations | 13/13 base crates verified |
| `coil` | Linux (`x86_64`) | `epoll` | Single-threaded | Partial | Listed |
| `ratio` | Linux (`x86_64`) | `io_uring` / `epoll` | Experimental | Minimal | Not listed |
| `rokio` | Linux | `epoll` | Early prototype | None published | Not listed |

Other Rattle runtimes do not publish standardized cross-platform `-O3` benchmark harnesses, so we do not invent or extrapolate competitor throughput numbers.

## Comparison with `tokio` (Rust)

`rattle-async` follows `tokio`'s runtime ergonomics where they fit Rattle, while adapting to Rattle's ownership model and theorem prover.

| Design choice | `rattle-async` `0.7.0` | `tokio` |
| :--- | :--- | :--- |
| Pinning | Native Rattle `pin` fields (`&pin mut self`), zero `unsafe` pinning | `Pin<P>` with `unsafe` projection helpers (`pin-project-lite`) |
| Wakers | 1-word `core::task::Task` on `Arc`, zero `Waker::from_raw` | `RawWaker` vtable (`unsafe`) |
| Handle passing | Explicit `Handle` / `LocalRuntimeHandle` (no TLS prover barrier) | Implicit thread-local runtime context (`tokio::spawn`) |
| Share-nothing & `io_uring` | Built-in `ThreadPerCore` (`SO_REUSEPORT`) and lock-free `LocalIoUring` | Separate crates (`tokio-uring`, `monoio`, `glommio`) |
| Deterministic network simulation | Built-in `SimRuntime` and `SimCluster` (partitions, drops, jitter, crashes) | Separate crate (`turmoil`) |
| Task observability | Built-in lock-free `RuntimeMetrics` and `TaskDump` | External daemon (`tokio-console`) |
| Formal proofs | 7 `#![total]` AnTT kernels invoked directly by runtime crates | Loom model checking and Miri (no built-in prover) |
| Ecosystem maturity | Young Rattle ecosystem; smaller driver/middleware catalog | Mature multi-year production ecosystem |
