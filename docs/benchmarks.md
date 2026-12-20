# `rattle-async` Benchmarks & Ecosystem Comparison (`RA-024`, `RA-019`, `RA-029`, `RA-040`)

All `rattle-async` measurements below come directly from running [`benches/async_bench/src/main.rt`](../benches/async_bench/src/main.rt) on real hardware with zero mocking.

> **Methodology note:** `benches/async_bench` runs both server and client tasks in-process across **both dev (`--unproved`) and `-O3` (`--o3`)** ARM64 builds on Apple Silicon (host macOS + Docker Desktop `linux/arm64` Linux 6.12.76 VM). HTTP/1.1 measurements use `Connection: close` (a fresh TCP 3-way handshake per request), not HTTP keep-alive pipelining. Every `aarch64-linux` binary (both dev and `-O3`) is audited for `0` ARMv8.1 LSE opcodes (`scripts/check_aarch64_elf.py`).

---

## 1. `v0.4.0` Dev vs `-O3` Benchmarks Across All Execution Modes

### Native Apple Silicon `arm64-macos` (`KqueueReactor`, `ThreadPerCore+Kqueue`, `PollReactor`)

| Benchmark | Workload | Dev (`--unproved`) | `-O3` (`--o3`) | Takeaway |
|---|---|---|---|---|
| **MPSC (1T `CurrentThread`)** | 50,000 msgs, cap 64 | `2.38M–2.63M msg/s` (`19–21 ms`) | **`10.0M–12.5M msg/s`** (`4–5 ms`) | **4.75× `-O3` speedup** on zero-syscall ring |
| **MPSC (4T `MultiThread` LIFO+HalfSteal)** | 40,000 msgs, 4 producers | **`740,740 msg/s`** idle (`54 ms`; `127k–144k` contended) | `114,285 msg/s` (`350 ms`) | **2.24× faster idle 4T** vs `v0.3.0` (`330k`) via LIFO slot + half-steal |
| **`SimRuntime` Virtual Clock** | 500 actors spanning `1,000,000 ms` (16.7 min) | `11 ms` (`90,909×`, `136k polls/s`) | **`4 ms` (`250,000×`, `375,250 polls/s`)** | **2.75× `-O3` speedup**, zero wall sleeps |
| **`SimCluster` Multi-Host Fault Net** | 200 virtual TCP RPCs, 2–8 ms jitter, 10% drops (`42` drops) | `3 ms` (`66,666 RPC/s`) | **`1–2 ms` (`100k–200k RPC/s`)** | Bit-for-bit identical `trace_hash` across dev, `-O3`, macOS & Linux |
| **TCP Echo (`KqueueReactor` 4T)** | 64 conns × 8 × 1 KiB (`512 KiB`) | `36,571 KiB/s` idle (`14 ms`) | `17,066 KiB/s` (`30 ms`) | **2.43× faster** than `v0.3.0` (`15,058 KiB/s`) |
| **TCP Echo (`ThreadPerCore+Kqueue` 4 cores)** | 64 conns × 8 × 1 KiB (`512 KiB`) | **`56,888 KiB/s`** peak (`9 ms`, `39.4k` typ) | **`19,692 KiB/s`** (`26 ms`) | **Zero cross-core locks**, up to **6.7×** faster than shared-pool under contention |
| **HTTP/1.1 (`KqueueReactor`, `Connection: close`)** | 32 clients × 4 reqs (`128` TCP+HTTP) | **`16,000–18,285 req/s`** (`7–8 ms`) | **`12,800 req/s`** (`10 ms`) | **3.9× faster** than `PollReactor` (`3,282 req/s` at `-O3`) |
| **1,000-Conn Concurrent TCP Stress** | 1,000 concurrent loopback conns (`test_six_modes`) | **`161 ms` (`1000/1000`, `srv=true`)** | — | Zero leaks, O(1) `KqueueReactor` fd dispatch |

### Cross-Compiled `aarch64-linux` Docker (`Linux 6.12.76`, `--security-opt seccomp=unconfined`, Static-PIE, `0` LSE)

| Benchmark | Workload | Dev (`--unproved`) | `-O3` (`--o3`) | Takeaway |
|---|---|---|---|---|
| **MPSC (1T `CurrentThread`)** | 50,000 msgs, cap 64 | `1.79M msg/s` (`28 ms`) | **`4.55M msg/s`** (`11 ms`) | **2.54× `-O3` speedup** inside Linux arm64 VM |
| **MPSC (4T `MultiThread` LIFO+HalfSteal)** | 40,000 msgs, 4 producers | `194k–265k msg/s` (`151–206 ms`) | **`283,687–360,360 msg/s`** (`111–141 ms`) | **1.4× `-O3` speedup** across 4 workers |
| **`SimRuntime` Virtual Clock** | 500 actors spanning `1,000,000 ms` (16.7 min) | `11 ms` (`90,909×`, `136k polls/s`) | **`5 ms` (`200,000×`, `300,200 polls/s`)** | Deterministic seeded replay |
| **`SimCluster` Multi-Host Fault Net** | 200 virtual TCP RPCs, 2–8 ms jitter, 10% drops (`42` drops) | `4 ms` (`50,000 RPC/s`) | **`2 ms` (`100,000 RPC/s`)** | Same `trace_hash=5755388336582966280` as macOS |
| **TCP Echo (`IoUringReactor` O(1) fd table)** | 64 conns × 8 × 1 KiB (`512 KiB`) | **`13,473 KiB/s`** (`38 ms`) | **`14,628 KiB/s`** (`35 ms`) | **2.2× faster than `v0.3.0`** (`6,649 KiB/s`), beats `EpollReactor` (`5,446–8,827 KiB/s`) |
| **TCP Echo (`ThreadPerCore+SO_REUSEPORT` 4 cores)** | 64 conns × 8 × 1 KiB (`512 KiB`) | **`9,481 KiB/s`** (`54 ms`) | **`8,677 KiB/s`** (`59 ms`) | Kernel `SO_REUSEPORT` load-balancing across 4 lock-free cores (**1.6×** over `EpollReactor` at `-O3`) |
| **TCP Echo (`EpollReactor` O(1) fd table)** | 64 conns × 8 × 1 KiB (`512 KiB`) | `8,827 KiB/s` (`58 ms`) | `5,446 KiB/s` (`94 ms`) | O(1) fd-indexed slot table |
| **HTTP/1.1 (`IoUring` / `Epoll` / `Poll`)** | 32 clients × 4 reqs (`128` TCP+HTTP) | `9,846` / `14,222` / `12,800 req/s` | `8,000` / `5,120` / **`21,333 req/s`** | `IoUring` leads `Epoll` (`8,000` vs `5,120 req/s`) at `-O3` |
| **1,000-Conn Concurrent TCP Stress** | 1,000 concurrent loopback conns (`test_six_modes`) | **`112 ms` (`1000/1000`, `srv=true`)** | — | Zero leaks, static-PIE `0` LSE |

### Reproducing Locally

```bash
# Native arm64-macos (dev and -O3)
python3 scripts/build.py --layers uring --target arm64-macos benches/async_bench/src/main.rt -o build/async_bench-dev-arm64-macos
python3 scripts/build.py --layers uring --target arm64-macos --o3 benches/async_bench/src/main.rt -o build/async_bench-o3-arm64-macos
./build/async_bench-o3-arm64-macos

# Cross-compiled aarch64-linux (dev and -O3; static-PIE, 0 LSE)
python3 scripts/build.py --layers uring --target aarch64-linux --o3 benches/async_bench/src/main.rt -o build/async_bench-o3-aarch64-linux
python3 scripts/check_aarch64_elf.py build/async_bench-o3-aarch64-linux
docker run --rm --platform linux/arm64 --security-opt seccomp=unconfined -v "$PWD/build:/work:ro" alpine:3.21 /work/async_bench-o3-aarch64-linux
```

---

## 2. Honest Comparison with Existing Rattle Async Runtimes

Numbers for peer runtimes are cited directly from their public GitHub READMEs (as of December 2026) — **hardware, optimization level (`-O3` vs dev), and workload shapes differ**, so treat this as a capability + order-of-magnitude map rather than an apples-to-apples shootout:

| Runtime | Repo | Modes & OS Targets | C / FFI Axioms | Formal Proof Coverage | Deterministic Sim & Telemetry | Package Registries | Published Benchmark / Notes |
|---|---|---|---|---|---|---|---|
| **`rattle-async` `v0.4.0`** | [`danieljohnmorris/rattle-async`](https://github.com/danieljohnmorris/rattle-async) | **6 modes** (`CurrentThread`, `LocalSet`, `MultiThread` LIFO+half-steal, `ThreadPerCore` `SO_REUSEPORT`, `IoUring`, `SimCluster`); **`arm64-macos` + `aarch64-linux` (0 LSE) + `x86_64-linux`** | **Zero C, 0 FFI axioms** | **6 `#![total]` AnTT kernels (`18/18` verdicts, `0 axioms`, `0 holes`) + `18/18` negative mutations** | **Yes (`SimRuntime` + `SimCluster` fault lab + built-in `RuntimeMetrics` & `TaskDump`)** | **12/12 `v0.4.0` seeds `VERIFIED: yes` on `maraca.dev`** + `rattlebell` + `snekpm` + `shed` + Bazel | **`12.5M msg/s`** MPSC 1T `-O3`, **`250,000×`** `SimRuntime`, **`200k RPC/s`** `SimCluster`, **`56.9 MiB/s`** `ThreadPerCore+Kqueue`, `1,000` TCP conns in `112 ms` Linux / `161 ms` macOS |
| **`coil`** | [`chalfel/coil`](https://github.com/chalfel/coil) | Thread-per-core `epoll` (`x86_64-linux` only; no standard `Waker`s) | Zero C | Memory-safety proofs (`bazel test`); no functional contracts yet | No | Monolithic Bazel repo | `1.75M req/s` (`18.3M` 16× pipelined) fixed-response HTTP keep-alive at **`-O3`** on 28-thread i7-14700F (`wrk -t8 -c256`) |
| **`ratio`** | [`xuckless/ratio`](https://github.com/xuckless/ratio) | `io_uring` C driver (`sys/uring.c`; Linux 6.10+, `x86_64-linux` runtime) | **Yes (`libratio_driver` C11 + FFI axioms)** | Proved lifecycle, op slab, steal math, and runtime over C driver axioms (Stages 1–4) | No | Standalone C+Rattle repo | `4,996 MB/s` across 28 workers (`2,156 MB/s` 1 worker) on 64 conns × 16 KB TCP echo (`x86_64-linux`) |
| **`rokio`** | [`KiwiPopLLC/rokio`](https://github.com/KiwiPopLLC/rokio) | Scoped + `epoll` (`x86_64-linux` only) | Zero C | Unproved experimental build | No | Standalone repo | No public throughput benchmark published |
