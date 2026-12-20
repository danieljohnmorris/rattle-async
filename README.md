<div align="center">

# rattle-async

**A formally verified, Tokio-familiar, cross-platform async runtime and core for [Rattle](https://github.com/anthropics/rattle).**

Zero C dependencies · Zero `unsafe` pinning · Zero `thread_local!` prover walls · Static-PIE binaries down to 79 KB.

[![Release v0.2.0](https://img.shields.io/badge/release-v0.2.0-0d9488?style=flat-square)](https://github.com/danieljohnmorris/rattle-async/releases/tag/v0.2.0)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-2563eb?style=flat-square)](LICENSE)
[![AnTT Verified](https://img.shields.io/badge/AnTT%20core%20%2B%20sync-0%20axioms%20%C2%B7%200%20holes%20%C2%B7%206%20neg%20tests-0f766e?style=flat-square)](#what-is-formally-proved)
[![Targets](https://img.shields.io/badge/targets-arm64--macos%20(kqueue)%20%7C%20aarch64--linux%20%7C%20x86__64--linux-f97316?style=flat-square)](#verified-gate-results)

[Overview](#overview) ·
[Quickstart](#quickstart) ·
[Formal Proofs](#what-is-formally-proved) ·
[Why Not Tokio 1:1?](#designed-for-rattle-not-just-ported-from-rust) ·
[Crates](#workspace-crates) ·
[Benchmarks](docs/benchmarks.md) ·
[Packaging](docs/packaging.md) ·
[Build & Verify](#building-proving--testing)

<br/>

<img src="docs/assets/banner.svg" alt="rattle-async v0.2.0 layered architecture" width="920"/>

</div>

---

## Overview

`rattle-async` is a pure-Rattle async runtime and shared ecosystem core built around Rattle's unique strengths: native `pin` fields, linear types, 1-word `core::task::Task` wakers, leveled mutexes, and machine-checked AnTT proofs.

* **Formally Verified Core & Sync Kernels (`v0.2.0`):** Both `rattle_async_core` (6-state task lifecycle, FIFO ring buffer, timer wheel arithmetic) and `rattle_async_sync` (`oneshot`, bounded `mpsc` refcount/close/drain, `Semaphore` permit conservation, `Notify` broadcast epoch monotonicity) are proved in AnTT with **0 axioms and 0 holes** across all 3 targets — guarded by **6/6 automated negative mutation tests**.
* **Native O(1) `KqueueReactor` on Apple Silicon (`v0.2.0`):** Paired with upstream compiler PR [`xymoxy/rattle#4`](https://github.com/xymoxy/rattle/pull/4) (`_kqueue`/`_kevent`, `FIONBIO`, `SO_REUSEADDR`, `fcntl_getfl`), `Reactor::new()` automatically selects `KqueueReactor` on upgraded `arm64-macos` (**4.4× faster median HTTP/1.1 throughput** vs `PollReactor`: `7,111 req/s` vs `1,600 req/s`), seamlessly falls back to `PollReactor` on older Darwin compilers, and selects edge-triggered `EpollReactor` on Linux.
* **Borrowed & Completion-Oriented I/O Traits (`v0.2.0`):** Provides both v0.1 borrowed readiness (`AsyncRead`, `AsyncWrite`, `Stream`) and v0.2 owned-buffer completion traits (`OwnedBuf`, `BufResult<T, B>`, `OwnedRead`, `OwnedWrite`, zero `async fn` in traits, zero `unsafe`) with in-memory and `AsyncTcpStream` adapters ready for `io_uring`.
* **Tokio-Familiar Ergonomics + `SimRuntime`:** Write idiomatic async servers with `Runtime`, `Handle`, `block_on`, `spawn`, `spawn_blocking`, `join!`, `select!`, `oneshot`, bounded `mpsc`, `Notify`, `Semaphore`, `AsyncTcp*`, `AsyncUdp*`, `sleep_ms`, `timeout_ms`, and deterministic virtual-clock **`SimRuntime`** (**20,408×** virtual-time speedup, bit-for-bit seed replay).
* **True 3-Target Native & Static-PIE Binaries:** Runs natively on Apple Silicon **`arm64-macos`** (ad-hoc `codesign`-verified), inside zero-libc `FROM scratch` **`aarch64-linux`** containers and Raspberry Pi Zero 2 W / Cortex-A53 (**0 ARMv8.1 LSE opcodes**), and emits static-PIE **`x86_64-linux`** ELF64 binaries — with zero C code and zero external linkers.

---

## Quickstart

### 1. Async TCP Echo Server (`Runtime::new_multi_thread`)

```rattle
use rattle_async::io::{read, write_all};
use rattle_async::net::SocketAddrV4;
use rattle_async::Runtime;

#[partial]
#[unconfined]
fn main() -> u8 {
    let Ok(rt) = Runtime::new_multi_thread(4) else { return 1; };

    rt.block_on_with(|h| async move {
        let Ok(listener) = h.tcp_bind(SocketAddrV4::localhost(8080)) else { return 1; };

        loop {
            let Ok((mut socket, _peer)) = listener.accept().await else { break; };

            let _ = h.spawn(async move {
                let mut buf = [0u8; 1024];
                loop {
                    match read(&pin mut socket, &mut buf).await {
                        Ok(0) | Err(_) => break,
                        Ok(n) => {
                            if write_all(&pin mut socket, &buf[..n]).await.is_err() {
                                break;
                            }
                        }
                    }
                }
            });
        }
        0
    })
}
```

### 2. Three Execution Modes & Completion I/O

<table>
<tr>
<th>Zero-TLS One-Liner (<code>block_on</code>)</th>
<th>Completion I/O (<code>OwnedRead</code> / <code>OwnedWrite</code>)</th>
<th>Deterministic Simulation (<code>SimRuntime</code>)</th>
</tr>
<tr>
<td>

```rattle
let sum = rattle_async::block_on(async {
    let (a, b) = rattle_async::join!(
        async { 20u32 },
        async { 22u32 },
    );
    a + b
});
assert!(sum == 42);
```

</td>
<td>

```rattle
use rattle_async::io::{owned_read, owned_write};

let buf = vec![b'o', b'k'];
let (wres, buf) = owned_write(&pin mut sock, buf).await;
assert!(wres.is_ok());
let (rres, reply) = owned_read(&pin mut sock, buf).await;
assert!(rres == Ok(2) && reply == b"ok");
```

</td>
<td>

```rattle
let sim = SimRuntime::new(42); // fixed seed
let expired = sim.block_on_with(|h| async move {
    // 5s timeout vs 25s sleep -> runs in <1ms!
    h.timeout_ms(5_000, h.sleep_ms(25_000))
        .await == Err(SimElapsed)
});
assert!(expired && sim.now_ms() == 5_000);
```

</td>
</tr>
</table>

Runnable examples & benchmarks:
- [`examples/tcp_echo`](examples/tcp_echo/src/main.rt) — 48 concurrent async TCP clients, 192 frames byte-for-byte + timeout cancellation + graceful `Notify` shutdown.
- [`examples/http_server`](examples/http_server/src/main.rt) — Concurrent HTTP/1.1 server (`GET /health`, `POST /echo`, `404`) + graceful shutdown via `select!`.
- [`examples/sim_deterministic`](examples/sim_deterministic/src/main.rt) — Multi-seed deterministic replay of 8 actors spanning 120,000 ms virtual time in 2 ms wall time.
- [`benches/async_bench`](benches/async_bench/src/main.rt) — Reproducible MPSC, `SimRuntime`, TCP echo, and HTTP/1.1 head-to-head reactor benchmark suite ([full results in `docs/benchmarks.md`](docs/benchmarks.md)).

---

## What Is Formally Proved

Both `#![total]` protocol kernels — [`crates/core/tests/verify_core.rt`](crates/core/tests/verify_core.rt) and [`crates/sync/tests/verify_sync.rt`](crates/sync/tests/verify_sync.rt) — carry machine-checked AnTT `requires` / `ensures` contracts proved end-to-end by `rattle theorem` + `rattle verdict` with **0 axioms and 0 holes** across all 3 targets:

```rattle
// crates/core: proves a wake arriving mid-poll transitions POLLING -> NOTIFIED (never dropped)
fn on_wake(state: u8) -> Transition
    requires valid { state ≤ 5 }
    ensures closed          { (result.next ≤ 5) × (result.flag ≤ 1) }
    ensures from_idle       { state ≡ 0 → (result.next ≡ 1) × (result.flag ≡ 1) }
    ensures from_polling    { state ≡ 2 → (result.next ≡ 3) × (result.flag ≡ 0) }
    ensures terminal_done   { state ≡ 4 → (result.next ≡ 4) × (result.flag ≡ 0) }
    ensures terminal_cancel { state ≡ 5 → (result.next ≡ 5) × (result.flag ≡ 0) }
{ ... }

// crates/sync: proves Semaphore release conserves permits and wakes exactly when waiters exist
fn sem_release(s: SemModel) -> SemStep
    requires valid { s.permits ≤ s.max_permits }
    ensures bounded       { result.next.permits ≤ result.next.max_permits }
    ensures conservation  { s.permits < s.max_permits → result.next.permits ≡ s.permits + 1 }
    ensures wake_exact    { result.woke ≡ (if s.waiters > 0 { 1 } else { 0 }) }
{ ... }
```

### Automated 6/6 Negative Proof Guard

To guarantee contracts are never vacuous, [`scripts/prove.py --suite all --negative`](scripts/prove.py) mutates 3 invariants in `verify_core` and 3 invariants in `verify_sync`, asserting AnTT rejects every broken program with **zero executable emitted**:

```text
[prove] theorem PROVED for `rattle_async_verify_core` (364,835 bytes) -> 99,904 B binary (0 axioms, 0 holes)
[negative-proof] PASS: `lost-wakeup-during-poll`, `ring-push-off-by-one`, `deadline-underflow-guard` rejected (3/3)
[prove] theorem PROVED for `rattle_async_verify_sync` (486,075 bytes) -> 99,904 B binary (0 axioms, 0 holes)
[negative-proof] PASS: `oneshot-drop-clobbers-sent`, `semaphore-permit-leak`, `notify-broadcast-missed-epoch` rejected (3/3)
```

> [!NOTE]
> **Verification Boundary (`v0.2.0`):** Both pure `#![total]` state-machine kernels (`verify_core` for lifecycle/ring/wheel and `verify_sync` for oneshot/mpsc/semaphore/notify) pass `rattle verdict` with `0 axioms`, `0 holes` across `arm64-macos`, `aarch64-linux`, and `x86_64-linux`. The OS-facing runtime wrappers (`executor`, `sim`, `reactor`, `net`) compile with `--unproved` and are verified via deterministic simulation, live multi-client loopback suites, and static-PIE/0-LSE binary audits.

---

## Designed for Rattle, Not Just Ported from Rust

| Tokio / Rust Pattern | Why It Hurts in Rattle | How `rattle-async` Solves It |
|---|---|---|
| `Pin::new_unchecked` & `pin-project` | Requires `unsafe` pointer discipline across every combinator | **Native `pin` fields** (`Waiting(pin F)`, `&pin mut self`) — **0 `unsafe`** in all combinators |
| `RawWaker` + `Waker::from_raw` | Heap-boxes 16 B per clone and breaks `will_wake()` | **1-word `core::task::Task`** on `Arc<TaskWake>` (8 B inline, 0 alloc on clone, exact `Task::id()`) |
| Global `thread_local!` (`tokio::spawn`) | Rattle `thread_local!` is `#[partial]` and trips prover rules | **Explicit `Handle` capability** primary API + zero-TLS `rattle_async::block_on(fut)` sugar |
| `async fn` in traits | AnTT forbids contracts on trait `async fn` and generic `async` bounds | **`poll_*(&pin mut self)`** + `ghost` predicates + free `async fn` helpers (`read_exact`, `owned_read`) |
| Monolithic crate coupling | Splits ecosystem across incompatible runtimes | **`rattle_async_core` (985 LOC, 0 OS deps)** publishable independently for any Rattle runtime |
| Flaky wall-clock async tests | Non-deterministic schedules hide lost-wakeup & cancel bugs | **First-class `SimRuntime`** with monotonic virtual clock and seeded replay |

---

## Workspace Crates

Every crate uses plain `.rt` roots and stays strictly **`<= 1,000 LOC`** (enforced in CI via [`scripts/ci_check.py`](scripts/ci_check.py)). Ships manifests for **Bazel** ([`MODULE.bazel`](MODULE.bazel)), **`maraca.dev`** (`Seed.toml` per crate — see [`docs/packaging.md`](docs/packaging.md)), and **`shed`** (`Rattle.toml`).

| Crate | LOC | AnTT Kernel | Description |
|---|---|---|---|
| [`rattle_async_core`](crates/core) | 985 / 1000 | **Proved (0 axioms)** | Zero-OS-dep shared standard: 6-state lifecycle, ring & timer wheel math, native-`pin` combinators, `AsyncRead`/`AsyncWrite`/`Stream`, `OwnedRead`/`OwnedWrite`, driver traits |
| [`rattle_async_sync`](crates/sync) | 614 / 1000 | **Proved (0 axioms)** | `oneshot`, bounded `mpsc`, `Notify`, `Semaphore` — strict wake-outside-lock leveled mutexes |
| [`rattle_async_executor`](crates/executor) | 961 / 1000 | — | 1-word `TaskWaker`, `CurrentThreadRuntime` (`!Send`, `run_on_threads`), `MultiThreadRuntime` (`spawn_blocking`), `JoinHandle`, `AbortHandle`, `block_on` |
| [`rattle_async_sim`](crates/sim) | 438 / 1000 | — | Deterministic virtual-clock `SimRuntime`, `SimHandle`, `SimSleep`, `SimTimeout` |
| [`rattle_async_reactor`](crates/reactor) | 966 / 1000 | — | `KqueueReactor` (O(1) Darwin `_kqueue`/`_kevent`), `EpollReactor` (12B/16B self-probing Linux), `PollReactor` fallback, sticky edge latches, shared `TimerQueue` |
| [`rattle_async_net`](crates/net) | 993 / 1000 | — | Cross-platform `AsyncTcpListener`, `AsyncTcpStream` (`AsyncRead`/`Write` + `OwnedRead`/`Write`), `AsyncUdpSocket`, `OwnedMemIo`, `sleep_ms`, `timeout_ms` |
| [`rattle_async`](crates/rattle_async) | 287 / 1000 | — | Batteries-included Tokio-familiar umbrella facade re-exporting all layers (`5,244` total LOC) |

---

## Verified Gate Results (`v0.2.0`)

All verification gates executed with real command output on Apple Silicon macOS (with [`xymoxy/rattle#4`](https://github.com/xymoxy/rattle/pull/4)), `FROM scratch` `linux/arm64` Docker, `qemu-aarch64 -cpu cortex-a53`, and `x86_64-linux`:

| Gate | Target / Environment | Binary & Size | Measured Result |
|---|---|---|---|
| **AnTT Core Verdict** | `arm64-macos` / `aarch64-linux` / `x86_64-linux` | `verify_core` (`99.9 KB` / `131 KB` / `79.0 KB`) | **PASS** — `0 axioms`, `0 holes`, `0` LSE, `FROM scratch` exit `0`, **3/3 negative mutations rejected** |
| **AnTT Sync Verdict** | `arm64-macos` / `aarch64-linux` / `x86_64-linux` | `verify_sync` (`99.9 KB` / `131 KB` / `79.0 KB`) | **PASS** — `0 axioms`, `0 holes`, `0` LSE, `FROM scratch` exit `0`, **3/3 negative mutations rejected** |
| **Completion I/O (`OwnedRead`/`Write`)** | `arm64-macos` (`Kqueue`) & `aarch64-linux` (`Epoll`) | `test_owned_io` (`477 KB` / `461 KB`) | **PASS** — In-memory `OwnedMemIo` + live TCP loopback buffer ownership round-trip, `0 unsafe` |
| **Native macOS `KqueueReactor`** | `arm64-macos` (Mach-O, `codesign` valid) | `tcp_echo` (`576 KB`), `http_server` (`560 KB`) | **PASS** — `48/48` TCP clients (`83 ms`), `16/16` HTTP/1.1 (`15 ms`); HTTP bench **`7,111 req/s`** med (**4.4×** vs `Poll`) |
| **ARM64 Linux `EpollReactor` (`0 LSE`)** | `linux/arm64` Docker + `cortex-a53` | `tcp_echo` (`592 KB`), `http_server` (`592 KB`) | **PASS** — Static-PIE (`0 PT_INTERP`, **`0` LSE**); `http_server` **`4 ms`**, `sim` **`5 ms`**, HTTP bench **`2,844 req/s`** (**2.6×** vs `Poll`) |
| **x86-64 Linux & CI Checks** | `x86_64-linux` + `scripts/ci_check.py` | `verify_core`, `verify_sync`, `tcp_echo` (`260 KB`), `http_server` | **PASS** — Static-PIE ELF64 (`EM_X86_64`), 12 TOML manifests (`0.2.0`), all 7 crates `<= 1,000 LOC`, 0 banned tokens |

---

## Building, Proving & Testing

Set `RATTLE_ROOT` to your local Rattle checkout (defaults to `/Users/dan/code/rattle`).

```bash
# 1. Prove BOTH AnTT kernels (core + sync) + run all 6 negative mutation checks
python3 scripts/prove.py --suite all --target arm64-macos --negative
python3 scripts/prove.py --suite all --target aarch64-linux
python3 scripts/prove.py --suite all --target x86_64-linux

# 2. Run static guardrails (12 manifests, <=1000 LOC/crate, 0 unsafe pin, 0 Waker::from_raw)
python3 scripts/ci_check.py

# 3. Build & run flagship examples + head-to-head reactor benchmarks
python3 scripts/build.py --layers full --crate-name tcp_echo examples/tcp_echo/src/main.rt -o build/tcp_echo && ./build/tcp_echo
python3 scripts/build.py --layers full --crate-name http_server examples/http_server/src/main.rt -o build/http_server && ./build/http_server
python3 scripts/build.py --layers full --crate-name async_bench benches/async_bench/src/main.rt -o build/async_bench && ./build/async_bench
```

<details>
<summary><b>Unit tests, completion I/O test, static-PIE / 0-LSE ELF audit, and Docker verification</b></summary>

```bash
python3 scripts/build.py --layers core --crate-name test_core crates/core/tests/test_core.rt -o build/test_core && ./build/test_core
python3 scripts/build.py --layers executor --crate-name test_executor crates/executor/tests/test_executor.rt -o build/test_executor && ./build/test_executor
python3 scripts/build.py --layers full --crate-name test_net crates/net/tests/test_net.rt -o build/test_net && ./build/test_net
python3 scripts/build.py --layers full --crate-name test_owned_io crates/net/tests/test_owned_io.rt -o build/test_owned_io && ./build/test_owned_io

# Audit aarch64-linux binaries for static-PIE (0 PT_INTERP) and 0 ARMv8.1 LSE opcodes
python3 scripts/check_aarch64_elf.py build/rattle_async_verify_core-aarch64-linux build/rattle_async_verify_sync-aarch64-linux
```

</details>

---

## Project Docs & Ecosystem Research

- [`PLAN.md`](PLAN.md) — Architecture, locked design decisions (`1B, 2A, 3B`), and engineering rationale
- [`docs/benchmarks.md`](docs/benchmarks.md) — Full `Kqueue` vs `Poll` vs `Epoll` benchmark methodology & honest comparison vs `coil`, `ratio`, `rokio`
- [`docs/packaging.md`](docs/packaging.md) — Publishing `rattle_async_core` and `rattle_async` to [`maraca.dev`](https://maraca.dev), `shed`, and Bazel
- [`docs/ecosystem-roadmap.md`](docs/ecosystem-roadmap.md) & [`docs/rattle-ecosystem-opportunities.pdf`](docs/rattle-ecosystem-opportunities.pdf) — Evidence-cited Rattle ecosystem survey, compiler gap audit, and top-3 high-impact next projects
- [`PM_BOARD.md`](PM_BOARD.md) & [`docs/pm-board.html`](docs/pm-board.html) — Live Kanban board & epic specs ([`docs/epics/`](docs/epics/))

## Contributing

Issues, proof extensions, benchmarks, and PRs are welcome. Keep each crate `<= 1,000 LOC`, avoid `unsafe` pinning or `Waker::from_raw`, and ensure `python3 scripts/ci_check.py` and `python3 scripts/prove.py --suite all --negative` pass before opening a PR.

## License

Licensed under the [Apache License 2.0](LICENSE).
