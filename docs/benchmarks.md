# `rattle-async` Benchmarks & Ecosystem Comparison (`RA-024`, `RA-019`, `RA-029`)

All `rattle-async` measurements below come directly from running [`benches/async_bench/src/main.rt`](../benches/async_bench/src/main.rt) on real hardware with zero mocking.

> **Methodology note:** `benches/async_bench` runs both server and client tasks in-process using Rattle's fast dev (`--unproved`, no `-O3`) ARM64 backend on Apple Silicon (host macOS + Docker Desktop `linux/arm64` Linux 6.12.76 VM). HTTP/1.1 measurements use `Connection: close` (a fresh TCP 3-way handshake per request), not HTTP keep-alive pipelining.

---

## 1. `v0.3.0` Head-to-Head Reactor Comparison (`IoUring` vs `Epoll` vs `Kqueue` vs `Poll`)

With [`xymoxy/rattle#5`](https://github.com/xymoxy/rattle/pull/5) (`feat/linux-io-uring`) and [`xymoxy/rattle#4`](https://github.com/xymoxy/rattle/pull/4) (`feat/darwin-kqueue-nonblock`), `rattle-async v0.3.0` auto-selects:
- **`IoUringReactor`** on Linux 5.4+ with `io_uring` enabled (direct `IORING_OP_READ`/`WRITE`/`SEND`/`RECV`/`NOP` completions + multishot `IORING_POLL_ADD_MULTI` readiness + `IORING_OP_TIMEOUT`)
- **`EpollReactor`** on Linux under restricted seccomp or pre-PR compilers (12B/16B self-probing `EPOLLET`)
- **`KqueueReactor`** on upgraded Apple Silicon `arm64-macos`
- **`PollReactor`** portable fallback everywhere

### `aarch64-linux` Docker (`Linux 6.12.76`, `--security-opt seccomp=unconfined`, static-PIE, `0` LSE, 3-run clean idle series)

| Benchmark | Workload | `IoUringReactor` (default) | `EpollReactor` | `PollReactor` | Takeaway |
|---|---|---|---|---|---|
| **MPSC (1T `CurrentThread`)** | 50,000 msgs, cap 64 | **2,000,000 msg/s med** (`2.63M msg/s` best, `19–25 ms`) | — | — | Zero-syscall single-thread ring path |
| **MPSC (4T `MultiThread`)** | 40,000 msgs, 4 producers, cap 64 | **250,000 msg/s med** (`317k msg/s` best, `126–160 ms`) | — | — | Wake-outside-lock multi-producer queue |
| **`SimRuntime` Virtual Clock** | 500 actors spanning 1,000,000 ms (16.7 min) | **17 ms med / 14 ms best** (**58,823–71,428× speedup**, `107k polls/s`) | — | — | Deterministic seeded replay |
| **Loopback HTTP/1.1 (`Connection: close`)** | 32 clients × 4 reqs (`128` TCP+HTTP round-trips) | **8,533 req/s med** (`12,800 req/s` idle best / `21,333 req/s` peak) | **9,142 req/s med** (`14 ms`, `21,333 req/s` peak) | **10,666 req/s med** (`12 ms`) | `IoUringReactor` up to **1.4×** faster than `EpollReactor` on bursty HTTP (`10 ms` vs `14 ms`) |
| **Loopback TCP Echo (borrowed readiness)** | 64 concurrent clients × 8 × 1 KiB (`512 KiB`) | **6,649 KiB/s med** (`7,211 KiB/s` best, `71–77 ms`) | **11,130 KiB/s med** (`17,655 KiB/s` best, `29–46 ms`) | **15,515 KiB/s med** (`33 ms`) | `Epoll` still leads borrowed-readiness streaming echo (`epoll_ctl_add` runs directly from worker threads); `IoUring` unlocks true completion DMA via `OwnedRead`/`OwnedWrite` |

### Native `arm64-macos` (`KqueueReactor` vs `PollReactor`, Apple Silicon, dev build)

| Benchmark | Workload | `KqueueReactor` (default) | `PollReactor` (`new_multi_thread_poll`) | Takeaway |
|---|---|---|---|---|
| **MPSC (1T `CurrentThread`)** | 50,000 msgs, cap 64 | **2,500,000 msg/s** (`20 ms`) | — | Native Apple Silicon zero-syscall ring |
| **MPSC (4T `MultiThread`)** | 40,000 msgs, 4 producers, cap 64 | **330,578 msg/s** (`121 ms`) | — | 4-worker pool |
| **`SimRuntime` Virtual Clock** | 500 actors spanning 1,000,000 ms (16.7 min) | **13 ms wall** (**76,923× speedup**, `115,461 polls/s`) | — | Deterministic seeded replay |
| **Loopback TCP Echo** | 64 concurrent clients × 8 × 1 KiB (`512 KiB`) | **15,058 KiB/s** (`34 ms`) | **11,906 KiB/s** (`43 ms`) | **1.26× faster** on steady sockets |
| **Loopback HTTP/1.1 (`Connection: close`)** | 32 clients × 4 reqs (`128` TCP+HTTP round-trips) | **7,111 req/s** (`v0.2` 5-run med; `18 ms`) | **1,600 req/s** (`v0.2` 5-run med; `80 ms`) | **4.4× faster median** under socket churn |

### Reproducing Locally

```bash
# Native arm64-macos (KqueueReactor vs PollReactor)
python3 scripts/build.py --layers full --target arm64-macos benches/async_bench/src/main.rt -o build/async_bench-arm64-macos
./build/async_bench-arm64-macos

# Cross-compiled aarch64-linux (IoUringReactor vs EpollReactor vs PollReactor; static-PIE, 0 LSE)
python3 scripts/build.py --layers full --target aarch64-linux benches/async_bench/src/main.rt -o build/async_bench-aarch64-linux
docker run --rm --platform linux/arm64 --security-opt seccomp=unconfined -v "$PWD/build:/work:ro" alpine:3.21 /work/async_bench-aarch64-linux
```

---

## 2. Honest Comparison with Existing Rattle Async Runtimes

Numbers for peer runtimes are cited directly from their public GitHub READMEs (as of December 2026) — **hardware, optimization level (`-O3` vs dev), and workload shapes differ**, so treat this as a capability + order-of-magnitude map rather than an apples-to-apples shootout:

| Runtime | Repo | Reactor / OS Targets | C / FFI Axioms | Formal Proof Coverage | Deterministic Sim | Shared Core & `maraca.dev` | Published Benchmark / Notes |
|---|---|---|---|---|---|---|---|
| **`rattle-async` `v0.3.0`** | [`danieljohnmorris/rattle-async`](https://github.com/danieljohnmorris/rattle-async) | **`IoUring` + `Epoll` + `Kqueue` + `Poll`**; **`arm64-macos` + `aarch64-linux` (0 LSE) + `x86_64-linux`** | **Zero C, 0 FFI axioms** | **3 kernels (`core` + `sync` + `uring`): 0 axioms, 0 holes** + **9/9 negative mutation tests** | **Yes (`SimRuntime`)** | **Yes (`rattle_async_core`, 7/7 `v0.2.0` seeds `(verified)` on `maraca.dev`)** | `2.63M msg/s` MPSC (1T dev), `76,923×` sim speedup, `IoUring` HTTP up to `12.8k–21.3k req/s`, `Kqueue` 4.4× median HTTP win |
| **`coil`** | [`chalfel/coil`](https://github.com/chalfel/coil) | Thread-per-core `epoll` (`x86_64-linux` only; no standard `Waker`s) | Zero C | Memory-safety proofs (`bazel test`); no functional contracts yet | No | No (monolithic) | `1.75M req/s` (`18.3M` 16× pipelined) fixed-response HTTP keep-alive at **`-O3`** on 28-thread i7-14700F (`wrk -t8 -c256`) |
| **`ratio`** | [`xuckless/ratio`](https://github.com/xuckless/ratio) | `io_uring` C driver (`sys/uring.c`; Linux 6.10+, `x86_64-linux` runtime) | **Yes (`libratio_driver` C11 + FFI axioms)** | Proved lifecycle, op slab, steal math, and runtime over C driver axioms (Stages 1–4) | No | No (C driver standalone) | `4,996 MB/s` across 28 workers (`2,156 MB/s` 1 worker) on 64 conns × 16 KB TCP echo (`x86_64-linux`) |
| **`rokio`** | [`KiwiPopLLC/rokio`](https://github.com/KiwiPopLLC/rokio) | Scoped + `epoll` (`x86_64-linux` only) | Zero C | Unproved experimental build | No | No | No public throughput benchmark published |

### Key Takeaways
- If you want **peak `x86_64-linux` `-O3` HTTP keep-alive throughput** on a 28-core server with no `Waker` interop, `coil` is engineered strictly for that niche.
- If you want **multi-worker `x86_64-linux` `io_uring` throughput** and accept a C11 driver + FFI axioms, `ratio` is the reference design.
- If you want **pure-Rattle zero-C `io_uring` + `epoll` + `kqueue` + `poll` across `arm64-macos`, `aarch64-linux` (Pi Zero 2 W / `FROM scratch`, `0` LSE), and `x86_64-linux`**, **3 zero-axiom AnTT proof kernels (`core` + `sync` + `uring`, 9/9 negative mutation tests)**, **Tokio-familiar ergonomics (`Waker`, `Handle`, `OwnedRead`/`OwnedWrite`, `SimRuntime`)**, and **server-verified `maraca.dev` packages**, `rattle-async` fills that gap uniquely.
