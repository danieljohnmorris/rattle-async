# Claims Table

This document separates claims verified by the AnTT proof assistant from claims checked by compiler rules, automated runtime tests, or trusted operating-system components.

## Summary by layer

| Component | Claim | Status | Evidence |
| :--- | :--- | :--- | :--- |
| `crates/core/src/lifecycle.rt` | Single-poller exclusivity, no lost wakeups during poll, terminal finality, safe cancellation across 6 task states | **Proved in AnTT** | `crates/core/tests/verify_core.rt` + `proofs.antt` (`0 axioms`, `0 holes`, 3 targets, 3 negative mutations) |
| `crates/core/src/ring.rt`, `wheel.rt` | Bounded FIFO ring index safety without overflow; monotonic timer deadline saturation and POSIX timeout clamping | **Proved in AnTT** | Direct public `requires`/`ensures` + `verify_core.rt` (`0 axioms`, `0 holes`) |
| `crates/core/src/laws.rt` | LIFO starvation cap (`<= 3`), half-steal task conservation, cooperative poll budget termination (`<= 128`), `io_uring` cancel-before-CQE buffer safety, broadcast lag and slab epoch checks | **Proved in AnTT** | Direct public `requires`/`ensures` + `verify_runtime_laws.rt`, `verify_uring.rt`, `verify_scale.rt`, `verify_channels.rt` (`0 axioms`, `0 holes`) |
| `crates/sync` protocol kernels | Oneshot single delivery, bounded MPSC capacity/drain invariants, semaphore permit conservation, notify epoch monotonicity, broadcast lag, watch version monotonicity, RwLock reader/writer exclusion | **Proved in AnTT** | `crates/sync/tests/verify_sync.rt` + `verify_channels.rt` (`0 axioms`, `0 holes`, 6 negative mutations) |
| `crates/dns/src/laws.rt`, `wire.rt` | Compression-pointer cycle impossibility (strictly decreasing offset, `<= 16` hops), label (`1..=63`) and QNAME (`1..=255`) bounds, RR length bounds, transaction-ID matching, panic-free wire parsers | **Proved in AnTT + `#[never_panics]`** | Direct `requires`/`ensures` + `#[never_panics]` on wire parsers + `verify_dns.rt` (`0 axioms`, `0 holes`, 4 negative mutations) |
| `crates/net/src/sys.rt` (`SocketAddrV4::parse`) | Panic-free IPv4 `"a.b.c.d:port"` and `":port"` parsing | **Checked by compiler (`#[never_panics]`) + Tested** | Compiled with `#[never_panics]` + `tests/test_mini_redis.rt` |
| `crates/executor`, `sync`, `channels`, `io`, `reactor`, `net`, `fs`, `rattle_async` | Zero `unsafe` pinning (`Pin::new_unchecked` / `get_unchecked_mut`), zero `Waker::from_raw`, zero C code, zero FFI axioms | **Checked by CI + Compiler** | `scripts/ci_check.py` + stock Rattle `0.1.0` compilation on `maraca.dev` |
| `aarch64-linux` static-PIE output | Zero `PT_INTERP` dynamic linker dependency; zero ARMv8.1 LSE instructions (runs on Cortex-A53 / Pi Zero 2 W) | **Checked by ELF disassembly + Docker** | `scripts/check_aarch64_elf.py` + `FROM scratch` `linux/arm64` Docker execution |
| `examples/mini_redis`, `tcp_echo`, `http_server`, `tests/test_*` | Multi-client TCP concurrency (up to 1,000 connections), RESP2 KV and pub/sub, graceful shutdown draining, `SyncBridge`, live DNS, deterministic `SimCluster` bit-for-bit trace replay, Linux 6.12 `LocalIoUring` | **Tested** | Live native `arm64-macos` and `aarch64-linux` Docker runs |
| Security review | Multi-round adversarial review (`DeepSeek-V4.1-Flash-1214-Uncensored`), all confirmed issues fixed and regression-tested | **AI-assisted review (not human-audited)** | [docs/security-audit-deepseek.md](docs/security-audit-deepseek.md) |
| OS kernels, thread schedulers, Rattle compiler backend, hardware memory models | Kernel syscall semantics (`kqueue`, `epoll`, `io_uring`, `poll`, sockets), OS thread preemption, Rattle codegen soundness | **Assumed (TCB)** | Outside AnTT proof scope |

## Reproducing the proof gates

```sh
python3 scripts/ci_check.py
python3 scripts/prove.py --suite all --target arm64-macos --negative
python3 scripts/prove.py --suite all --target aarch64-linux
python3 scripts/prove.py --suite all --target x86_64-linux
```
