# Benchmarking

All benchmarks in this repository run from [`benches/async_bench/src/main.rt`](benches/async_bench/src/main.rt).

## Methodology and caveats

A single microbenchmark rarely tells the whole story for an async runtime. Keep these caveats in mind when reading the numbers below:

- Loopback TCP and HTTP benchmarks measure kernel socket overhead alongside scheduler and reactor dispatch.
- `aarch64-linux` numbers are collected inside Docker Desktop (`linux/arm64`, Linux 6.12 kernel) running on Apple Silicon, where virtualized vCPU scheduling introduces variance on multi-thread contention tests.
- We do not publish extrapolated numbers for other Rattle runtimes (`coil`, `ratio`, `rokio`) because they do not ship a matching cross-platform `-O3` benchmark suite.

## Hardware and toolchain

- **Host**: Apple Silicon (`arm64-macos`), idle machine during measurement
- **Linux container**: Docker Desktop `linux/arm64` (`alpine:3.20`, Linux 6.12.76, `--security-opt seccomp=unconfined` for `io_uring`)
- **Compiler**: Rattle native `arm64` backend (`dev` and `-O3` whole-graph builds)

## Latest measured results (`v0.8.0` baseline)

### Apple Silicon (`arm64-macos`)

| Workload | Dev build | `-O3` build |
| :--- | ---: | ---: |
| MPSC 1T (50,000 messages, cap 64) | 3.57M msg/s (14 ms) | 16.67M msg/s (3 ms) |
| MPSC 4T work-stealing (40,000 messages) | 1.33M msg/s (30 ms) | 1.54M msg/s (26 ms) |
| `SimRuntime` (500 actors, 1,000s virtual time) | 111,111x (9 ms) | 333,333x (3 ms) |
| `SimCluster` (200 RPCs, 42 drops, 2,677 ms virtual) | 66.7k RPC/s (3 ms) | 200k RPC/s (< 1 ms) |
| TCP echo 64 clients (512 KiB), inline `KqueueReactor` | 50.0 MiB/s (10 ms) | 55.6 MiB/s (9 ms) |
| TCP echo 64 clients (512 KiB), `ThreadPerCore` + `Kqueue` | 45.5 MiB/s (11 ms) | 55.6 MiB/s (9 ms) |
| HTTP/1.1 32 clients (128 reqs), inline `KqueueReactor` | 18,285 req/s (7 ms) | 18,285 req/s (7 ms) |
| TCP echo 64 clients (512 KiB), inline `PollReactor` | 41.7 MiB/s (12 ms) | 50.0 MiB/s (10 ms) |

### Linux 6.12 (`aarch64-linux` static-PIE, 0 LSE opcodes)

| Workload | Dev build | `-O3` build |
| :--- | ---: | ---: |
| `LocalIoUring` 4-core ring-per-thread (65,536 batched ops) | 8.19M ops/s (8 ms) | 21.85M ops/s (3 ms) |
| MPSC 1T (50,000 messages) | 1.61M msg/s (31 ms) | 8.33M msg/s (6 ms) |
| `SimRuntime` (500 actors, 1,000s virtual time) | 45,454x (22 ms) | 333,333x (3 ms) |
| `SimCluster` (200 RPCs, 42 drops) | 40k RPC/s (5 ms) | 200k RPC/s (1 ms) |
| TCP echo 64 clients, `ThreadPerCore` + `SO_REUSEPORT` | 38.5 MiB/s (13 ms) | 56.9 MiB/s (9 ms) |
| TCP echo 64 clients, inline `IoUringReactor` | 31.3 MiB/s (16 ms) | 39.4 MiB/s (13 ms) |
| HTTP/1.1 32 clients, inline `EpollReactor` | 32,000 req/s (4 ms) | 32,000 req/s (4 ms) |
| 1,000-connection concurrent TCP stress (`test_six_modes`) | 51 ms (1000/1000) | n/a |

## Reproducing locally

```sh
# Apple Silicon -O3
python3 scripts/build.py benches/async_bench/src/main.rt \
  --target arm64-macos --layers uring --o3 -o build/async_bench-arm64-macos-o3
./build/async_bench-arm64-macos-o3

# Linux aarch64 static-PIE -O3
python3 scripts/build.py benches/async_bench/src/main.rt \
  --target aarch64-linux --layers uring --o3 -o build/async_bench-aarch64-linux-o3
docker run --rm --platform linux/arm64 --security-opt seccomp=unconfined \
  -v "$PWD/build:/b:ro" alpine:3.20 /b/async_bench-aarch64-linux-o3
```
