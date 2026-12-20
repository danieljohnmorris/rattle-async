<div align="center">

# rattle-async

**A formally verified, Tokio-familiar, cross-platform async runtime and core for [Rattle](https://github.com/anthropics/rattle).**

Zero C dependencies · Pure-Rattle Linux `io_uring` + Darwin `kqueue` · Zero `unsafe` pinning · Static-PIE binaries down to 79 KB.

[![Release v0.3.0](https://img.shields.io/badge/release-v0.3.0-0d9488?style=flat-square)](https://github.com/danieljohnmorris/rattle-async/releases/tag/v0.3.0)
[![maraca.dev](https://img.shields.io/badge/maraca.dev-7%2F7%20verified%20(v0.2.0)-0891b2?style=flat-square)](https://maraca.dev)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-2563eb?style=flat-square)](LICENSE)
[![AnTT Verified](https://img.shields.io/badge/AnTT%203%20kernels-0%20axioms%20%C2%B7%200%20holes%20%C2%B7%209%20neg%20tests-0f766e?style=flat-square)](#what-is-formally-proved)
[![Targets](https://img.shields.io/badge/targets-arm64--macos%20(kqueue)%20%7C%20aarch64--linux%20(io__uring)%20%7C%20x86__64--linux-f97316?style=flat-square)](#verified-gate-results-v030)

[Overview](#overview) ·
[Quickstart](#quickstart) ·
[Formal Proofs](#what-is-formally-proved) ·
[Why Not Tokio 1:1?](#designed-for-rattle-not-just-ported-from-rust) ·
[Crates](#workspace-crates) ·
[Benchmarks](docs/benchmarks.md) ·
[Packaging](docs/packaging.md) ·
[Build & Verify](#building-proving--testing)

<br/>

<img src="docs/assets/banner.svg" alt="rattle-async v0.3.0 layered architecture" width="920"/>

</div>

---

## Overview

`rattle-async` is a pure-Rattle async runtime and shared ecosystem core built around Rattle's unique strengths: native `pin` fields, linear types, 1-word `core::task::Task` wakers, leveled mutexes, and machine-checked AnTT proofs.

* **Pure-Rattle Native Linux `io_uring` Backend (`v0.3.0`):** Paired with upstream compiler PR [`xymoxy/rattle#5`](https://github.com/xymoxy/rattle/pull/5) (`io_uring_setup`, `io_uring_enter`, `io_uring_register`, `mmap_fd`, `munmap_raw`), [`rattle_async_uring`](crates/uring) drives Linux 5.4+/6.12 `io_uring` rings with **zero C code and zero `liburing`** — supporting multishot `IORING_POLL_ADD_MULTI`, `IORING_OP_TIMEOUT`, direct `IORING_OP_READ`/`IORING_OP_WRITE`/`IORING_OP_NOP`, and true completion-based TCP `OwnedRead`/`OwnedWrite` via `IORING_OP_RECV`/`IORING_OP_SEND`. Automatically falls back to `EpollReactor` under restricted Docker seccomp or stock compilers.
* **Three Formally Verified AnTT Kernels (`v0.3.0`):** Pure `#![total]` protocol kernels for **`core`** (6-state task lifecycle, FIFO ring, timer wheel), **`sync`** (`oneshot`, bounded `mpsc`, `Semaphore`, `Notify`), and **`uring`** (SQ/CQ ring bounds + 4-state `InflightOp` cancelled-in-flight zero-UAF DMA ownership) all pass `rattle theorem` + `rattle verdict` with **0 axioms and 0 holes** across all 3 targets — guarded by **9/9 automated negative mutation tests**.
* **Native O(1) `KqueueReactor` on Apple Silicon (`v0.2.0`+):** Paired with upstream PR [`xymoxy/rattle#4`](https://github.com/xymoxy/rattle/pull/4), `Reactor::new()` selects `KqueueReactor` on upgraded `arm64-macos` (**4.4× faster median HTTP/1.1 throughput** vs `PollReactor`: `7,111` vs `1,600 req/s`) with automatic `PollReactor` fallback.
* **Live & Server-Verified on [`maraca.dev`](https://maraca.dev):** All 7 `v0.2.0` crates (`rattle_async_core`, `rattle_async_sync`, `rattle_async_executor`, `rattle_async_sim`, `rattle_async_reactor`, `rattle_async_net`, `rattle_async`) are published live and **server-side AnTT-verified (`VERIFIED: yes`)** on `maraca.dev` (`maraca search rattle_async`).
* **Tokio-Familiar Ergonomics + `SimRuntime`:** `Runtime`, `Handle`, `block_on`, `spawn`, `spawn_blocking`, `join!`, `select!`, `oneshot`, bounded `mpsc` (**up to 2.63M msg/s**), `Notify`, `Semaphore`, `AsyncTcp*`, `AsyncUdp*`, `OwnedRead`/`OwnedWrite`, `sleep_ms`, `timeout_ms`, and deterministic virtual-clock **`SimRuntime`** (**up to 76,923×** virtual-time speedup).
* **True 3-Target Native & Static-PIE Binaries:** Native Mach-O on Apple Silicon **`arm64-macos`** (`codesign`-verified), zero-libc `FROM scratch` static-PIE **`aarch64-linux`** (**0 ARMv8.1 LSE opcodes** — Raspberry Pi Zero 2 W / Cortex-A53 safe), and static-PIE **`x86_64-linux`** ELF64 — with zero C code and zero external linkers.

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
    // Auto-selects IoUringReactor (Linux 5.4+) -> EpollReactor (Linux) -> KqueueReactor (macOS) -> PollReactor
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
<th>Completion I/O (<code>IORING_OP_SEND</code>/<code>RECV</code>)</th>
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
use rattle_async::io::{OwnedBuf, owned_read, owned_write};

let buf = OwnedBuf::from_slice(b"ok");
let (wres, buf) = owned_write(&pin mut sock, buf).await;
assert!(wres.is_ok());
let (rres, reply) = owned_read(&pin mut sock, buf).await;
assert!(rres == Ok(2) && reply.as_slice() == b"ok");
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

Runnable examples, tests & benchmarks:
- [`crates/uring/tests/test_uring.rt`](crates/uring/tests/test_uring.rt) — Live `IORING_OP_NOP`, pipe `IORING_OP_WRITE`/`READ`, cancelled-in-flight zero-UAF DMA test, TCP `IORING_OP_SEND`/`RECV`, and automatic seccomp/macOS fallback verification.
- [`examples/tcp_echo`](examples/tcp_echo/src/main.rt) — 48 concurrent async TCP clients, 192 frames byte-for-byte + timeout cancellation + graceful `Notify` shutdown.
- [`examples/http_server`](examples/http_server/src/main.rt) — Concurrent HTTP/1.1 server (`GET /health`, `POST /echo`, `404`) + graceful shutdown via `select!`.
- [`examples/sim_deterministic`](examples/sim_deterministic/src/main.rt) — Multi-seed deterministic replay of 8 actors spanning 120,000 ms virtual time in 1 ms wall time.
- [`benches/async_bench`](benches/async_bench/src/main.rt) — Reproducible MPSC, `SimRuntime`, TCP echo, and HTTP/1.1 head-to-head `IoUring` vs `Epoll` vs `Kqueue` vs `Poll` benchmark suite ([full results in `docs/benchmarks.md`](docs/benchmarks.md)).

---

## What Is Formally Proved

Three `#![total]` protocol kernels — [`verify_core.rt`](crates/core/tests/verify_core.rt), [`verify_sync.rt`](crates/sync/tests/verify_sync.rt), and [`verify_uring.rt`](crates/uring/tests/verify_uring.rt) — carry machine-checked AnTT `requires` / `ensures` contracts proved end-to-end by `rattle theorem` + `rattle verdict` with **0 axioms and 0 holes** across all 3 targets:

```rattle
// crates/uring: proves dropping an in-flight io_uring op NEVER frees DMA buffer before CQE arrives
fn op_on_drop(state: u8) -> OpStep
    requires valid { state ≤ 3 }
    ensures closed            { (result.next ≤ 3) × (result.action ≤ 2) }
    ensures no_uaf_inflight   { state ≡ 1 → (result.next ≡ 3) × (result.action ≡ 0) }
    ensures free_when_done    { state ≡ 2 → (result.next ≡ 0) × (result.action ≡ 2) }
{ ... }

fn op_on_cqe(state: u8) -> OpStep
    requires valid { state ≤ 3 }
    ensures deliver_active          { state ≡ 1 → (result.next ≡ 2) × (result.action ≡ 1) }
    ensures deferred_free_cancelled { state ≡ 3 → (result.next ≡ 0) × (result.action ≡ 2) }
{ ... }
```

### Automated 9/9 Negative Proof Guard

To guarantee contracts are never vacuous, [`scripts/prove.py --suite all --negative`](scripts/prove.py) injects 9 distinct protocol bugs across all 3 kernels and asserts AnTT rejects every broken build with **zero executable emitted**:

```text
[prove] `rattle_async_verify_core`  -> PROVED (0 axioms, 0 holes) | 3/3 mutations rejected (lost-wakeup, ring-off-by-one, deadline-underflow)
[prove] `rattle_async_verify_sync`  -> PROVED (0 axioms, 0 holes) | 3/3 mutations rejected (oneshot-clobber, semaphore-leak, notify-epoch)
[prove] `rattle_async_verify_uring` -> PROVED (0 axioms, 0 holes) | 3/3 mutations rejected (sq-overflow, uaf-on-cancel, cqe-lost-delivery)
```

> [!NOTE]
> **Verification Boundary (`v0.3.0`):** All three pure `#![total]` protocol kernels (`core`, `sync`, `uring`) pass `rattle verdict` with `0 axioms`, `0 holes` across `arm64-macos`, `aarch64-linux`, and `x86_64-linux` (9/9 verdicts + 9/9 negative mutations). Additionally, all 7 `v0.2.0` crates pass full server-side AnTT verification on `maraca.dev`. The `v0.3.0` OS-facing runtime drivers (`IoUringReactor`, `EpollReactor`, `KqueueReactor`, `net`) compile with `--unproved` and are verified via deterministic simulation, live Linux 6.12 Docker `io_uring` + macOS `kqueue` suites, and static-PIE/0-LSE binary audits.

---

## Designed for Rattle, Not Just Ported from Rust

| Tokio / Rust Pattern | Why It Hurts in Rattle | How `rattle-async` Solves It |
|---|---|---|
| `Pin::new_unchecked` & `pin-project` | Requires `unsafe` pointer discipline across every combinator | **Native `pin` fields** (`Waiting(pin F)`, `&pin mut self`) — **0 `unsafe`** in all combinators |
| `RawWaker` + `Waker::from_raw` | Heap-boxes 16 B per clone and breaks `will_wake()` | **1-word `core::task::Task`** on `Arc<TaskWake>` (8 B inline, 0 alloc on clone, exact `Task::id()`) |
| Global `thread_local!` (`tokio::spawn`) | Rattle `thread_local!` is `#[partial]` and trips prover rules | **Explicit `Handle` capability** primary API + zero-TLS `rattle_async::block_on(fut)` sugar |
| `async fn` in traits | AnTT forbids contracts on trait `async fn` and generic `async` bounds | **`poll_*(&pin mut self)`** + `ghost` predicates + free `async fn` helpers (`read_exact`, `owned_read`) |
| C11 `liburing` FFI driver | Introduces C build deps & FFI axioms | **Pure-Rattle `rattle_async_uring`** invoking Linux `io_uring` syscalls directly (`0` C, `0` FFI axioms) |
| Flaky wall-clock async tests | Non-deterministic schedules hide lost-wakeup & cancel bugs | **First-class `SimRuntime`** with monotonic virtual clock and seeded replay |

---

## Workspace Crates

Every crate uses plain `.rt` roots and stays strictly **`<= 1,000 LOC`** (enforced in CI via [`scripts/ci_check.py`](scripts/ci_check.py)). Ships manifests for **Bazel** ([`MODULE.bazel`](MODULE.bazel)), **`maraca.dev`** (`Seed.toml` per crate — see [`docs/packaging.md`](docs/packaging.md)), and **`shed`** (`Rattle.toml`).

| Crate | LOC | AnTT Kernel | Description |
|---|---|---|---|
| [`rattle_async_core`](crates/core) | 979 / 1000 | **Proved (0 axioms)** | Zero-OS-dep shared standard: 6-state lifecycle, ring & timer wheel math, native-`pin` combinators, `AsyncRead`/`AsyncWrite`/`Stream`, `OwnedRead`/`OwnedWrite`, driver traits |
| [`rattle_async_sync`](crates/sync) | 643 / 1000 | **Proved (0 axioms)** | `oneshot`, bounded `mpsc`, `Notify`, `Semaphore` — strict wake-outside-lock discipline |
| [`rattle_async_executor`](crates/executor) | 991 / 1000 | — | 1-word `TaskWaker`, `CurrentThreadRuntime` (`!Send`, `run_on_threads`), `MultiThreadRuntime` (`spawn_blocking`), `JoinHandle`, `AbortHandle`, `block_on` |
| [`rattle_async_sim`](crates/sim) | 456 / 1000 | — | Deterministic virtual-clock `SimRuntime`, `SimHandle`, `SimSleep`, `SimTimeout` |
| [`rattle_async_uring`](crates/uring) | 599 / 1000 | **Proved (0 axioms)** | Pure-Rattle Linux `io_uring` completion & multishot readiness reactor (`IORING_OP_READ`/`WRITE`/`SEND`/`RECV`/`NOP`/`POLL_ADD_MULTI`/`TIMEOUT`) |
| [`rattle_async_reactor`](crates/reactor) | 889 / 1000 | — | Unified cross-platform reactor: `IoUringReactor` → `EpollReactor` → `KqueueReactor` → `PollReactor` with automatic capability probing |
| [`rattle_async_net`](crates/net) | 995 / 1000 | — | Cross-platform `AsyncTcpListener`, `AsyncTcpStream` (`AsyncRead`/`Write` + `OwnedRead`/`Write` over `io_uring`), `AsyncUdpSocket`, `OwnedMemIo`, `sleep_ms`, `timeout_ms` |
| [`rattle_async`](crates/rattle_async) | 308 / 1000 | — | Batteries-included Tokio-familiar umbrella facade re-exporting all layers (`5,860` total LOC across 8 crates) |

---

## Verified Gate Results (`v0.3.0`)

All verification gates executed with real command output on Apple Silicon macOS (with [`xymoxy/rattle#4`](https://github.com/xymoxy/rattle/pull/4) + [`xymoxy/rattle#5`](https://github.com/xymoxy/rattle/pull/5)), Linux 6.12.76 `linux/arm64` Docker (`--security-opt seccomp=unconfined`, default seccomp, and `FROM scratch`), and `x86_64-linux`:

| Gate | Target / Environment | Binary & Size | Measured Result |
|---|---|---|---|
| **AnTT Core Verdict** | `arm64-macos` / `aarch64-linux` / `x86_64-linux` | `verify_core` (`99.9 KB` / `131 KB` / `79.2 KB`) | **PASS** — `0 axioms`, `0 holes`, `0` LSE, `FROM scratch` exit `0`, **3/3 negative mutations rejected** |
| **AnTT Sync Verdict** | `arm64-macos` / `aarch64-linux` / `x86_64-linux` | `verify_sync` (`99.9 KB` / `131 KB` / `79.2 KB`) | **PASS** — `0 axioms`, `0 holes`, `0` LSE, `FROM scratch` exit `0`, **3/3 negative mutations rejected** |
| **AnTT `io_uring` Verdict** | `arm64-macos` / `aarch64-linux` / `x86_64-linux` | `verify_uring` (`99.9 KB` / `131 KB` / `79.2 KB`) | **PASS** — `0 axioms`, `0 holes`, `0` LSE, `FROM scratch` exit `0`, **3/3 negative mutations rejected** |
| **Live Linux 6.12 `io_uring`** | `linux/arm64` Docker (`seccomp=unconfined`, `0` LSE) | `test_uring` (`461 KB`), `tcp_echo` (`395 KB`), `http_server` (`395 KB`) | **PASS** — 16× `OP_NOP`, pipe `OP_READ`/`WRITE`, cancel-inflight zero-UAF, TCP `OP_SEND`/`RECV`, `tcp_echo` `58–75 ms`, `http_server` `2–6 ms`, HTTP bench up to `12.8k–21.3k req/s` |
| **Graceful Seccomp & macOS Fallback** | Default Docker seccomp (`Epoll`) & `arm64-macos` (`Kqueue`) | `test_uring`, `test_net`, `test_owned_io`, `tcp_echo`, `http_server` | **PASS** — Auto-falls back to `EpollReactor` under seccomp & `KqueueReactor` on macOS (`codesign` valid; MPSC `2.50M msg/s`, `SimRuntime` `76,923×`) |
| **`maraca.dev` & `x86_64-linux`** | `https://maraca.dev` + `x86_64-linux` + `ci_check.py` | 7/7 `v0.2.0` seeds `(verified)`; `x86_64` `tcp_echo` (`282 KB`), `test_uring` (`286 KB`) | **PASS** — Static-PIE ELF64 (`EM_X86_64`), 13 TOML manifests (`0.3.0`), all 8 crates `<= 1,000 LOC`, 0 banned tokens |

---

## Building, Proving & Testing

Set `RATTLE_ROOT` to your local Rattle checkout (defaults to `/Users/dan/code/rattle`).

```bash
# 1. Prove ALL THREE AnTT kernels (core + sync + uring) + run all 9 negative mutation checks
python3 scripts/prove.py --suite all --target arm64-macos --negative
python3 scripts/prove.py --suite all --target aarch64-linux
python3 scripts/prove.py --suite all --target x86_64-linux

# 2. Run static guardrails (13 manifests, <=1000 LOC/crate, 0 unsafe pin, 0 Waker::from_raw)
python3 scripts/ci_check.py

# 3. Build & run live Linux io_uring verification suite + flagship examples
python3 scripts/build.py --layers full --target aarch64-linux crates/uring/tests/test_uring.rt -o build/test_uring-aarch64-linux
docker run --rm --platform linux/arm64 --security-opt seccomp=unconfined -v "$PWD/build:/b:ro" alpine:3.21 /b/test_uring-aarch64-linux

# 4. Run native examples & head-to-head reactor benchmarks
python3 scripts/build.py --layers full examples/tcp_echo/src/main.rt -o build/tcp_echo && ./build/tcp_echo
python3 scripts/build.py --layers full benches/async_bench/src/main.rt -o build/async_bench && ./build/async_bench
```

<details>
<summary><b>Unit tests, completion I/O test, static-PIE / 0-LSE ELF audit, and maraca.dev install</b></summary>

```bash
# Install v0.2.0 server-verified crates from maraca.dev
maraca search rattle_async
maraca add rattle_async_core
maraca add rattle_async

# Local test binaries
python3 scripts/build.py --layers core crates/core/tests/test_core.rt -o build/test_core && ./build/test_core
python3 scripts/build.py --layers executor crates/executor/tests/test_executor.rt -o build/test_executor && ./build/test_executor
python3 scripts/build.py --layers full crates/net/tests/test_net.rt -o build/test_net && ./build/test_net
python3 scripts/build.py --layers full crates/net/tests/test_owned_io.rt -o build/test_owned_io && ./build/test_owned_io

# Audit aarch64-linux binaries for static-PIE (0 PT_INTERP) and 0 ARMv8.1 LSE opcodes
python3 scripts/check_aarch64_elf.py build/rattle_async_verify_core-aarch64-linux build/rattle_async_verify_sync-aarch64-linux build/rattle_async_verify_uring-aarch64-linux build/test_uring-aarch64-linux
```

</details>

---

## Project Docs & Ecosystem Research

- [`PLAN.md`](PLAN.md) — Architecture, locked design decisions (`1B, 2A, 3B`), and engineering rationale
- [`docs/benchmarks.md`](docs/benchmarks.md) — Full `IoUring` vs `Epoll` vs `Kqueue` vs `Poll` benchmark results & honest comparison vs `coil`, `ratio`, `rokio`
- [`docs/packaging.md`](docs/packaging.md) — Live [`maraca.dev`](https://maraca.dev) verified seeds, `shed`, and Bazel manifests
- [`docs/ecosystem-roadmap.md`](docs/ecosystem-roadmap.md) & [`docs/rattle-ecosystem-opportunities.pdf`](docs/rattle-ecosystem-opportunities.pdf) — Evidence-cited Rattle ecosystem survey, compiler gap audit, and top-3 high-impact next projects
- [`PM_BOARD.md`](PM_BOARD.md) & [`docs/pm-board.html`](docs/pm-board.html) — Live Kanban board & epic specs ([`docs/epics/`](docs/epics/))

## Contributing

Issues, proof extensions, benchmarks, and PRs are welcome. Keep each crate `<= 1,000 LOC`, avoid `unsafe` pinning or `Waker::from_raw`, and ensure `python3 scripts/ci_check.py` and `python3 scripts/prove.py --suite all --negative` pass before opening a PR.

## License

Licensed under the [Apache License 2.0](LICENSE).
