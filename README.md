# rattle-async

**A layered, AnTT-verified, pure-Rattle, zero-C-dependency async runtime and core for [Rattle](https://github.com/anthropics/rattle) — supporting `arm64-macos`, `aarch64-linux`, and `x86_64-linux`.**

[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Release](https://img.shields.io/badge/release-v0.1.0-teal.svg)](https://github.com/danieljohnmorris/rattle-async/releases/tag/v0.1.0)

---

## Highlights

- **Formally Verified Async Core (`0 axioms`, `0 holes`):** `rattle_async_core` proves its 6-state task lifecycle (single-poller exclusivity, no lost wakeups, terminal finality, safe cancellation), bounded FIFO ring buffer math, and timer wheel / deadline arithmetic in AnTT across `arm64-macos`, `aarch64-linux`, and `x86_64-linux` — backed by automated negative mutation proof tests.
- **Zero `unsafe` Pinning & Zero `Waker::from_raw`:** Uses Rattle's native `pin` fields (`Stage<F, T>`, `Either`, `Join`, `Race`, `Fuse`, `YieldNow`) and 1-word inline `core::task::Task` wakers (`Arc<TaskWake>`, zero extra heap allocation on clone, exact `will_wake()` via `Task::id()`).
- **Tokio-Familiar Ergonomics Without TLS Prover Walls:** Primary verified API passes explicit `Handle` / `LocalRuntimeHandle` / `SimHandle` capabilities, paired with zero-TLS convenience sugar (`rattle_async::block_on(fut)`, `Runtime::new_current_thread()`, `Runtime::new_multi_thread(n)`, `spawn_blocking`, `AbortHandle`).
- **Deterministic Virtual-Clock `SimRuntime`:** Seeded scheduler + monotonic virtual clock runs simulated minutes of timers, races, channels, and cancellations in milliseconds of wall time with bit-for-bit replay determinism.
- **True 3-Target Cross-Platform I/O (Zero C, Zero Compiler Edits):**
  - **`arm64-macos`:** Portable `PollReactor` (`poll` + `pipe2` self-pipe) + non-blocking IPv4 TCP/UDP, natively compiled & ad-hoc `codesign`-verified.
  - **`aarch64-linux`:** Edge-triggered `EpollReactor` (`epoll_create1` + `eventfd2` + self-probing 12B/16B `epoll_event` ABI) emitted as static-PIE ELF64 (`0 PT_INTERP`, `0` ARMv8.1 LSE opcodes — Raspberry Pi Zero 2 W / Cortex-A53 safe).
  - **`x86_64-linux`:** Clean static-PIE ELF64 emission for both AnTT-proved core and full async network binaries.

---

## Quickstart

```rattle
use rattle_async::io::{read_exact, write_all};
use rattle_async::net::SocketAddrV4;
use rattle_async::Runtime;

#[partial]
#[unconfined]
fn main() -> u8 {
    // 1. Zero-TLS one-liner for scripts/tests:
    let sum = rattle_async::block_on(async {
        let (a, b) = rattle_async::join!(async { 20u32 }, async { 22u32 });
        a + b
    });

    // 2. Multi-threaded runtime with explicit `Handle` capability (no hidden TLS):
    let Ok(rt) = Runtime::new_multi_thread(4) else { return 1; };
    let ok = rt.block_on_with(|h| async move {
        let Ok(listener) = h.tcp_bind(SocketAddrV4::localhost(0)) else { return false; };
        let Ok(addr) = listener.local_addr() else { return false; };

        let srv = h.spawn(async move {
            let Ok((mut conn, _)) = listener.accept().await else { return false; };
            let mut buf = [0u8; 5];
            read_exact(&pin mut conn, &mut buf).await.is_ok()
                && write_all(&pin mut conn, &buf).await.is_ok()
        });

        let Ok(mut client) = h.tcp_connect(addr).await else { return false; };
        let _ = write_all(&pin mut client, b"hello").await;
        let mut reply = [0u8; 5];
        let _ = read_exact(&pin mut client, &mut reply).await;
        srv.await == Ok(true) && reply.as_slice() == b"hello"
    });

    if sum == 42 && ok { 0 } else { 1 }
}
```

### Deterministic Virtual-Clock Testing (`SimRuntime`)

```rattle
use rattle_async::sim::{SimElapsed, SimRuntime};

let sim = SimRuntime::new(42);
let timed_out = sim.block_on_with(|h| async move {
    // Simulates a 5-second timeout against a 25-second sleep in <1 ms wall time:
    h.timeout_ms(5_000, h.sleep_ms(25_000)).await == Err(SimElapsed)
});
assert!(timed_out && sim.now_ms() == 5_000);
```

---

## Workspace Architecture (`<= 1,000 LOC` per crate)

Both the batteries-included umbrella (`rattle_async`) and the standalone zero-OS-dep verified core (`rattle_async_core`) are packaged for Bazel (`MODULE.bazel` + `BUILD.bazel`), `shed` (`Rattle.toml`), and `maraca.dev` (`maraca.toml`).

| Crate | Path | LOC | Responsibility |
|---|---|---|---|
| `rattle_async_core` | [`crates/core`](crates/core) | 912 | AnTT-verified 6-state lifecycle, ring & timer wheel math, zero-`unsafe` native-`pin` combinators (`Stage`, `Either`, `Join`, `Race`, `Fuse`, `YieldNow`), `AsyncRead`/`AsyncWrite`/`Stream`/`Spawner`/`TimerDriver`/`ReactorDriver` |
| `rattle_async_sync` | [`crates/sync`](crates/sync) | 614 | `oneshot`, bounded `mpsc` (backed by proved `RingState`), `Notify`, `Semaphore` — strict wake-outside-lock leveled mutexes |
| `rattle_async_executor` | [`crates/executor`](crates/executor) | 961 | 1-word `TaskWaker` (`core::task::Task`), `CurrentThreadRuntime` (`!Send`, `run_on_threads`), `MultiThreadRuntime` (`Mutex<Q, Leveled>`, `spawn_blocking`), `JoinHandle`, `AbortHandle` |
| `rattle_async_sim` | [`crates/sim`](crates/sim) | 438 | `SimRuntime` monotonic virtual clock + seeded deterministic PRNG scheduler |
| `rattle_async_reactor` | [`crates/reactor`](crates/reactor) | 993 | `PollReactor` (`poll` + `pipe2`), `EpollReactor` (`epoll_create1` + `eventfd2` + self-probing 12B/16B `epoll_event`), monotonic clock |
| `rattle_async_net` | [`crates/net`](crates/net) | 899 | Cross-platform `AsyncTcpListener`, `AsyncTcpStream`, `AsyncUdpSocket`, `sleep_ms`, `timeout_ms`, `Deadline` |
| `rattle_async` | [`crates/rattle_async`](crates/rattle_async) | 273 | Tokio-familiar umbrella facade (`Runtime`, `LocalRuntime`, `Handle`, `block_on`, `task`, `time`, `sync`, `net`, `io`, `sim`, `join!`, `select!`) |

---

## Verified Gate Results (`v0.1.0`)

All 6 verification gates executed with real command output on Apple Silicon macOS + `linux/arm64` Docker (`FROM scratch` & `qemu-aarch64 -cpu cortex-a53`) + `x86_64-linux` ELF emission:

| Gate | Target / Environment | Artifact / Suite | Measured Result |
|---|---|---|---|
| **Gate 1 (AnTT Core Verdict)** | `arm64-macos` | `rattle_async_verify_core` (`99,888 B`) | **PASS** — `0 axioms`, `0 holes`, exit `0`, valid `codesign -v -v`, **3/3 negative invariant mutations rejected** (zero binary emitted) |
| **Gate 1 (AnTT Core Verdict)** | `aarch64-linux` | `rattle_async_verify_core` (`131,088 B`) | **PASS** — `0 axioms`, `0 holes`, static-PIE (`0 PT_INTERP`, `0` LSE opcodes), exit `0` in `FROM scratch` Docker & `qemu-aarch64 -cpu cortex-a53` |
| **Gate 1 / 5 (AnTT Core Verdict)** | `x86_64-linux` | `rattle_async_verify_core` (`78,992 B`) | **PASS** — `0 axioms`, `0 holes`, static-PIE (`0 PT_INTERP`), exit `0` |
| **Gate 2 (Executors & Sim)** | `arm64-macos` & `aarch64-linux` | `test_executor` (`559,536 B` / `593,768 B`) | **PASS** — 1-word `TaskWaker`/`will_wake`, `oneshot`, `mpsc`, `Notify`, `Semaphore`, `CurrentThread`, `MultiThread`, `spawn_blocking`, `SimRuntime` |
| **Gate 3 (Native `arm64-macos`)** | `arm64-macos` (`PollReactor`) | `examples/tcp_echo` (`575,952 B`) | **PASS** — 48/48 concurrent clients, 192 frames (`24,576 B`) byte-for-byte, `timeout_ok=true`, `104ms`, valid `codesign -v -v` |
| **Gate 3 (Native `arm64-macos`)** | `arm64-macos` (`PollReactor`) | `examples/http_server` (`559,536 B`) | **PASS** — 16/16 concurrent HTTP/1.1 requests (`/health`, `POST /echo`, `404`), graceful `Notify` shutdown, `19ms`, valid `codesign -v -v` |
| **Gate 3 (Native `arm64-macos`)** | `arm64-macos` (`SimRuntime`) | `examples/sim_deterministic` (`428,208 B`) | **PASS** — 6 × 120s simulated workloads in `2ms` wall time, exact replay match across seeds `7`, `42`, `999` |
| **Gate 4 (`aarch64-linux` + Pi Zero 2 W)** | `FROM scratch` `linux/arm64` Docker (`EpollReactor`) | `tcp_echo` (`592,120 B`), `http_server` (`526,584 B`), `sim_deterministic` (`460,648 B`) | **PASS** — Static-PIE (`0 PT_INTERP`, `0` LSE opcodes); `tcp_echo` `121ms`, `http_server` `3ms`, `sim_deterministic` `2ms` |
| **Gate 4 (Cortex-A53 Emulation)** | `qemu-aarch64 -cpu cortex-a53` (`EpollReactor`) | All 4 `aarch64-linux` binaries | **PASS** — `verify_core` exit `0`, `sim_deterministic` `87ms`, `http_server` `125ms`, `tcp_echo` `270ms` |
| **Gate 5 (`x86_64-linux` + Packaging)** | `x86_64-linux` | `tcp_echo` (`255,616 B`), `Rattle.toml`, `maraca.toml`, `BUILD.bazel` | **PASS** — Clean static-PIE ELF64 (`EM_X86_64`, `0 PT_INTERP`) + all 4 manifests & 7 `BUILD.bazel` files validated |

---

## Building, Proving & Testing

```bash
# 1. Run Gate 1 formal AnTT proofs + negative mutation tests (arm64-macos, aarch64-linux, x86_64-linux)
python3 scripts/prove.py --target arm64-macos --negative
python3 scripts/prove.py --target aarch64-linux
python3 scripts/prove.py --target x86_64-linux

# 2. Run unit & integration test suites
python3 scripts/build.py --layers core --crate-name test_core crates/core/tests/test_core.rt -o build/test_core && ./build/test_core
python3 scripts/build.py --layers executor --crate-name test_executor crates/executor/tests/test_executor.rt -o build/test_executor && ./build/test_executor
python3 scripts/build.py --layers full --crate-name test_net crates/net/tests/test_net.rt -o build/test_net && ./build/test_net

# 3. Build & run flagship examples (defaults to arm64-macos; pass --target aarch64-linux or x86_64-linux to cross-compile)
python3 scripts/build.py --layers full --crate-name tcp_echo examples/tcp_echo/src/main.rt -o build/tcp_echo && ./build/tcp_echo
python3 scripts/build.py --layers full --crate-name http_server examples/http_server/src/main.rt -o build/http_server && ./build/http_server
python3 scripts/build.py --layers full --crate-name sim_deterministic examples/sim_deterministic/src/main.rt -o build/sim_deterministic && ./build/sim_deterministic

# 4. Verify static-PIE ELF64 + zero ARMv8.1 LSE opcodes on aarch64-linux outputs
python3 scripts/check_aarch64_elf.py build/rattle_async_verify_core-aarch64-linux build/tcp_echo-aarch64-linux
```

## Planning & Architecture Docs

- [`PLAN.md`](PLAN.md) — Architecture, locked design decisions (`1B, 2A, 3B`), and rationale
- [`PM_BOARD.md`](PM_BOARD.md) & [`docs/pm-board.html`](docs/pm-board.html) — Milestone Kanban board & ticket tracker
- [`docs/epics/`](docs/epics/) — Epic specs (`E0`–`E4`) with acceptance criteria and test plans
- [`docs/design-walkthrough.pdf`](docs/design-walkthrough.pdf) & [`docs/api-decisions.pdf`](docs/api-decisions.pdf) — Visual architecture & API walkthroughs

## License

Apache-2.0 — see [`LICENSE`](LICENSE).
