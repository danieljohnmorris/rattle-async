# Changelog

All notable changes to `rattle-async` are documented in this file.

## [0.8.11] - 2027-01-02

### Changed
- Tightened `OwnedBuf::zeroed` contract in `rattle_async_core` to exact `result.data ≡ specs.replicate len 0` (`44/44 full_spec`, `0` axioms, `0` proof holes).
- Added exact functional `ensures exact` contracts across `RuntimeBuilder` configuration setters (`lifo_slot`, `enable_metrics`, `seed`, `worker_threads`, `max_blocking_threads`, `event_interval`, `global_queue_interval`) in `rattle_async`.
- Synced workspace manifests and `MODULE.bazel` (keeping unversioned `bazel_dep(name = "rattle")`) to `0.8.11`.

## [0.8.0] - 2026-12-21

### Added
- One-line runtime entry points `rattle_async::run` (multi-threaded) and `rattle_async::run_local` (single-threaded inline reactor).
- String address parsing and helpers: `SocketAddrV4::parse` (`"127.0.0.1:8080"`, `":8080"`), `parse_host_port`, `tcp_bind_addr`, `tcp_bind_reuseport_addr`, `tcp_connect_addr`, and `tcp_connect_str` (auto IPv4 literal or async RFC 1035 DNS).
- Direct stream I/O methods (`read`, `read_exact`, `write`, `write_all`) on `AsyncTcpStream`, `OwnedReadHalf`, and `OwnedWriteHalf` without `&pin mut` call-site ceremony or `unsafe`.
- `SyncBridge` for invoking async operations from synchronous Rattle code, and `GracefulShutdown` (`CancellationToken` + `TaskTracker` + `drain_with_timeout`).
- Direct public-API `ensures` postconditions on `broadcast_lag` and `slab_slot_valid`, plus `#[never_panics]` annotations on `SocketAddrV4::parse` and RFC 1035 DNS wire codecs.
- Runnable `examples/mini_redis` RESP2 server/client (`PING`, `ECHO`, `GET`, `SET`, `DEL`, `SUBSCRIBE`, `PUBLISH`) and `tests/test_mini_redis.rt`.
- Maintainer docs (`ROADMAP.md`, `BENCHMARKING.md`, `CODE_OF_CONDUCT.md`, `docs/claims.md`), bespoke SVG wordmarks (`docs/assets/logo.svg`, `logo-dark.svg`), and a multi-chapter `mini-redis` tutorial + topic-guides documentation site.

## [0.7.0] - 2026-12-20

### Security & Hardening
- **Owned DMA buffers for `LocalIoUring` (`crates/uring`):** Replaced borrowed slices in `LocalIoUring::queue_recv` / `queue_send` with owned `OwnedBuf` transfers held in `in_flight` until CQE arrival (`take_completed_buf`), closing `ring_fd` before freeing buffers on `Drop`, fixing `pending_sqes` error accounting, and waiting for CQEs if the SQ ring is full with `pending == 0`.
- **Fixed `Notify::notify_one` lost wakeup (`crates/sync`):** Fixed a concurrency bug caught during Round-2 adversarial review where `notify_one()` woke an already-parked waiter without granting it a permit; switched `permits` to a counted handover (still coalescing stored unconsumed permits to 1 when no waiters exist) with regression coverage in `tests/test_hardening.rt`.
- **Fixed `IoUringReactor::poll_once` wake re-arm guard (`crates/uring`):** Added `&& !arm_wake` to the early-return check so `wake_efd` can never remain permanently unarmed while `wake_armed == true`.
- **Safe TCP split fd handling (`crates/net`):** Changed `SharedTcpFd.fd` to `Option<u32>` so fd `0` can never be closed accidentally.
- **Epoll stride buffer sizing (`crates/reactor`):** Sized `EpollReactor::poll_once` buffer to 768 bytes when `event_stride == 16`.
- **Adversarial audit ledger:** Added [`docs/security-audit-deepseek.md`](docs/security-audit-deepseek.md) documenting all Round-1 and Round-2 findings, fixes, and filtered false positives.

### Added
- **Hardened RFC 1035 async DNS (`crates/dns`):** Added bounded CNAME chain chasing (`<= 8` hops, proved in `verify_dns.rt` with a 4th negative mutation -> `22/22` non-dead negative mutations across 7 AnTT kernels), AAAA skipping, RFC 1035 `TC=1` automatic TCP DNS fallback, source-IP/port validation, and splitmix64 `random_txid()` fallback (stock Rattle `0.1.0` compatible with zero `static AtomicU64`).
- **Hardening stress suite (`tests/test_hardening.rt`):** 10,000-timer insert/cancel storm, 32-peer abrupt disconnect storm, 200-connection `SimCluster` chaos (25% drops + mid-flight partition/heal + crash/restart), and `Notify::notify_one` parked-waiter regression.
- **Redesigned documentation:** Rewrote `README.md` and `site/` in a clean, understated developer-docs layout; moved deep proof and comparison tables to `docs/proofs.md` and `docs/comparisons.md`.

## [0.6.0] - 2026-12-20

### Added
- **Pure-Rattle, AnTT-Verified Async RFC 1035 DNS (`crates/dns` / `rattle_async_dns`):** Zero-C async UDP DNS resolver supporting `/etc/hosts`, `/etc/resolv.conf` (with automatic `1.1.1.1`/`8.8.8.8` fallback), `Handle::lookup_ipv4`, `Handle::lookup_host`, and `Handle::tcp_connect_host` on both `LocalRuntimeHandle` and `Handle`.
- **7th Proved AnTT Kernel (`verify_dns.rt`, `0 axioms`, `0 holes`):** Proves DNS compression-pointer cycle impossibility (`target_off < cur_off && hops < 16`), RFC 1035 label/QNAME bounds, RR `RDLENGTH` bounds, and response transaction-ID authenticity (`21/21` 3-target verdicts, `21/21` negative mutations rejected, `7/7` `FROM scratch` Docker PASS).
- **Strict FIFO Burst Ordering in `SimCluster`:** Sequence-numbered chunk reordering inside `rattle_async_sim_net` guarantees exact TCP byte-stream FIFO ordering even under 0ms virtual-latency bursts.

## [0.5.0] - 2026-12-20

### Added
- **Inline Same-Thread Reactor Parking (`RA-044`):** `Reactor::new_inline()`, `Reactor::from_custom_inline()`, `ParkWaker`, and `IoDriver` eliminate the mandatory background reactor thread across `LocalRuntime` (`CurrentThread`, `Local`), `ThreadPerCore` (1 OS thread per core total), and `MultiThreadRuntime` (Tokio-style atomic `driver_lock` + `event_interval = 61`).
- **Lock-Free Ring-per-Thread `LocalIoUring` (`RA-045`):** Single-thread `!Send` Linux `io_uring` driver in `rattle_async_uring` with zero `Mutex` and zero `eventfd`, plus `run_thread_per_core_uring(cores, entries, f)` and `start_io_uring_reactor_inline()`.
- **Lock-Free Atomic Bounded Worker Deque (`RA-046`):** Replaced `Mutex<WorkerShard>` hot path in `MultiThreadRuntime` with a 256-slot Vyukov sequence-numbered `WorkerRing<T>` + `num_searching` wakeup throttling (eliminating cross-worker thundering-herd wakeups).
- **Full Tokio Plumbing & Telemetry (`RA-047`):**
  - Automatic cooperative poll budget (`COOP_BUDGET_LIMIT = 128`) wired into `MpscReceiver`, `UnboundedReceiver`, `BroadcastReceiver`, and `AsyncTcpStream` (with `.set_unconstrained(true)` opt-out).
  - Reusable bounded `BlockingPool` (`BlockingPool::submit_fn` with AnTT `ghost pre_ok` witness) honoring `max_blocking_threads` without spawning a fresh OS thread per call.
  - Real `Handle::block_in_place` (wakes parked sibling worker before blocking) and `Runtime::shutdown_timeout(ms)`.
  - Live microsecond poll-latency histograms (`record_poll_us`), `reactor_wakeups`, `LocalRuntime::metrics()`, and zero-lock all-task `TaskDump` (named + `<unnamed>` with `created_ms`).
- **Direct Proof-to-Code Wiring (`RA-048`):** Live `executor`, `metrics`, `channels`, `sync`, `net`, `reactor`, and `uring` code directly invokes `#![total]` AnTT-proved functions from `rattle_async_core::laws` (`lifo_step`, `steal_half`, `coop_consume`, `broadcast_lag`, `slab_slot_valid`, `uring_op_on_drop`, `uring_op_on_cqe`).
- **Documentation Site & OSS Polish:** Multi-page GitHub Pages site (`https://danieljohnmorris.github.io/rattle-async/`), `SECURITY.md`, `CONTRIBUTING.md`, issue/PR templates, and `1280×640` social preview.

## [0.4.0] - 2026-12-20

### Added
- Unified 6-mode `RuntimeBuilder` (`CurrentThread`, `Local`/`LocalSet`, `MultiThread`, `ThreadPerCore` + `SO_REUSEPORT`, `IoUring`, `SimCluster`).
- Built-in `RuntimeMetrics` & `TaskDump` (`crates/metrics`), `broadcast`/`watch`/`AsyncMutex`/`AsyncRwLock`/`Barrier` (`crates/channels`), `BufReader`/`BufWriter`/`copy_bidirectional`/`LengthDelimitedCodec` (`crates/io`), IPv6/Unix/fs/DNS/signal (`crates/fs`), and deterministic multi-host fault simulator `SimCluster` (`crates/sim_net`).
- 6 AnTT-verified `#![total]` kernels (`18/18` 3-target verdicts, `18/18` negative mutations rejected), `12/12` base crates published `VERIFIED: yes` on `maraca.dev`.

## [0.3.0] - 2026-12-19

### Added
- Pure-Rattle Linux `io_uring` reactor (`IORING_OP_NOP`, `READ`, `WRITE`, `RECV`, `SEND`, `POLL_ADD`, `TIMEOUT`) and 3rd AnTT kernel (`verify_uring.rt`) proving zero-UAF cancelled-in-flight DMA buffer ownership.

## [0.2.0] - 2026-12-19

### Added
- Native Apple Silicon `KqueueReactor` (`arm64-macos`), 2nd AnTT kernel (`verify_sync.rt`), and completion-based `OwnedRead`/`OwnedWrite` traits (`OwnedBuf`, `BufResult`).

## [0.1.0] - 2026-12-19

### Added
- Initial pure-Rattle, zero-C async runtime across `arm64-macos`, `aarch64-linux` (0 LSE, `FROM scratch`), and `x86_64-linux`, backed by `verify_core.rt` (`0 axioms`, `0 holes`), `PollReactor`, `EpollReactor`, `SimRuntime`, `CurrentThreadRuntime`, and `MultiThreadRuntime`.
