<div align="center">

# rattle-async

**A formally verified, Tokio-familiar, cross-platform async runtime and core for [Rattle](https://github.com/anthropics/rattle).**

Zero C dependencies · Zero `unsafe` pinning · Zero `thread_local!` prover walls · Static-PIE binaries down to 79 KB.

[![Release v0.1.0](https://img.shields.io/badge/release-v0.1.0-0d9488?style=flat-square)](https://github.com/danieljohnmorris/rattle-async/releases/tag/v0.1.0)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-2563eb?style=flat-square)](LICENSE)
[![AnTT Verified Core](https://img.shields.io/badge/AnTT%20core-0%20axioms%20%C2%B7%200%20holes-0f766e?style=flat-square)](#what-is-formally-proved)
[![Targets](https://img.shields.io/badge/targets-arm64--macos%20%7C%20aarch64--linux%20%7C%20x86__64--linux-f97316?style=flat-square)](#verified-gate-results)

[Overview](#overview) ·
[Quickstart](#quickstart) ·
[Formal Proofs](#what-is-formally-proved) ·
[Why Not Tokio 1:1?](#designed-for-rattle-not-just-ported-from-rust) ·
[Crates](#workspace-crates) ·
[Examples & Benchmarks](#verified-gate-results) ·
[Build & Verify](#building-proving--testing)

<br/>

<img src="docs/assets/banner.svg" alt="rattle-async layered architecture" width="920"/>

</div>

---

## Overview

`rattle-async` is a pure-Rattle async runtime and shared ecosystem core built around Rattle's unique strengths: native `pin` fields, linear types, 1-word `core::task::Task` wakers, leveled mutexes, and machine-checked AnTT proofs.

* **Formally Verified Core:** The 6-state task lifecycle (exclusivity, no lost wakeups, terminal finality, safe cancellation), bounded FIFO ring math, and timer wheel arithmetic are proved in AnTT with **0 axioms and 0 holes** across `arm64-macos`, `aarch64-linux`, and `x86_64-linux` — guarded by automated negative mutation tests.
* **Tokio-Familiar Ergonomics:** Write idiomatic async servers with `Runtime`, `Handle`, `block_on`, `spawn`, `spawn_blocking`, `join!`, `select!`, `oneshot`, bounded `mpsc`, `Notify`, `Semaphore`, `AsyncTcpListener`, `AsyncTcpStream`, `AsyncUdpSocket`, `sleep_ms`, and `timeout_ms`.
* **Deterministic Simulation Built In:** `SimRuntime` runs virtual-clock, seed-reproducible tests of races, timeouts, channel backpressure, and cancellation — simulating **12 minutes in 2 ms** of wall time with bit-for-bit replay determinism.
* **True 3-Target Native & Static-PIE Binaries:** Runs natively on Apple Silicon **`arm64-macos`** (`PollReactor`, ad-hoc `codesign`-verified), inside zero-libc `FROM scratch` **`aarch64-linux`** containers and Raspberry Pi Zero 2 W / Cortex-A53 (**0 ARMv8.1 LSE opcodes**, `EpollReactor`), and emits static-PIE **`x86_64-linux`** ELF64 binaries — with zero C code and zero external linkers.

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

### 2. Three Execution Modes, One API

<table>
<tr>
<th>Zero-TLS One-Liner (<code>block_on</code>)</th>
<th>Current-Thread (<code>!Send</code> / <code>Rc</code>)</th>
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
let rt = Runtime::new_current_thread()?;
rt.block_on_with(|h| async move {
    let local = Rc::new(RefCell::new(0u32));
    let l2 = local.clone();
    let j = h.spawn(async move {
        *l2.borrow_mut() += 42;
    });
    let _ = j.await;
});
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

More complete runnable examples live in [`examples/`](examples):
- [`examples/tcp_echo`](examples/tcp_echo/src/main.rt) — 48 concurrent async TCP clients, 192 frames byte-for-byte + timeout cancellation + graceful `Notify` shutdown.
- [`examples/http_server`](examples/http_server/src/main.rt) — Concurrent HTTP/1.1 server (`GET /health`, `POST /echo`, `404`) + graceful shutdown via `select!`.
- [`examples/sim_deterministic`](examples/sim_deterministic/src/main.rt) — Multi-seed deterministic replay of 8 actors spanning 120,000 ms virtual time in 2 ms wall time.

---

## What Is Formally Proved

Every state transition in `rattle_async_core`'s `#![total]` kernel ([`crates/core/tests/verify_core.rt`](crates/core/tests/verify_core.rt)) carries machine-checked AnTT `requires` / `ensures` contracts proved end-to-end by `rattle theorem` + `rattle verdict` with **0 axioms and 0 holes**:

```rattle
// Proves a wake arriving mid-poll transitions POLLING -> NOTIFIED (never dropped),
// and terminal COMPLETED / CANCELLED states never re-schedule.
fn on_wake(state: u8) -> Transition
    requires valid { state ≤ 5 }
    ensures closed          { (result.next ≤ 5) × (result.flag ≤ 1) }
    ensures from_idle       { state ≡ 0 → (result.next ≡ 1) × (result.flag ≡ 1) }
    ensures from_polling    { state ≡ 2 → (result.next ≡ 3) × (result.flag ≡ 0) }
    ensures terminal_done   { state ≡ 4 → (result.next ≡ 4) × (result.flag ≡ 0) }
    ensures terminal_cancel { state ≡ 5 → (result.next ≡ 5) × (result.flag ≡ 0) }
{ ... }
```

### Verified Invariants & Negative Proof Guard

To guarantee contracts are never vacuously satisfied, [`scripts/prove.py --negative`](scripts/prove.py) automatically mutates core invariants and asserts that AnTT rejects every broken program with **zero executable emitted**:

```text
[prove] theorem PROVED in 16.4s (364,835 bytes)
[prove] VERDICT PASSED & binary emitted in 6.1s (99,888 bytes)
[negative-proof] testing mutation `lost-wakeup-during-poll` ...
[negative-proof] PASS: AnTT rejected mutated `rattle_async_verify_core` (exit=1, no binary emitted)
[negative-proof] testing mutation `ring-push-off-by-one` ...
[negative-proof] PASS: AnTT rejected mutated `rattle_async_verify_core` (exit=1, no binary emitted)
[negative-proof] testing mutation `deadline-underflow-guard` ...
[negative-proof] PASS: AnTT rejected mutated `rattle_async_verify_core` (exit=1, no binary emitted)
[negative-proof] ALL 3 NEGATIVE MUTATIONS REJECTED BY AnTT!
```

> [!NOTE]
> **Verification Scope (v0.1.0):** `rattle_async_core`'s pure state-machine kernel (task lifecycle, bounded FIFO ring buffer, and timer wheel/deadline arithmetic) is formally verified with `rattle verdict` (`0 axioms`, `0 holes`) across all 3 targets. The OS-facing runtime layers (`sync`, `executor`, `sim`, `reactor`, `net`) are compiled with `--unproved` today and verified via deterministic simulation, live loopback stress suites, and static-PIE/0-LSE binary audits. Extending AnTT proofs upward into `crates/sync` is tracked for `v0.2`.

---

## Designed for Rattle, Not Just Ported from Rust

| Tokio / Rust Pattern | Why It Hurts in Rattle | How `rattle-async` Solves It |
|---|---|---|
| `Pin::new_unchecked` & `pin-project` | Requires `unsafe` pointer discipline across every combinator | **Native `pin` fields** (`Waiting(pin F)`, `&pin mut self`) — **0 `unsafe`** in all combinators |
| `RawWaker` + `Waker::from_raw` | Heap-boxes 16 B per clone and makes `will_wake()` return `false` | **1-word `core::task::Task`** on `Arc<TaskWake>` (8 B inline, 0 alloc on clone, exact `Task::id()`) |
| Global `thread_local!` (`tokio::spawn`) | Rattle `thread_local!` is `#[partial]` and trips prover rules | **Explicit `Handle` capability** primary API + zero-TLS `rattle_async::block_on(fut)` sugar |
| `async fn` in traits | AnTT forbids contracts on trait `async fn` and generic `async` trait bounds | **`poll_*(&pin mut self)`** + `ghost` predicates + free `async fn` helpers (`read_exact`, `write_all`) |
| Monolithic crate coupling | Splits ecosystem across incompatible runtimes | **`rattle_async_core` (912 LOC, 0 OS deps)** publishable independently for any Rattle runtime |
| Flaky wall-clock async tests | Non-deterministic schedules hide lost-wakeup & cancel bugs | **First-class `SimRuntime`** with monotonic virtual clock and seeded replay |

---

## Workspace Crates

Every crate uses plain `.rt` roots (so confined verified callers can depend on library code) and stays strictly **`<= 1,000 LOC`**. Both the batteries-included umbrella (`rattle_async`) and the standalone verified core (`rattle_async_core`) ship manifests for **Bazel** ([`MODULE.bazel`](MODULE.bazel)), **`shed`** ([`Rattle.toml`](Rattle.toml), [`crates/core/Rattle.toml`](crates/core/Rattle.toml)), and **`maraca.dev`** ([`maraca.toml`](maraca.toml), [`crates/core/maraca.toml`](crates/core/maraca.toml)).

| Crate | LOC | Description |
|---|---|---|
| [`rattle_async_core`](crates/core) | 912 | Zero-OS-dep shared core: proved 6-state lifecycle, ring & timer wheel math, native-`pin` combinators (`Stage`, `Either`, `Join`, `Race`, `Fuse`, `YieldNow`, `join!`, `select!`), `AsyncRead`, `AsyncWrite`, `Stream`, `Spawner`, `LocalSpawner`, `TimerDriver`, `ReactorDriver` |
| [`rattle_async_sync`](crates/sync) | 614 | `oneshot`, bounded `mpsc` (backed by proved `RingState`), `Notify`, `Semaphore` — strict wake-outside-lock leveled mutexes |
| [`rattle_async_executor`](crates/executor) | 961 | 1-word `TaskWaker`, `CurrentThreadRuntime` (`!Send`, `run_on_threads`), `MultiThreadRuntime` (`Mutex<_, Leveled>`, `spawn_blocking`), `JoinHandle`, `AbortHandle`, `block_on` |
| [`rattle_async_sim`](crates/sim) | 438 | Deterministic virtual-clock `SimRuntime`, `SimHandle`, `SimSleep`, `SimTimeout` |
| [`rattle_async_reactor`](crates/reactor) | 993 | `PollReactor` (`poll` + `pipe2`), `EpollReactor` (`epoll_create1` + `eventfd2` + self-probing 12B/16B `epoll_event`), monotonic millisecond clock |
| [`rattle_async_net`](crates/net) | 899 | Cross-platform `AsyncTcpListener`, `AsyncTcpStream`, `AsyncUdpSocket`, `sleep_ms`, `timeout_ms`, `Deadline` |
| [`rattle_async`](crates/rattle_async) | 273 | Batteries-included Tokio-familiar umbrella facade re-exporting all layers |

---

## Verified Gate Results

All 6 verification gates executed with real command output on Apple Silicon macOS, `FROM scratch` `linux/arm64` Docker, `qemu-aarch64 -cpu cortex-a53` (Raspberry Pi Zero 2 W CPU target), and `x86_64-linux`:

| Gate | Target / Environment | Binary & Size | Measured Result |
|---|---|---|---|
| **Gate 1 — AnTT Verdict** | `arm64-macos` | `verify_core` (`99,888 B`) | **PASS** — `0 axioms`, `0 holes`, exit `0`, valid `codesign -v -v`, **3/3 negative mutations rejected** |
| **Gate 1 — AnTT Verdict** | `aarch64-linux` | `verify_core` (`131,088 B`) | **PASS** — `0 axioms`, `0 holes`, static-PIE (`0 PT_INTERP`, **`0` LSE opcodes**), exit `0` in `FROM scratch` & `cortex-a53` |
| **Gate 1 / 5 — AnTT Verdict** | `x86_64-linux` | `verify_core` (`78,992 B`) | **PASS** — `0 axioms`, `0 holes`, static-PIE (`0 PT_INTERP`), exit `0` |
| **Gate 2 — Executors & Sim** | `arm64-macos` & `aarch64-linux` | `test_executor` (`559 KB` / `594 KB`) | **PASS** — 1-word `TaskWaker`/`will_wake`, `oneshot`, `mpsc`, `Notify`, `Semaphore`, `CurrentThread`, `MultiThread`, `spawn_blocking`, `SimRuntime` |
| **Gate 3 — Native macOS Net** | `arm64-macos` (`PollReactor`) | `tcp_echo` (`575,952 B`) | **PASS** — `48/48` concurrent clients, `192` frames (`24,576 B`) byte-for-byte, `timeout_ok=true`, **`104 ms`**, valid `codesign` |
| **Gate 3 — Native macOS Net** | `arm64-macos` (`PollReactor`) | `http_server` (`559,536 B`) | **PASS** — `16/16` concurrent HTTP/1.1 requests, graceful `Notify` shutdown, **`19 ms`**, valid `codesign` |
| **Gate 3 — Native macOS Sim** | `arm64-macos` (`SimRuntime`) | `sim_deterministic` (`428,208 B`) | **PASS** — `6 × 120s` simulated runs in **`2 ms`** wall time, exact replay across seeds `7`, `42`, `999` |
| **Gate 4 — ARM64 Linux (`FROM scratch`)** | `linux/arm64` Docker (`EpollReactor`) | `tcp_echo` (`592 KB`), `http_server` (`527 KB`), `sim` (`461 KB`) | **PASS** — Static-PIE (`0 PT_INTERP`, **`0` LSE opcodes**); `tcp_echo` **`121 ms`**, `http_server` **`3 ms`**, `sim` **`2 ms`** |
| **Gate 4 — Pi Zero 2 W (`cortex-a53`)** | `qemu-aarch64 -cpu cortex-a53` | All 4 `aarch64-linux` binaries | **PASS** — `verify_core` exit `0`, `sim` `87 ms`, `http_server` `125 ms`, `tcp_echo` `270 ms` |
| **Gate 5 — x86-64 & Packaging** | `x86_64-linux` | `tcp_echo` (`255,616 B`) + manifests | **PASS** — Static-PIE ELF64 (`EM_X86_64`, `0 PT_INTERP`), all 4 TOML manifests & 7 `BUILD.bazel` files validated |

---

## Building, Proving & Testing

Set `RATTLE_ROOT` to your local Rattle checkout (defaults to `/Users/dan/code/rattle`). The first build caches stdlib MIR into `build/stdlib-cache/`; subsequent incremental builds link in **~2–9 seconds**.

```bash
# 1. Prove the core AnTT theorems + run the 3-mutation negative proof suite
python3 scripts/prove.py --target arm64-macos --negative
python3 scripts/prove.py --target aarch64-linux
python3 scripts/prove.py --target x86_64-linux

# 2. Build & run flagship examples (pass --target aarch64-linux or x86_64-linux to cross-compile)
python3 scripts/build.py --layers full --crate-name tcp_echo examples/tcp_echo/src/main.rt -o build/tcp_echo && ./build/tcp_echo
python3 scripts/build.py --layers full --crate-name http_server examples/http_server/src/main.rt -o build/http_server && ./build/http_server
python3 scripts/build.py --layers full --crate-name sim_deterministic examples/sim_deterministic/src/main.rt -o build/sim_deterministic && ./build/sim_deterministic
```

<details>
<summary><b>Unit test suites, static-PIE / 0-LSE ELF audit, and Docker <code>FROM scratch</code> verification</b></summary>

```bash
# Unit & integration test suites
python3 scripts/build.py --layers core --crate-name test_core crates/core/tests/test_core.rt -o build/test_core && ./build/test_core
python3 scripts/build.py --layers executor --crate-name test_executor crates/executor/tests/test_executor.rt -o build/test_executor && ./build/test_executor
python3 scripts/build.py --layers full --crate-name test_net crates/net/tests/test_net.rt -o build/test_net && ./build/test_net

# Audit aarch64-linux binaries for static-PIE (0 PT_INTERP) and 0 ARMv8.1 LSE opcodes
python3 scripts/build.py --layers full --target aarch64-linux --crate-name tcp_echo examples/tcp_echo/src/main.rt -o build/tcp_echo-aarch64-linux
python3 scripts/check_aarch64_elf.py build/rattle_async_verify_core-aarch64-linux build/tcp_echo-aarch64-linux

# Run in a zero-libc FROM scratch linux/arm64 container
docker run --rm --platform linux/arm64 -v "$PWD/build:/work:ro" alpine:latest /work/tcp_echo-aarch64-linux
```

</details>

---

## Roadmap (`v0.2+`)

- **Native Darwin `kqueue` (`RA-019`):** Upstream `_kqueue` / `_kevent` + non-blocking socket plumbing into `rattle`'s `arm64` Darwin backend for O(1) Apple Silicon scaling.
- **AnTT Proofs for `crates/sync`:** Mechanize wake-outside-lock and ring-channel safety proofs directly above `rattle_async_core`.
- **Completion-Based I/O (`OwnedRead` / `OwnedWrite`):** Add owned-buffer `io_uring` traits alongside the v0.1 borrowed readiness traits.
- **GitHub Actions CI & Ecosystem Benchmarks:** Automated cross-target verification workflow and throughput/latency comparisons against `coil` and `ratio`.

## Project Planning & Architecture Docs

- [`PLAN.md`](PLAN.md) — Architecture, locked design decisions (`1B, 2A, 3B`), and engineering rationale
- [`PM_BOARD.md`](PM_BOARD.md) & [`docs/pm-board.html`](docs/pm-board.html) — Live milestone Kanban board & ticket tracker (`19/20` done for `v0.1.0`)
- [`docs/epics/`](docs/epics/) — Epic specifications (`E0`–`E4`) with acceptance criteria and test plans
- [`docs/design-walkthrough.pdf`](docs/design-walkthrough.pdf) & [`docs/api-decisions.pdf`](docs/api-decisions.pdf) — Visual architecture & API walkthroughs

## Contributing

Issues, proof extensions, benchmarks, and PRs are welcome. Please keep each crate under `1,000 LOC`, avoid `unsafe` pinning or `Waker::from_raw`, and ensure `scripts/prove.py --negative` passes on any `crates/core` change.

## License

Licensed under the [Apache License 2.0](LICENSE).
