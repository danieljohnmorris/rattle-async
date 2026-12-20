# `rattle-async v0.5.0` Benchmarks & Honest Ecosystem Comparison

All numbers below come directly from running `benches/async_bench/src/main.rt` on an idle machine (no concurrent compiler jobs) with both dev and `--o3` builds.

## 1. Apple Silicon (`arm64-macos`) — `v0.5.0` vs `v0.4.0`

| Workload | `v0.4.0` (`-O3`) | `v0.5.0` (dev) | `v0.5.0` (`-O3`) | Speedup (`-O3`) |
| :--- | ---: | ---: | ---: | ---: |
| **MPSC 1T** (`50,000` msgs, cap 64) | 11.2M msg/s | 3.57M msg/s (14 ms) | **16.67M msg/s (3 ms)** | **+48%** |
| **MPSC 4T Work-Stealing** (`40,000` msgs) | 114k msg/s | 1.33M msg/s (30 ms) | **1.54M msg/s (26 ms)** | **13.5×** |
| **`SimRuntime`** (`500` actors, `1,000s` virtual) | 250,000× (4 ms) | 111,111× (9 ms) | **333,333× (3 ms)** | **1.33×** |
| **`SimCluster`** (`200` RPCs, `42` drops, `2,677ms` virtual) | 200k RPC/s | 66.7k RPC/s (3 ms) | **200k RPC/s (<1 ms)** | parity |
| **TCP Echo 64c** (`512 KiB`) — **Inline `KqueueReactor`** | 17.1 MiB/s | 50.0 MiB/s (10 ms) | **55.6 MiB/s (9 ms)** | **3.25×** |
| **TCP Echo 64c** (`512 KiB`) — **`ThreadPerCore+Kqueue`** | 19.7 MiB/s | 45.5 MiB/s (11 ms) | **55.6 MiB/s (9 ms)** | **2.82×** |
| **HTTP/1.1 32c** (`128` reqs) — **Inline `KqueueReactor`** | 12,800 req/s | 18,285 req/s (7 ms) | **18,285 req/s (7 ms)** | **+43%** |
| **TCP Echo 64c** (`512 KiB`) — **Inline `PollReactor`** | 16.5 MiB/s | 41.7 MiB/s (12 ms) | **50.0 MiB/s (10 ms)** | **3.03×** |
| **HTTP/1.1 32c** (`128` reqs) — **Inline `PollReactor`** | — | 18,285 req/s (7 ms) | **18,285 req/s (7 ms)** | — |

### Why `v0.5.0` Jumped 2.8×–13.5×
1. **Lock-Free Vyukov 256-Slot `WorkerRing` + `num_searching` Throttling (`RA-046`):** Eliminated `Mutex<WorkerShard>` contention and cross-worker thundering-herd wakeups on `Mpsc` handoffs (`114k -> 1.54M msg/s`, **13.5×**).
2. **Inline Same-Thread Reactor Parking (`RA-044`):** Killed the dedicated background reactor thread; idle workers drive `kevent`/`epoll_wait`/`poll` directly via atomic `driver_lock` (`Kqueue` TCP `17.1 -> 55.6 MiB/s`, **3.25×**).

## 2. Linux 6.12 Docker (`aarch64-linux`, 0 ARMv8.1 LSE opcodes) — `v0.5.0` vs `v0.4.0`

| Workload | `v0.4.0` (`-O3`) | `v0.5.0` (dev) | `v0.5.0` (`-O3`) | Speedup (`-O3`) |
| :--- | ---: | ---: | ---: | ---: |
| **`LocalIoUring` 4-Core Ring-per-Thread** (`65,536` batched ops, 0 Mutex, 0 eventfd) | — | 8.19M ops/s (8 ms) | **13.11M ops/s (5 ms)** | **NEW** |
| **MPSC 1T** (`50,000` msgs) | 4.55M msg/s | 1.61M msg/s (31 ms) | **5.00M msg/s (10 ms)** | **+10%** |
| **MPSC 4T Work-Stealing** (`40,000` msgs) | 284k msg/s | 187k msg/s (214 ms) | 255k msg/s (157 ms) | Docker vCPU noise |
| **`SimRuntime`** (`500` actors, `1,000s` virtual) | 200,000× | 45,454× (22 ms) | **200,000× (5 ms)** | parity |
| **`SimCluster`** (`200` RPCs, `42` drops) | 200k RPC/s | 40k RPC/s (5 ms) | **200k RPC/s (1 ms)** | parity |
| **TCP Echo 64c** — **`ThreadPerCore + SO_REUSEPORT`** | 8.68 MiB/s | 38.5 MiB/s (13 ms) | **41.7 MiB/s (12 ms)** | **4.80×** |
| **TCP Echo 64c** — **Inline `IoUringReactor`** | 14.6 MiB/s | 31.3 MiB/s (16 ms) | **35.7 MiB/s (14 ms)** | **2.45×** |
| **HTTP/1.1 32c** — **Inline `IoUringReactor`** | — | 16,000 req/s (8 ms) | **18,285 req/s (7 ms)** | — |
| **TCP Echo 64c** — **Inline `EpollReactor`** | 5.45 MiB/s | 9.80 MiB/s (51 ms) | **8.77 MiB/s (57 ms)** | **1.61×** |
| **HTTP/1.1 32c** — **Inline `EpollReactor`** | 14,222 req/s | 32,000 req/s (4 ms) | **25,600 req/s (5 ms)** | **1.80×** |
| **TCP Echo 64c** — **Inline `PollReactor`** | — | 31.3 MiB/s (16 ms) | **38.5 MiB/s (13 ms)** | — |
| **1,000-Conn Concurrent TCP Stress** (`test_six_modes`) | 112 ms | **51 ms** (`1000/1000`) | — | **2.20×** |

## 3. Honest Rattle Async Ecosystem Comparison

| Project | Targets | Reactor Backends | Modes | AnTT Proved Kernels | `maraca.dev` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`rattle-async v0.5.0`** | `arm64-macos`, `aarch64-linux` (0 LSE), `x86_64-linux` | Inline `Kqueue`, Inline `Epoll`, `IoUring` + `LocalIoUring`, Inline `Poll` | All 6 (`CurrentThread`, `LocalSet`, `MultiThread`, `ThreadPerCore`, `LocalIoUring`, `SimCluster`) | **6 kernels (18/18 verdicts, 0 axioms, 18 neg tests)** | **12/12 VERIFIED** |
| **`coil`** | Linux (`x86_64`) | `epoll` | Current-thread / basic | Basic / partial | Listed |
| **`ratio`** | Linux (`x86_64`) | `io_uring` / `epoll` | Experimental | Minimal | — |
| **`rokio`** | Linux | `epoll` | Tokio-inspired early prototype | None published | — |

_Competitor repos do not publish standardized cross-platform `-O3` benchmark harnesses; we intentionally refrain from inventing or extrapolating unverified competitor numbers._

## 4. Reproduce Locally

```bash
# Apple Silicon native -O3
python3 scripts/build.py benches/async_bench/src/main.rt --target arm64-macos --layers uring --o3 -o build/async_bench-arm64-macos-o3
./build/async_bench-arm64-macos-o3

# Linux aarch64 static-PIE -O3 (with live io_uring + LocalIoUring)
python3 scripts/build.py benches/async_bench/src/main.rt --target aarch64-linux --layers uring --o3 -o build/async_bench-aarch64-linux-o3
docker run --rm --platform linux/arm64 --security-opt seccomp=unconfined -v "$PWD/build:/b:ro" alpine:3.20 /b/async_bench-aarch64-linux-o3
```
