# Roadmap

This file tracks planned engineering work for `rattle-async` beyond `v0.8.0`. Priorities change as the Rattle compiler and standard library evolve.

## Near term (`v0.9.x`)

- **Upstream compiler merges**: track upstream review on `xymoxy/rattle` PRs `#4` (Darwin `kqueue` + non-blocking sockets), `#5` (Linux `io_uring` syscalls), and `#9` (Darwin `TCP_NODELAY`, `SO_REUSEPORT`, `SO_NOSIGPIPE`, `AF_INET6`). Once `#5` merges into a released Rattle toolchain, publish `rattle_async_uring` to `maraca.dev`.
- **Direct public-API proofs**: expand AnTT `ensures` coverage from pure law modules into more wire and framing helpers across `rattle_async_io` and `rattle_async_net`.
- **Structured cancellation and deadlines**: add per-task deadline propagation and cancellation-safety regression tests across `BufReader`, `LengthDelimitedCodec`, and `mini_redis`.
- **UDP and DNS improvements**: add AAAA (IPv6) record resolution and DNS response caching with TTL enforcement.

## Medium term (`v1.0` readiness)

- **API stabilization**: lock the public traits in `rattle_async_core` (`AsyncRead`, `AsyncWrite`, `Stream`, `OwnedRead`, `OwnedWrite`, `Spawner`, `IoDriver`) so downstream servers and protocol crates can depend on `1.0` without churn.
- **Linux `io_uring` registered buffers and multishot accept**: extend `LocalIoUring` with registered fixed buffers and multishot `IORING_OP_ACCEPT` for lower per-connection syscall overhead.
- **Process and signal integration**: add async child process spawning (`rattle_async::process`) and native `signalfd` / `EVFILT_SIGNAL` wakeup integration once exposed by stock Rattle.
- **Cross-author compatibility CI**: keep verifying downstream Rattle crates (such as `rattle-tls` and community HTTP servers) against `main` on every PR.

## Out of scope

- Replacing Rattle's `std::thread` for CPU-bound batch workloads.
- Adding C or C++ FFI dependencies to any crate in the workspace.
- Weakening AnTT proofs or adding axioms to silence proof obligations.
