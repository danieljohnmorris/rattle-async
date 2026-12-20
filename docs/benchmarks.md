# `rattle-async` Benchmarks & Ecosystem Comparison (`RA-024`)

All `rattle-async` measurements below come directly from running [`benches/async_bench/src/main.rt`](../benches/async_bench/src/main.rt) on real hardware with zero mocking.

> **Methodology note:** `benches/async_bench` runs both server and client tasks in-process using Rattle's fast dev (`--unproved`, no `-O3`) ARM64 backend on Apple Silicon (host macOS + Docker Desktop `linux/arm64` VM). HTTP/1.1 measurements use `Connection: close` (a fresh TCP 3-way handshake per request), not HTTP keep-alive pipelining.

---

## 1. Measured Results (`v0.1.0` — `PollReactor` vs `EpollReactor`)

| Benchmark | Workload | `arm64-macos` (`PollReactor`, native) | `aarch64-linux` (`EpollReactor`, Docker VM) |
|---|---|---|---|
| **MPSC (1T `CurrentThread`)** | 50,000 msgs, cap 64 | **1,388,888 msg/s** (`36 ms`) | **393,700 msg/s** (`127 ms`) |
| **MPSC (4T `MultiThread`)** | 40,000 msgs, 4 producers, cap 64 | **65,040 msg/s** (`615 ms`) | **303,030 msg/s** (`132 ms`) |
| **`SimRuntime` Virtual Clock** | 500 actors spanning 1,000,000 ms (16.7 min) | **49 ms wall** (**20,408× speedup**, `30,632 polls/s`) | **150 ms wall** (**6,666× speedup**, `10,006 polls/s`) |
| **Loopback TCP Echo** | 64 concurrent clients × 8 × 1 KiB (`512 KiB`) | **6,168 KiB/s** (`83 ms`, `6,168 frames/s`) | **4,266 KiB/s** (`120 ms`, `4,266 frames/s`) |
| **Loopback HTTP/1.1 (`Connection: close`)** | 32 concurrent clients × 4 reqs (`128` full TCP+HTTP round-trips) | **4,571 req/s** (`28 ms`) | **10,666 req/s** (`12 ms`) |

*See `v0.2.0` update below for native Apple Silicon `KqueueReactor` vs `PollReactor` head-to-head numbers (`RA-019`).*

### Reproducing Locally

```bash
# Native arm64-macos
python3 scripts/build.py --layers full --target arm64-macos --crate-name async_bench benches/async_bench/src/main.rt -o build/async_bench-arm64-macos
./build/async_bench-arm64-macos

# Cross-compiled aarch64-linux (static-PIE, 0 LSE) in linux/arm64 Docker
python3 scripts/build.py --layers full --target aarch64-linux --crate-name async_bench benches/async_bench/src/main.rt -o build/async_bench-aarch64-linux
docker run --rm --platform linux/arm64 -v "$PWD/build:/work:ro" alpine:latest /work/async_bench-aarch64-linux
```

---

## 2. Honest Comparison with Existing Rattle Async Runtimes

Different runtimes optimize for very different parts of the design space. Numbers for peer runtimes are cited directly from their public GitHub READMEs (as of December 2026) — **hardware, optimization level (`-O3` vs dev), and workload shapes differ**, so treat this as a capability + order-of-magnitude map rather than an apples-to-apples shootout:

| Runtime | Repo | Reactor / OS Targets | C / FFI Axioms | Formal Proof Coverage | Deterministic Sim | Shared Core Crate | Published Benchmark / Notes |
|---|---|---|---|---|---|---|---|
| **`rattle-async`** | [`danieljohnmorris/rattle-async`](https://github.com/danieljohnmorris/rattle-async) | `Poll` + `Epoll` (+ `Kqueue` in v0.2); **`arm64-macos` + `aarch64-linux` (0 LSE) + `x86_64-linux`** | **Zero C, 0 FFI axioms** | `rattle_async_core` (v0.1) + `rattle_async_sync` (v0.2): **0 axioms, 0 holes** + negative mutation tests | **Yes (`SimRuntime`)** | **Yes (`rattle_async_core`, 912 LOC)** | `1.39M msg/s` MPSC (1T dev), `10.7k req/s` `Connection: close` HTTP (Epoll dev), `20,408×` sim speedup |
| **`coil`** | [`chalfel/coil`](https://github.com/chalfel/coil) | Thread-per-core `epoll` (`x86_64-linux` only; no standard `Waker`s) | Zero C | Memory-safety proofs (`bazel test`); no functional contracts yet | No | No (monolithic) | `1.75M req/s` (`18.3M` 16× pipelined) fixed-response HTTP keep-alive at **`-O3`** on 28-thread i7-14700F (`wrk -t8 -c256`) |
| **`ratio`** | [`xuckless/ratio`](https://github.com/xuckless/ratio) | `io_uring` C driver (`sys/uring.c`; Linux 6.10+, `x86_64-linux` runtime) | **Yes (`libratio_driver` C11 + FFI axioms)** | Proved lifecycle, op slab, steal math, and runtime over C driver axioms (Stages 1–4) | No | No (C driver standalone) | `4,996 MB/s` across 28 workers (`2,156 MB/s` 1 worker) on 64 conns × 16 KB TCP echo (`x86_64-linux`) |
| **`rokio`** | [`KiwiPopLLC/rokio`](https://github.com/KiwiPopLLC/rokio) | Scoped + `epoll` (`x86_64-linux` only) | Zero C | Unproved experimental build | No | No | No public throughput benchmark published |

### Key Takeaways
- If you want **peak `x86_64-linux` `-O3` HTTP keep-alive throughput** on a 28-core server with no `Waker` interop, `coil` is engineered strictly for that niche.
- If you want **Linux 6.10+ `io_uring` completion-based throughput** and accept a C11 driver + FFI axioms, `ratio` is the reference design.
- If you want **pure-Rattle zero-C portability across `arm64-macos`, `aarch64-linux` (Pi Zero 2 W / `FROM scratch`), and `x86_64-linux`**, **zero-axiom AnTT proofs with negative tests**, **Tokio-familiar ergonomics (`Waker`, `Handle`, `MultiThread`, `CurrentThread`)**, **deterministic `SimRuntime` testing**, and a **shared zero-OS-dep `rattle_async_core` traits crate**, `rattle-async` fills that gap uniquely.
