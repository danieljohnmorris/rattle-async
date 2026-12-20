# Epic E5 — `v0.1.0` Release, Packaging, CI & Benchmarks (`RA-021`..`RA-024`)

## Objective
Turn the verified `v0.1.0` tag into a polished, community-ready open-source release with attached static-PIE & Mach-O binaries, SHA-256 checksums, validated `maraca.dev` / `shed` packaging, GitHub Actions CI, and reproducible benchmarks compared honestly against existing Rattle async runtimes (`coil`, `ratio`, `rokio`).

## Tickets & Acceptance Criteria

### `RA-021` — GitHub Release `v0.1.0` with Prebuilt Binaries & `SHA256SUMS.txt`
- **Artifacts:**
  - `arm64-macos`: `rattle_async_verify_core`, `tcp_echo`, `http_server`, `sim_deterministic` (each passing `codesign -v -v`)
  - `aarch64-linux`: `rattle_async_verify_core`, `tcp_echo`, `http_server`, `sim_deterministic` (each passing `scripts/check_aarch64_elf.py`: static-PIE, `0 PT_INTERP`, `0` LSE opcodes)
  - `x86_64-linux`: `rattle_async_verify_core`, `tcp_echo` (static-PIE `EM_X86_64`, `0 PT_INTERP`)
- **Checksums:** `SHA256SUMS.txt` verified via `shasum -a 256 -c`.
- **Release:** Published via `gh release create v0.1.0` with release notes and attached artifacts.

### `RA-022` — `maraca.dev` & `shed` Seed Packaging
- Research `maraca.dev` / `shed` exact manifest schemas and submission workflow.
- Align root (`rattle_async`) and standalone (`crates/core` / `rattle_async_core`) manifests.
- Submit seeds if an open GitHub PR or non-interactive CLI exists; otherwise write `docs/packaging.md` with exact copy-paste submission steps and validated manifests.

### `RA-023` — GitHub Actions CI (`.github/workflows/ci.yml`)
- Job `manifests-and-budgets`: validates TOML manifests, Bazel skeletons, plain `.rt` roots, zero `unsafe` pinning / `Waker::from_raw` grep guard, and `<= 1,000 LOC` per crate.
- Job `verify-and-test-linux`: runs AnTT proof + negative mutation checks, `test_core`, `test_executor`, `test_net`, flagship examples, `check_aarch64_elf.py`, and `qemu-aarch64 -cpu cortex-a53` on Linux.
- Validate YAML syntax and run all local CI guard scripts cleanly.

### `RA-024` — Reproducible Benchmark Suite & Honest Ecosystem Comparison
- Add `benches/async_bench/src/main.rt` measuring:
  - Bounded `mpsc` throughput (single-thread & 4-worker multi-thread)
  - `SimRuntime` poll throughput & virtual-clock speedup
  - Loopback TCP echo throughput/latency (64 concurrent clients)
  - Loopback HTTP/1.1 req/s (`GET /health` & `POST /echo`)
- Record measured numbers on `arm64-macos` (`PollReactor`) and `aarch64-linux` Docker (`EpollReactor`) in `docs/benchmarks.md` + `README.md`.
- Compare honestly against published `coil` / `ratio` / `rokio` metrics with exact sources and caveats.
