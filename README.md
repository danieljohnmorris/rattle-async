<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
    <img src="docs/assets/logo.svg" alt="rattle-async" height="44">
  </picture>
</p>

An asynchronous networking runtime for [Rattle](https://github.com/anthropics/rattle).

- **Fast**: inline OS reactors (`kqueue`, `epoll`, `io_uring`, `poll`) and lock-free worker deques avoid dedicated reactor threads and extra wake hops.
- **Reliable**: uses Rattle's native `pin` fields, one-word `core::task::Task` wakers, and explicit `Handle` passing with zero C code and zero `unsafe` pinning.
- **Deterministic**: includes `SimRuntime` and `SimCluster` to replay multi-host TCP topologies, packet drops, partitions, and crashes from a single seed.

[![CI](https://github.com/danieljohnmorris/rattle-async/actions/workflows/ci.yml/badge.svg)](https://github.com/danieljohnmorris/rattle-async/actions/workflows/ci.yml)
[![rattle_async_core proof](https://maraca.dev/badge/rattle_async_core.svg)](https://maraca.dev/#/seeds/rattle_async_core)
[![rattle_async_core score](https://maraca.dev/badge/rattle_async_core.svg?metric=score)](https://maraca.dev/#/seeds/rattle_async_core)
[![rattle_async proof](https://maraca.dev/badge/rattle_async.svg)](https://maraca.dev/#/seeds/rattle_async)
[![rattle_async score](https://maraca.dev/badge/rattle_async.svg?metric=score)](https://maraca.dev/#/seeds/rattle_async)
[![Docs](https://img.shields.io/badge/docs-rattle--async-1d4ed8)](https://danieljohnmorris.github.io/rattle-async/)
[![License](https://img.shields.io/badge/license-Apache--2.0-555)](LICENSE)

[Website](https://danieljohnmorris.github.io/rattle-async/) |
[Tutorial](https://danieljohnmorris.github.io/rattle-async/tutorial/index.html) |
[API Reference](https://danieljohnmorris.github.io/rattle-async/api.html) |
[Claims Table](docs/claims.md) |
[Benchmarks](BENCHMARKING.md)

## Overview

Rattle's standard library provides `Future`, `Poll`, and `Waker`, leaving scheduling and non-blocking I/O to libraries. `rattle-async` supplies those pieces:

- Single-thread, multi-thread work-stealing, share-nothing thread-per-core, and Linux `io_uring` schedulers under one `RuntimeBuilder`.
- Non-blocking TCP (IPv4 and IPv6), UDP, Unix domain sockets, async RFC 1035 DNS, monotonic timers, and channels.
- Synchronous bridging (`SyncBridge`) and structured graceful shutdown (`GracefulShutdown`).
- A standalone zero-OS-dependency core crate (`rattle_async_core`) for library authors who only need `AsyncRead`, `AsyncWrite`, `Stream`, combinators, and proved state-machine transitions.

Supported targets: `arm64-macos`, `aarch64-linux` (static-PIE, zero ARMv8.1 LSE opcodes), and `x86_64-linux` (static-PIE).

## When not to use `rattle-async`

Async I/O is worth its complexity when a program holds many concurrent network connections or timers open at once. Consider a simpler setup if your workload fits one of these cases:

- **CPU-bound batch jobs**: spawn OS threads with `std::thread` directly, or offload heavy computation via `handle.spawn_blocking`.
- **Sequential scripts and CLI tools**: blocking `std::fs` and `std::net` are simpler and easier to read. If you only need occasional async calls from sync code, wrap one runtime in `SyncBridge`.
- **Reading large local files**: OS filesystems lack portable non-blocking readiness for regular files; plain threads or `spawn_blocking` work better unless you target Linux `io_uring`.
- **Protocol crates that should stay runtime-agnostic**: depend on `rattle_async_core` alone so callers can pick any executor.

## Example

Add `rattle_async` from [maraca.dev](https://maraca.dev):

```sh
maraca add rattle_async
```

A TCP echo server using the default multi-threaded runtime:

```rust
use rattle_async::run;

#[partial]
#[unconfined]
fn main() -> u8 {
    let res = run(|h| async move {
        let listener = h.tcp_bind_addr("127.0.0.1:8080")?;
        while let Ok((mut socket, _peer)) = listener.accept().await {
            let _ = h.spawn(async move {
                let mut buf = [0u8; 4096];
                while let Ok(n) = socket.read(&mut buf).await {
                    if n == 0 || socket.write_all(&buf[..n]).await.is_err() {
                        break;
                    }
                }
            });
        }
        Ok::<(), std::io::Error>(())
    });
    if res.is_ok() { 0 } else { 1 }
}
```

For a complete server with RESP2 framing, shared state, pub/sub channels, and graceful shutdown, see [`examples/mini_redis`](examples/mini_redis/src/main.rt) and the step-by-step [Mini-Redis tutorial](https://danieljohnmorris.github.io/rattle-async/tutorial/index.html). Additional examples (`tcp_echo`, `http_server`, `sim_deterministic`) live in [`examples/`](examples/).

## Execution modes

All six modes share `RuntimeBuilder` and the same task code:

| Mode | Entry point | Best suited for |
| :--- | :--- | :--- |
| `CurrentThread` | `run_local(\|h\| ...)` | Single-threaded services and tests with inline reactor parking |
| `LocalSet` | `LocalSet::new()` | `!Send` tasks running standalone or beside a multi-threaded pool |
| `MultiThread` | `run(\|h\| ...)` | General-purpose network servers with work-stealing and LIFO scheduling |
| `ThreadPerCore` | `RuntimeBuilder::new_thread_per_core(n).run(...)` | Share-nothing per-core servers with `SO_REUSEPORT` |
| `IoUring` | `rattle_async_uring::run_thread_per_core_uring(...)` | Linux completion-based I/O with owned DMA buffers |
| `SimCluster` | `RuntimeBuilder::new_sim_cluster(seed).build_sim_cluster()` | Seeded virtual-clock fault testing for distributed protocols |

## Verified invariants

Core scheduler, channel, `io_uring`, and DNS state transitions are proved at compile time in AnTT (`0 axioms`, `0 holes`), and the runtime crates call those proved functions directly:

| Invariant | Bug class prevented | Proof |
| :--- | :--- | :--- |
| 6-state task lifecycle & LIFO cap (`<= 3`) | Lost wakeups during poll, double-polling, FIFO worker starvation | [`verify_core.rt`](crates/core/tests/verify_core.rt), [`verify_runtime_laws.rt`](crates/core/tests/verify_runtime_laws.rt) |
| 4-state `io_uring` cancellation/CQE ownership | Freeing an in-flight DMA buffer before the kernel returns its CQE | [`verify_uring.rt`](crates/uring/tests/verify_uring.rt) |
| RFC 1035 pointer offset strictly decreasing (`<= 16` hops) | Infinite DNS decompression loops and malformed-packet panics | [`verify_dns.rt`](crates/dns/tests/verify_dns.rt) |

## Verification and documentation

- [Claims Table](docs/claims.md): separates what is proved in AnTT from what is tested live and what stays in the trusted computing base.
- [Formal Proofs](docs/proofs.md): theorem inventory, verification commands, and negative mutation suite.
- [Benchmarks](BENCHMARKING.md): hardware, methodology, and reproducible dev and `-O3` measurements.
- [Roadmap](ROADMAP.md): planned work and open compiler dependencies.
- [Security Policy](SECURITY.md): verification boundary, audit status, and vulnerability reporting.

For TLS 1.3 over `rattle-async` (or synchronous sockets), see [rattle-tls](https://github.com/danieljohnmorris/rattle-tls).

## Contributing

Bug reports, pull requests, and proof-gap issues are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) and our [Code of Conduct](CODE_OF_CONDUCT.md) before opening a PR.

## License

Licensed under the [Apache-2.0 License](LICENSE).
