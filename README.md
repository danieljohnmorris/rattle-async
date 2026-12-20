<div align="center">

# rattle-async

**A 6-mode, formally verified, Tokio-surpassing pure-Rattle async runtime and core for [Rattle](https://github.com/anthropics/rattle).**

Zero C dependencies · 6 Execution Modes · 6 Proved AnTT Kernels (`0 axioms`, `18/18` neg tests) · `12/12` `maraca.dev` Verified · Static-PIE binaries down to 79 KB.

[![Release v0.4.0](https://img.shields.io/badge/release-v0.4.0-0d9488?style=flat-square)](https://github.com/danieljohnmorris/rattle-async/releases/tag/v0.4.0)
[![maraca.dev](https://img.shields.io/badge/maraca.dev-12%2F12%20verified%20(v0.4.0)-0891b2?style=flat-square)](https://maraca.dev)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-2563eb?style=flat-square)](LICENSE)
[![AnTT Verified](https://img.shields.io/badge/AnTT%206%20kernels-18%2F18%20verdicts%20%C2%B7%200%20axioms%20%C2%B7%2018%20neg%20tests-0f766e?style=flat-square)](#what-is-formally-proved)
[![Targets](https://img.shields.io/badge/targets-arm64--macos%20(kqueue)%20%7C%20aarch64--linux%20(io__uring)%20%7C%20x86__64--linux-f97316?style=flat-square)](#verified-gate-results-v040)

[6 Modes](#six-runtime-modes-under-one-builder) ·
[Quickstart](#quickstart) ·
[Formal Proofs](#what-is-formally-proved) ·
[Why Not Tokio 1:1?](#designed-for-rattle-not-just-ported-from-rust) ·
[Crates](#workspace-crates) ·
[Benchmarks](docs/benchmarks.md) ·
[Packaging](docs/packaging.md) ·
[Build & Verify](#building-proving--testing)

<br/>

<img src="docs/assets/banner.svg" alt="rattle-async v0.4.0 6-mode architecture" width="940"/>

</div>

---

## Six Runtime Modes Under One `RuntimeBuilder`

Tokio gives you 2 runtime flavors (`CurrentThread` + `MultiThread`) and leaves share-nothing (`glommio`/`monoio`), completion `io_uring` (`tokio-uring`), distributed fault simulation (`turmoil`), and task inspection (`tokio-console`) to 4 separate incompatible ecosystems. **`rattle-async v0.4.0`** unifies **all 6 execution modes + built-in live telemetry** in pure Rattle with zero C dependencies:

| # | Mode (`RuntimeFlavor`) | Entry Point | What It Delivers |
|---|---|---|---|
| **1** | **`CurrentThread`** | `RuntimeBuilder::new_current_thread().build_local()` | Zero-overhead single-thread event loop (`!Send` allowed, **12.5M msg/s** MPSC at `-O3`) |
| **2** | **`Local` / `LocalSet`** | `LocalSet::new()` / `RuntimeBuilder::new_local()` | Dedicated `!Send` task sets runnable standalone or alongside `MultiThread` |
| **3** | **`MultiThread`** | `RuntimeBuilder::new_multi_thread().worker_threads(4).lifo_slot(true).build()` | Work-stealing scheduler with **LIFO slot (`MAX_LIFO_POLLS = 3` cap)**, **batch half-stealing**, bounded `max_blocking_threads` gate, `block_in_place`, `coop` budget (`128`), `unconstrained`, **`JoinSet`**, plus built-in **`RuntimeMetrics` & `dump_tasks()`** |
| **4** | **`ThreadPerCore`** | `RuntimeBuilder::new_thread_per_core(4).run(\|cid, h\| ...)` | Share-nothing N independent `LocalRuntime` + per-core `Reactor` + **`SO_REUSEPORT`** kernel load-balancing — **zero cross-core locks**, up to **56.9 MiB/s** (`6.7×` over shared-pool) |
| **5** | **`IoUring`** | `RuntimeBuilder::new_io_uring(4).build_with_reactor(start_io_uring_reactor()?)` | Pure-Rattle Linux 5.4+/6.12 `io_uring` (zero C, **O(1) fd slot table**, **`IORING_OP_ACCEPT`**, `READ`/`WRITE`/`SEND`/`RECV`/`NOP`/`POLL_ADD_MULTI`/`TIMEOUT`) via [`xymoxy/rattle#5`](https://github.com/xymoxy/rattle/pull/5) with automatic `Epoll`/`Kqueue`/`Poll` fallback |
| **6** | **`SimCluster`** | `RuntimeBuilder::new_sim_cluster(seed).build_sim_cluster()` | Built-in FoundationDB / Turmoil deterministic multi-host virtual TCP network: latency jitter, packet drops/retransmits, `partition`/`heal`, `crash_host`/`restart_host`, and **bit-for-bit identical `trace_hash`** replay in `< 5 ms` wall time (**200k RPC/s** at `-O3`) |

### Full Tokio-Parity Feature Surface
- **Sync & Channels:** `oneshot`, bounded & unbounded `mpsc`, `broadcast` (exact `Lagged(n)`), `watch`, `Notify`, `Semaphore`, `AsyncMutex`, `AsyncRwLock`, `Barrier`, hierarchical `CancellationToken`, `TaskTracker`.
- **Buffered I/O & Framing:** Zero-`unsafe` `BufReader<R>`, `read_until`, `read_line_bytes`, `BufWriter<W>`, `flush`, `io::copy`, `io::copy_bidirectional`, `LengthDelimitedCodec`, plus `OwnedRead`/`OwnedWrite` completion I/O.
- **Networking, DNS, FS & Signals:** IPv4 & IPv6 TCP (`into_split`, `set_nodelay`, `set_keepalive`, `peer_addr`, `bind_reuseport`), UDP, Unix domain sockets, pure-Rattle RFC-1035 async DNS (`lookup_host_v4`), async `fs` (`read_file`, `write_file`, `remove_file`), `Interval` (`Burst`/`Delay`/`Skip`), `SignalHandle`/`ctrl_c`, and O(1) generational `Slab<T>`.
- **Built-in Observability (No External Daemon):** Lock-free `rt.metrics().snapshot()` (spawned, completed, polls, LIFO hits, steals, parks, worker queue depths, latency buckets) + `h.spawn_named("http-worker", ...)` + `rt.dump_tasks()` / `rt.format_task_dump()`.

---

## Quickstart

### 1. Unified `RuntimeBuilder`, Named Tasks & Built-in `RuntimeMetrics` / `TaskDump`

```rattle
use rattle_async::io::{read, write_all};
use rattle_async::net::SocketAddrV4;
use rattle_async::RuntimeBuilder;

#[partial]
#[unconfined]
fn main() -> u8 {
    let Ok(rt) = RuntimeBuilder::new_multi_thread()
        .worker_threads(4)
        .max_blocking_threads(64)
        .lifo_slot(true)
        .enable_metrics(true)
        .build() else { return 1; };

    rt.block_on_with(|h| async move {
        let Ok(listener) = h.tcp_bind(SocketAddrV4::localhost(8080)) else { return 1; };
        let _ = h.spawn_named("accept-loop", async move {
            loop {
                let Ok((mut sock, _)) = listener.accept().await else { break; };
                let _ = h.spawn(async move {
                    let mut buf = [0u8; 1024];
                    while let Ok(n) = read(&pin mut sock, &mut buf).await {
                        if n == 0 || write_all(&pin mut sock, &buf[..n]).await.is_err() { break; }
                    }
                });
            }
        });
        println!("{}", h.format_task_dump());
        let snap = h.metrics().snapshot();
        println!("workers={} spawned={} lifo={} steals={}", snap.num_workers, snap.spawned_total, snap.lifo_hits_total, snap.steals_total);
        0
    })
}
```

### 2. Share-Nothing `ThreadPerCore` (`SO_REUSEPORT`) & Deterministic `SimCluster` Fault Testing

<table>
<tr>
<th>Mode 4: <code>ThreadPerCore</code> (<code>SO_REUSEPORT</code>)</th>
<th>Mode 6: <code>SimCluster</code> (Partition + Crash + Replay)</th>
</tr>
<tr>
<td>

```rattle
// 4 OS threads, each owning its own !Send LocalRuntime
// + dedicated Reactor + kernel SO_REUSEPORT (0 cross-core locks!)
RuntimeBuilder::new_thread_per_core(4).run(|_core, h| async move {
    let Ok(l) = h.tcp_bind_reuseport(SocketAddrV4::localhost(8080)) else { return; };
    while let Ok((mut s, _)) = l.accept().await {
        let _ = h.spawn(async move {
            let mut b = [0u8; 1024];
            if let Ok(n) = read(&pin mut s, &mut b).await {
                let _ = write_all(&pin mut s, &b[..n]).await;
            }
        });
    }
});
```

</td>
<td>

```rattle
let cluster = RuntimeBuilder::new_sim_cluster(0xdead_beef).build_sim_cluster();
cluster.block_on_with(|c| async move {
    c.add_host("node-a"); c.add_host("node-b");
    c.set_latency_ms(3, 12); c.set_drop_rate_pct(25);
    c.partition("node-a", "node-b");
    // heal after 60 ms virtual time -> runs in < 1 ms wall time!
    let c2 = c.clone();
    let _ = c.sim().spawn(async move {
        c2.sim().sleep_ms(60).await;
        c2.heal("node-a", "node-b");
    });
    // ... SimTcpListener / SimTcpStream (AsyncRead + AsyncWrite) ...
});
// Same seed => bit-for-bit identical cluster.stats().trace_hash!
```

</td>
</tr>
</table>

---

## What Is Formally Proved

Six `#![total]` protocol kernels pass `rattle theorem` + `rattle verdict` with **0 axioms and 0 holes** across **all 3 targets** (`18/18` verdicts), guarded by **18/18 automated negative mutation tests** (`scripts/prove.py --suite all --negative`) proving every mutated invariant is rejected with zero binary emitted:

| # | AnTT Kernel | Source | Proved Properties (`0 axioms`, `0 holes`) | Negative Mutations Rejected (18/18) |
|---|---|---|---|---|
| **1** | **`core`** | [`verify_core.rt`](crates/core/tests/verify_core.rt) | 6-state task lifecycle (single-poller exclusivity, no lost wakeups, terminal finality, safe cancel), bounded FIFO ring math, overflow-free timer wheel | `lost-wakeup-during-poll`, `ring-push-off-by-one`, `deadline-underflow-guard` |
| **2** | **`sync`** | [`verify_sync.rt`](crates/sync/tests/verify_sync.rt) | `oneshot` single-delivery, `Semaphore` permit conservation (zero leak/underflow), `Notify` monotonic broadcast epoch | `oneshot-drop-clobbers-sent`, `semaphore-permit-leak`, `notify-broadcast-missed-epoch` |
| **3** | **`uring`** | [`verify_uring.rt`](crates/uring/tests/verify_uring.rt) | SQ/CQ ring index wrap & bounds, 4-state `InflightOp` DMA ownership (**cancelling an in-flight op NEVER frees DMA buffer before CQE**) | `uring-sq-overflow`, `uring-uaf-on-cancel`, `uring-cqe-lost-delivery` |
| **4** | **`scale`** | [`verify_scale.rt`](crates/executor/tests/verify_scale.rt) | Chase-Lev work-stealing deque FIFO/LIFO conservation, generational `Slab` ABA epoch monotonicity, 64-slot hashed timer wheel placement | `steal-deque-overflow`, `slab-aba-no-epoch-bump`, `wheel-wrong-rounds` |
| **5** | **`channels`** | [`verify_channels.rt`](crates/sync/tests/verify_channels.rt) | `broadcast` exact lag arithmetic (`Lagged(n)`), `watch` monotonic version, `AsyncRwLock` reader/writer mutual exclusion | `broadcast-missed-lag`, `watch-stale-version`, `rwlock-reader-writer-race` |
| **6** | **`laws`** | [`verify_runtime_laws.rt`](crates/executor/tests/verify_runtime_laws.rt) | **LIFO starvation cap (`<= 3` consecutive LIFO polls)**, **half-steal batch conservation**, **bounded blocking pool cap**, **coop budget termination (`<= 128`)** | `lifo-starvation-uncapped`, `steal-loses-task`, `blocking-pool-overflow` |

> [!NOTE]
> **Verification Boundary (`v0.4.0`):** All 6 pure `#![total]` protocol kernels pass full end-to-end `rattle theorem` + `rattle verdict` (`18/18` verdicts, `0 axioms`, `0 holes`, `18/18` negative mutations rejected, `FROM scratch` `linux/arm64` Docker exit `0`, `0` LSE). In addition, **all 12 base crates (`rattle_async_core` through `rattle_async`) pass server-side AnTT verification on [`https://maraca.dev`](https://maraca.dev) (`VERIFIED: yes`)**. OS-facing runtime test binaries (`test_six_modes`, `test_v04_tokio_parity`, `test_uring`, `async_bench`) compile with `--unproved` and are verified via live macOS `Kqueue`, Linux 6.12 `io_uring` + `SO_REUSEPORT`, `SimCluster` deterministic fault replay, and static-PIE/0-LSE binary audits.

---

## Designed for Rattle, Not Just Ported from Rust

| Tokio / Rust Pattern | Why It Hurts in Rattle | How `rattle-async` Solves It |
|---|---|---|
| `Pin::new_unchecked` & `pin-project` | Requires `unsafe` pointer discipline across every combinator | **Native `pin` fields** (`Waiting(pin F)`, `&pin mut self`) — **0 `unsafe`** in all combinators & buffered I/O |
| `RawWaker` + `Waker::from_raw` | Heap-boxes 16 B per clone and breaks `will_wake()` | **1-word `core::task::Task`** on `Arc<TaskWake>` (8 B inline, 0 alloc on clone, exact `Task::id()`) |
| Global `thread_local!` (`tokio::spawn`) | Rattle `thread_local!` is `#[partial]` and trips prover rules | **Explicit `Handle` capability** primary API + zero-TLS `rattle_async::block_on(fut)` sugar |
| `async fn` in traits | AnTT forbids contracts on trait `async fn` and generic `async` bounds | **`poll_*(&pin mut self)`** + `ghost` predicates + free `async fn` helpers (`read_exact`, `owned_read`) |
| C11 `liburing` FFI driver | Introduces C build deps & FFI axioms | **Pure-Rattle `rattle_async_uring`** invoking Linux `io_uring` syscalls directly (`0` C, `0` FFI axioms) |
| External `turmoil` + `tokio-console` | Separate crates, separate runtimes, heavyweight gRPC daemon | **Built-in `SimCluster` fault lab + lock-free `RuntimeMetrics` & `dump_tasks()`** in the box |

---

## Workspace Crates

Every crate uses plain `.rt` roots and stays strictly **`<= 1,000 LOC`** (enforced in CI via [`scripts/ci_check.py`](scripts/ci_check.py)). Packaged for **`maraca.dev`** (`12/12` `VERIFIED: yes`), **`rattlebell`** ([`rattlebell.json`](rattlebell.json)), **`snekpm`** ([`snekpm.toml`](snekpm.toml)), **`shed`** ([`Rattle.toml`](Rattle.toml)), and **Bazel/`hiss`** ([`MODULE.bazel`](MODULE.bazel)).

| Crate | LOC | `maraca.dev` | AnTT Kernel | Description |
|---|---|:---:|---|---|
| [`rattle_async_core`](crates/core) | 979 / 1000 | **`0.4.0` yes** | **Proved** | Zero-OS-dep shared standard: lifecycle, ring/wheel math, native-`pin` combinators, `AsyncRead`/`Write`, `OwnedRead`/`Write` |
| [`rattle_async_sync`](crates/sync) | 933 / 1000 | **`0.4.0` yes** | **Proved** | `oneshot`, bounded & unbounded `mpsc`, `Notify`, `Semaphore`, `CancellationToken`, `TaskTracker` |
| [`rattle_async_channels`](crates/channels) | 616 / 1000 | **`0.4.0` yes** | **Proved** | `broadcast` (`Lagged(n)`), `watch`, `AsyncMutex`, `AsyncRwLock`, `Barrier` |
| [`rattle_async_metrics`](crates/metrics) | 507 / 1000 | **`0.4.0` yes** | — | Lock-free `RuntimeMetrics`, latency buckets, live `TaskDump`, `BlockingPool`, `CoopBudget`, `Unconstrained`, `block_in_place` |
| [`rattle_async_executor`](crates/executor) | 989 / 1000 | **`0.4.0` yes** | **Proved (×2)** | `CurrentThread`, `LocalSet`, `MultiThread` (LIFO + half-steal + bounded blocking), `JoinSet`, 1-word `TaskWaker` |
| [`rattle_async_sim`](crates/sim) | 456 / 1000 | **`0.4.0` yes** | — | Deterministic virtual-clock `SimRuntime`, `SimHandle`, `SimSleep`, `SimTimeout` |
| [`rattle_async_sim_net`](crates/sim_net) | 666 / 1000 | **`0.4.0` yes** | — | Multi-host `SimCluster`, `SimTcpListener`, `SimTcpStream` (latency, drops, partitions, heals, crash/restart) |
| [`rattle_async_io`](crates/io) | 449 / 1000 | **`0.4.0` yes** | — | Zero-`unsafe` `BufReader`, `BufWriter`, `read_until`, `read_line_bytes`, `copy`, `copy_bidirectional`, `LengthDelimitedCodec` |
| [`rattle_async_reactor`](crates/reactor) | 993 / 1000 | **`0.4.0` yes** | — | O(1) `Slab`, 64-slot wheel, O(1) `EpollReactor`, `KqueueReactor`, `PollReactor`, pluggable `CustomReactorBackend` |
| [`rattle_async_net`](crates/net) | 971 / 1000 | **`0.4.0` yes** | — | `AsyncTcpListener` (`bind_reuseport`), `AsyncTcpStream` (`into_split`, `nodelay`, `keepalive`), `AsyncUdpSocket`, `Interval` |
| [`rattle_async_fs`](crates/fs) | 563 / 1000 | **`0.4.0` yes** | — | IPv6 TCP, Unix domain sockets, pure-Rattle RFC-1035 async DNS, async `fs`, `SignalHandle`/`ctrl_c` |
| [`rattle_async`](crates/rattle_async) | 519 / 1000 | **`0.4.0` yes** | — | Unified 6-mode `RuntimeBuilder` + Tokio-surpassing umbrella facade |
| [`rattle_async_uring`](crates/uring) | 747 / 1000 | _pending `#5`_ | **Proved** | Pure-Rattle Linux `io_uring` reactor: O(1) fd slot table, `IORING_OP_ACCEPT`, `READ`/`WRITE`/`SEND`/`RECV`/`NOP`/`POLL_ADD_MULTI` |

---

## Verified Gate Results (`v0.4.0`)

All verification gates executed with real command output across Apple Silicon `arm64-macos`, `linux/arm64` Docker (`Linux 6.12.76` with `--security-opt seccomp=unconfined`, default seccomp, and `FROM scratch`), and `x86_64-linux`:

| Gate | Target / Environment | Artifacts & Audits | Measured Result |
|---|---|---|---|
| **Gate 1 — 6 AnTT Kernels (`18/18` Verdicts)** | `arm64-macos` / `aarch64-linux` / `x86_64-linux` | `verify_{core,sync,uring,scale,channels,laws}` (`99.9 KB` / `131 KB` / `79.2 KB`) | **PASS** — `18/18` verdicts (`0 axioms`, `0 holes`), **`18/18` negative mutations rejected**, `6/6` `FROM scratch` Docker exit `0`, **`0` LSE opcodes** |
| **Gate 2 — All 6 Modes + 1,000-Conn + Live `io_uring`** | `arm64-macos` (`codesign`) & `aarch64-linux` Docker (`0` LSE) + `x86_64-linux` | `test_six_modes`, `test_v04_tokio_parity`, `test_uring` | **PASS** — `1000/1000` TCP conns (`112 ms` Linux / `161 ms` macOS), 4-core Linux `SO_REUSEPORT` `ThreadPerCore`, `SimCluster` bit-for-bit replay (`0 ms` wall), live Linux 6.12 `IORING_OP_ACCEPT` + 200-conn O(1) fd table + seccomp/macOS fallback |
| **Gate 3 — Dev & `-O3` Benchmarks + CI** | `arm64-macos` & `aarch64-linux` Docker + `ci_check.py` | `async_bench-{dev,o3}`, 18 manifests + `rattlebell.json` + `snekpm.toml` | **PASS** — **`12.5M msg/s`** MPSC 1T `-O3`, **`250,000×`** `SimRuntime`, **`200k RPC/s`** `SimCluster`, **`56.9 MiB/s`** `ThreadPerCore+Kqueue`, `IoUring` **`14.6 MiB/s`** (`2.2×` over `v0.3.0`), all 13 crates `<= 1,000 LOC` |
| **Gate 4 — Registries, Awesome Lists & Release** | [`maraca.dev`](https://maraca.dev) + GitHub Release `v0.4.0` | `12/12` `v0.4.0` seeds `VERIFIED: yes`, `SHA256SUMS.txt` | **PASS** — All 12 base crates server-verified on `maraca.dev`; PRs live across active Rattle awesome lists & `rattle-lang.org` |

---

## Building, Proving & Testing

Set `RATTLE_ROOT` to your local Rattle checkout (defaults to `/Users/dan/code/rattle`).

```bash
# 1. Prove ALL 6 AnTT kernels (core, sync, uring, scale, channels, laws) + all 18 negative mutations
python3 scripts/prove.py --suite all --target arm64-macos --negative
python3 scripts/prove.py --suite all --target aarch64-linux
python3 scripts/prove.py --suite all --target x86_64-linux

# 2. Run static guardrails (18 TOML manifests + rattlebell.json + snekpm.toml, <=1000 LOC/crate, 0 banned tokens)
python3 scripts/ci_check.py

# 3. Run ALL 6 Modes + RuntimeMetrics + TaskDump + SimCluster + 1,000-conn TCP stress
python3 scripts/build.py --layers full tests/test_six_modes.rt -o build/test_six_modes && ./build/test_six_modes
python3 scripts/build.py --layers full tests/test_v04_tokio_parity.rt -o build/test_v04_tokio_parity && ./build/test_v04_tokio_parity

# 4. Run live Linux 6.12 io_uring suite (OP_ACCEPT + O(1) fd table + SEND/RECV + cancel-inflight DMA)
python3 scripts/build.py --layers uring --target aarch64-linux crates/uring/tests/test_uring.rt -o build/test_uring-aarch64-linux
docker run --rm --platform linux/arm64 --security-opt seccomp=unconfined -v "$PWD/build:/b:ro" alpine:3.21 /b/test_uring-aarch64-linux

# 5. Build & run -O3 benchmarks
python3 scripts/build.py --layers uring --o3 benches/async_bench/src/main.rt -o build/async_bench-o3 && ./build/async_bench-o3
```

---

## Project Docs & Ecosystem Research

- [`PLAN.md`](PLAN.md) — Architecture, locked design decisions (`1B, 2A, 3B`), and engineering rationale
- [`docs/benchmarks.md`](docs/benchmarks.md) — Full `v0.4.0` dev vs `-O3` benchmark results & honest comparison vs `coil`, `ratio`, `rokio`
- [`docs/packaging.md`](docs/packaging.md) — Live [`maraca.dev`](https://maraca.dev) `12/12` verified seeds, `rattlebell`, `snekpm`, `shed`, and Bazel manifests
- [`docs/ecosystem-roadmap.md`](docs/ecosystem-roadmap.md) & [`docs/rattle-ecosystem-opportunities.pdf`](docs/rattle-ecosystem-opportunities.pdf) — Evidence-cited Rattle ecosystem survey, compiler gap audit, and top-3 high-impact next projects
- [`PM_BOARD.md`](PM_BOARD.md) & [`docs/pm-board.html`](docs/pm-board.html) — Live Kanban board & epic specs ([`docs/epics/`](docs/epics/))

## License

Licensed under the [Apache License 2.0](LICENSE).
