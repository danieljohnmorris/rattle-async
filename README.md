# rattle-async

An async runtime for [Rattle](https://github.com/anthropics/rattle) with native OS reactors, deterministic network simulation, and machine-checked concurrency kernels.

At a high level, `rattle-async` provides:

- Multi-threaded work-stealing, single-threaded inline parking, share-nothing thread-per-core, and Linux `io_uring` execution modes under one builder.
- Native non-blocking TCP, UDP, async RFC 1035 DNS, timers, channels, and filesystem helpers with zero C code.
- Built-in deterministic virtual-time (`SimRuntime`) and multi-host fault simulation (`SimCluster`) for testing partitions, drops, and crashes without wall-clock sleeps.
- Seven `#![total]` AnTT-proved kernels (`0 axioms`, `0 holes`) invoked directly by runtime code.

[![CI](https://github.com/danieljohnmorris/rattle-async/actions/workflows/ci.yml/badge.svg)](https://github.com/danieljohnmorris/rattle-async/actions/workflows/ci.yml)
[![maraca.dev](https://img.shields.io/badge/maraca.dev-0.7.0-0f766e)](https://maraca.dev)
[![Docs](https://img.shields.io/badge/docs-rattle--async-1d4ed8)](https://danieljohnmorris.github.io/rattle-async/)
[![License](https://img.shields.io/badge/license-Apache--2.0-555)](LICENSE)

[Website](https://danieljohnmorris.github.io/rattle-async/) |
[Tutorial](https://danieljohnmorris.github.io/rattle-async/tutorial.html) |
[From Tokio](https://danieljohnmorris.github.io/rattle-async/from-tokio.html) |
[Formal Proofs](docs/proofs.md) |
[Benchmarks](docs/benchmarks.md) |
[Comparisons](docs/comparisons.md) |
[Security Audit](docs/security-audit-deepseek.md)

## Overview

`rattle-async` brings Tokio-style async networking to Rattle while using Rattle's own language primitives: native `pin` fields (`&pin mut self`, zero `unsafe` pinning), one-word `core::task::Task` wakers (zero `Waker::from_raw`), and explicit `Handle` passing so user code avoids thread-local prover barriers.

The repository is split into 13 base crates (`<= 1,000 LOC` each) that build with stock Rattle `0.1.0` and publish to `maraca.dev`, plus an optional Linux `rattle_async_uring` crate for native `io_uring` and lock-free ring-per-thread `LocalIoUring`. Library authors who only need async traits, combinators, and proved state-machine laws can depend directly on the zero-OS-dependency `rattle_async_core` crate.

Targets supported: `arm64-macos` (inline `kqueue`), `aarch64-linux` (inline `epoll` / `io_uring`, static-PIE, zero ARMv8.1 LSE instructions), and `x86_64-linux` (static-PIE).

## Example

Add `rattle_async` via [maraca.dev](https://maraca.dev) (or `rattle_async_core` for traits and combinators only):

```sh
maraca add rattle_async
```

A basic TCP echo server using the multi-threaded runtime with inline reactor parking:

```rust
use rattle_async::io::{read, write_all};
use rattle_async::net::SocketAddrV4;
use rattle_async::RuntimeBuilder;

#[partial]
#[unconfined]
fn main() -> u8 {
    let Ok(rt) = RuntimeBuilder::new_multi_thread()
        .worker_threads(4)
        .max_blocking_threads(16)
        .build() else { return 1; };

    rt.block_on_with(|h| async move {
        let Ok(listener) = h.tcp_bind(SocketAddrV4::localhost(8080)) else { return 1; };
        while let Ok((mut stream, _peer)) = listener.accept().await {
            let _ = h.spawn_named("echo", async move {
                let mut buf = [0u8; 4096];
                while let Ok(n) = read(&pin mut stream, &mut buf).await {
                    if n == 0 || write_all(&pin mut stream, &buf[..n]).await.is_err() {
                        break;
                    }
                }
            });
        }
        0
    })
}
```

More examples (`tcp_echo`, `http_server`, `sim_deterministic`) live in [`examples/`](examples/).

## Execution modes

All six modes share `RuntimeBuilder`:

| Mode | Builder | Notes |
| :--- | :--- | :--- |
| `CurrentThread` | `RuntimeBuilder::new_current_thread().build_local()` | Single OS thread with inline `kqueue`/`epoll`/`poll` parking |
| `LocalSet` | `LocalSet::new()` / `RuntimeBuilder::new_local()` | `!Send` local task sets standalone or alongside `MultiThread` |
| `MultiThread` | `RuntimeBuilder::new_multi_thread().worker_threads(n).build()` | Lock-free Vyukov worker deques, LIFO slot, atomic `driver_lock` |
| `ThreadPerCore` | `RuntimeBuilder::new_thread_per_core(n).run(\|id, h\| ...)` | Share-nothing per-core runtimes with `SO_REUSEPORT` |
| `IoUring` | `rattle_async_uring::run_thread_per_core_uring(...)` | Lock-free ring-per-thread Linux `io_uring` (`OwnedBuf` DMA safety) |
| `SimCluster` | `RuntimeBuilder::new_sim_cluster(seed).build_sim_cluster()` | Seeded virtual TCP network with latency, drops, partitions, crashes |

## Verification and security

Seven `#![total]` AnTT kernels prove task lifecycle transitions, sync primitives, `io_uring` DMA buffer ownership, slab/wheel scaling, channel wraparound, scheduler fairness/budget laws, and RFC 1035 DNS parsing (`21/21` target verdicts, `0 axioms`, `0 holes`, `22/22` negative invariant mutations rejected).

See [docs/proofs.md](docs/proofs.md) for the theorem list and reproduction commands, [docs/security-audit-deepseek.md](docs/security-audit-deepseek.md) for the AI-assisted red-team audit log, and [SECURITY.md](SECURITY.md) for the explicit verification boundary.

For TLS 1.3 over `rattle-async`, see [rattle-tls](https://github.com/danieljohnmorris/rattle-tls).

## Contributing

Contributions, bug reports, and proof-gap issues are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for workspace checks (`scripts/ci_check.py`, `scripts/prove.py`) and coding conventions.

## License

This project is licensed under the [Apache-2.0 License](LICENSE).
