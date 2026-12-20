<div align="center">

# rattle-async

**A 6-mode, inline-reactor, lock-free, formally verified pure-Rattle async runtime for [Rattle](https://github.com/anthropics/rattle).**

Zero C · Zero Background Reactor Threads · Lock-Free Vyukov Deque · Ring-per-Thread `LocalIoUring` (`13.1M ops/s`) · Pure-Rattle Async DNS · 7 Proved AnTT Kernels (`0 axioms`, `21/21` verdicts, `21` neg tests) · `13/13` `maraca.dev` Verified.

[![Docs Site](https://img.shields.io/badge/docs-rattle--async-C25120?style=flat-square)](https://danieljohnmorris.github.io/rattle-async/)
[![Release v0.6.0](https://img.shields.io/badge/release-v0.6.0-1B6B4A?style=flat-square)](https://github.com/danieljohnmorris/rattle-async/releases/tag/v0.6.0)
[![maraca.dev](https://img.shields.io/badge/maraca.dev-13%2F13%20verified%20(v0.6.0)-1B6B4A?style=flat-square)](https://maraca.dev)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-2563eb?style=flat-square)](LICENSE)
[![AnTT Verified](https://img.shields.io/badge/AnTT%207%20kernels-21%2F21%20verdicts%20%C2%B7%200%20axioms%20%C2%B7%2021%20neg%20tests-0f766e?style=flat-square)](#what-is-formally-proved)

[Documentation Site](https://danieljohnmorris.github.io/rattle-async/) ·
[6 Modes](#six-runtime-modes-under-one-runtimebuilder) ·
[Quickstart](#quickstart) ·
[Benchmarks](docs/benchmarks.md) ·
[Formal Proofs](#what-is-formally-proved) ·
[Migration Guide](https://danieljohnmorris.github.io/rattle-async/from-tokio.html) ·
[Security & TCB](SECURITY.md)

<br/>

<img src="docs/assets/banner.svg" alt="rattle-async v0.6.0 architecture" width="960"/>

</div>

---

## What's New in `v0.6.0`

- **Pure-Rattle, AnTT-Verified Async RFC 1035 DNS (`crates/dns` / `rattle_async_dns`):** Zero-C async UDP DNS resolver supporting `/etc/hosts`, `/etc/resolv.conf` (with automatic `1.1.1.1`/`8.8.8.8` fallback), `Handle::lookup_ipv4`, `Handle::lookup_host`, and `Handle::tcp_connect_host` — verified live on both `arm64-macos` and `aarch64-linux` Docker resolving `example.com`, `api.github.com`, and `maraca.dev`.
- **7th Proved AnTT Kernel (`verify_dns.rt`, `0 axioms`, `0 holes`):** Mathematically proves DNS compression-pointer cycle impossibility (`target_off < cur_off && hops < 16`), RFC 1035 label (`1..=63`) & QNAME (`1..=255`) bounds, RR `RDLENGTH` bounds, and response transaction-ID / `QR=1` authenticity — guarded by 3 automated negative mutations (`21/21` verdicts, `21` unique negative mutations across 7 kernels!).
- **Strict TCP FIFO Burst Ordering in `SimCluster`:** Sequence-numbered chunk delivery inside `rattle_async_sim_net` guarantees exact byte-stream FIFO ordering even under 0ms virtual-latency bursts and partition/retransmit cycles.

### Core Engine Highlights (`v0.5.0`+)

- **Zero Background Reactor Threads:** `Reactor::new_inline()` drives `Kqueue`, `Epoll`, `Poll`, and `IoUring` directly on executor threads (`LocalRuntime` & `ThreadPerCore` run on **1 OS thread per core total**; `MultiThreadRuntime` uses an atomic `driver_lock` + `event_interval = 61`).
- **Lock-Free Ring-per-Thread `LocalIoUring`:** `!Send` Linux `io_uring` engine in `rattle_async_uring` with **zero `Mutex` and zero `eventfd`** (`run_thread_per_core_uring` hits **`13.11M ops/s`** at `-O3` on Linux 6.12).
- **Lock-Free Bounded Vyukov Worker Deque + `num_searching`:** Eliminates cross-worker contention (**`13.5×` speedup** on 4T MPSC: `114k -> 1.54M msg/s` on `arm64-macos -O3`).
- **Cooperative Budgets, Bounded Blocking Pool & Live Telemetry:** Automatic `COOP_BUDGET_LIMIT = 128` wired into `MpscReceiver`, `UnboundedReceiver`, `BroadcastReceiver`, and `AsyncTcpStream`; reusable bounded `BlockingPool` (verified via AnTT `ghost pre_ok` witness); `Handle::block_in_place`, `Runtime::shutdown_timeout(ms)`, microsecond poll-latency histograms (`record_poll_us`), `LocalRuntime::metrics()`, and lock-free all-task `TaskDump`.
- **Direct Proof-to-Code Wiring:** Live runtime code invokes `#![total]` AnTT-proved functions from `rattle_async_core::laws` and `rattle_async_dns::laws`.

---

## Six Runtime Modes Under One `RuntimeBuilder`

| # | Mode (`RuntimeFlavor`) | Entry Point | Measured `-O3` Performance |
| :--- | :--- | :--- | :--- |
| **1** | **`CurrentThread`** | `RuntimeBuilder::new_current_thread().build_local()` | **16.67M msg/s** MPSC (macOS), inline reactor (1 OS thread) |
| **2** | **`Local` / `LocalSet`** | `LocalSet::new()` / `RuntimeBuilder::new_local()` | `!Send` local task sets standalone or alongside `MultiThread` |
| **3** | **`MultiThread`** | `RuntimeBuilder::new_multi_thread().worker_threads(4).build()` | **1.54M msg/s** 4T MPSC (**13.5×** vs v0.4), **55.6 MiB/s** inline Kqueue TCP, **1,000 conns in 51 ms** (Linux) |
| **4** | **`ThreadPerCore`** | `RuntimeBuilder::new_thread_per_core(4).run(\|cid, h\| ...)` | **55.6 MiB/s** (macOS) · **41.7 MiB/s** Linux `SO_REUSEPORT` (**4.8×** vs v0.4), 0 cross-core locks |
| **5** | **`IoUring` / `LocalIoUring`** | `start_io_uring_reactor_inline()` / `run_thread_per_core_uring` | **13.11M ops/s** 4-core `LocalIoUring` (0 Mutex, 0 eventfd), **35.7 MiB/s** inline `IoUring` TCP |
| **6** | **`SimCluster`** | `RuntimeBuilder::new_sim_cluster(seed).build_sim_cluster()` | **200k RPC/s** (`<1 ms` wall time), **333,333×** `SimRuntime` speedup, bit-for-bit `trace_hash` replay |

---

## Quickstart

```bash
maraca add rattle_async       # Batteries-included 6-mode runtime (VERIFIED: yes)
maraca add rattle_async_core  # Zero-OS-dep shared async traits, combinators & proved laws
```

```rattle
use rattle_async::io::{read, write_all};
use rattle_async::net::SocketAddrV4;
use rattle_async::RuntimeBuilder;

#[partial] #[unconfined]
fn main() -> u8 {
    let Ok(rt) = RuntimeBuilder::new_multi_thread()
        .worker_threads(4)
        .max_blocking_threads(16)
        .event_interval(61)
        .lifo_slot(true)
        .build() else { return 1; };

    rt.block_on_with(|h| async move {
        let Ok(listener) = h.tcp_bind(SocketAddrV4::localhost(8080)) else { return 1; };
        while let Ok((mut sock, _)) = listener.accept().await {
            let _ = h.spawn_named("echo-conn", async move {
                let mut buf = [0u8; 4096];
                while let Ok(n) = read(&pin mut sock, &mut buf).await {
                    if n == 0 || write_all(&pin mut sock, &buf[..n]).await.is_err() { break; }
                }
            });
        }
        0
    })
}
```

---

## What Is Formally Proved (`0 axioms`, `0 holes`)

All 7 `#![total]` AnTT kernels pass `rattle theorem` + `rattle verdict` across **`arm64-macos`**, **`aarch64-linux`** (`0` LSE, `FROM scratch`), and **`x86_64-linux`** (`21/21` verdicts), and **21/21 unique negative invariant mutations** are automatically rejected by AnTT with zero binary emitted:

| Kernel | Proved Properties | Live Wiring | Verdicts | Neg Tests |
| :--- | :--- | :--- | :---: | :---: |
| `verify_core.rt` | 6-state task lifecycle (single-poller exclusivity, no lost wakeups, terminal finality), ring & wheel math | `waker.rt`, `sync/lib.rt`, `timers.rt` | `3/3 PASS` | `3/3 rejected` |
| `verify_sync.rt` | `oneshot` single delivery, `mpsc` FIFO/close, `Semaphore` permit conservation, `Notify` broadcast epoch | `crates/sync` | `3/3 PASS` | `3/3 rejected` |
| `verify_uring.rt` | 4-state `io_uring` DMA ownership (cancelling in-flight op never frees buffer before kernel CQE) | `crates/uring/src/lib.rt` | `3/3 PASS` | `3/3 rejected` |
| `verify_scale.rt` | Generational `Slab` ABA epoch safety, 64-slot hashed wheel placement, deque bounds | `crates/reactor/src/slab.rt` | `3/3 PASS` | `3/3 rejected` |
| `verify_channels.rt` | `broadcast` lag/cursor wraparound, `watch` monotonicity, `AsyncRwLock` exclusivity | `crates/channels/src/lib.rt` | `3/3 PASS` | `3/3 rejected` |
| `verify_runtime_laws.rt` | LIFO cap (`<= 3`), half-steal conservation, blocking pool permit cap, `CoopBudget=128` yield | `pool.rt`, `blocking.rt`, `tcp.rt` | `3/3 PASS` | `3/3 rejected` |
| `verify_dns.rt` | RFC 1035 compression-pointer loop impossibility, label/QNAME bounds, RR `RDLENGTH`, TXID authenticity | `crates/dns/src/wire.rt` | `3/3 PASS` | `3/3 rejected` |

See [`SECURITY.md`](SECURITY.md) for the full explicit AnTT verification boundary and TCB.

---

## Verified Gate Results (`v0.6.0`)

- **Guardrails (`scripts/ci_check.py`):** 19 TOML/JSON manifests at `0.6.0`, all 14 crates `<= 991 LOC` (`10,270` total), 0 `.rs` roots, 0 `unsafe` pinning, 0 `Waker::from_raw`, 0 `sorry`/`admit`.
- **AnTT Proofs (`scripts/prove.py --suite all --negative`):** `21/21` verdicts (`0 axioms`, `0 holes`), `21/21` negative mutations rejected, `7/7` `FROM scratch` `linux/arm64` Docker runs exit `0`.
- **Native `arm64-macos`:** `codesign -v -v` valid, `test_dns --live` (live UDP DNS for `example.com`, `api.github.com`, `maraca.dev`), `test_six_modes` (`1,000/1,000` TCP), `examples/{tcp_echo,http_server,sim_deterministic}` all PASS.
- **Linux 6.12 `aarch64-linux` Docker:** `0` ARMv8.1 LSE opcodes on all binaries (Pi Zero 2 W safe), `test_dns --live` PASS, `test_six_modes` (`1,000/1,000` TCP in `51 ms`, live 4-core `SO_REUSEPORT`), `test_uring` (live inline `IoUringReactor`, `IORING_OP_ACCEPT`, 4-core lock-free `LocalIoUring`, plus seccomp fallback to inline `EpollReactor`).
- **Registry (`maraca.dev`):** `13/13` base crates live at `0.6.0` with `VERIFIED: yes`.

---

## Companion Flagship Library

| Project | Role | Docs |
| :--- | :--- | :--- |
| **[`rattle-async`](https://github.com/danieljohnmorris/rattle-async)** | 6-mode, inline-reactor, lock-free AnTT-verified async runtime + async DNS | [danieljohnmorris.github.io/rattle-async](https://danieljohnmorris.github.io/rattle-async/) |
| **[`rattle-tls`](https://github.com/danieljohnmorris/rattle-tls)** | Pure-Rattle, zero-C, AnTT-verified TLS 1.3 (RFC 8446) with real-internet X.509 & OpenSSL interop | [danieljohnmorris.github.io/rattle-tls](https://danieljohnmorris.github.io/rattle-tls/) |
