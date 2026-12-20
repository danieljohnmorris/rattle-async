# Adversarial Red-Team Security Audit Ledger (`rattle-async v0.7.0`)

## Scope and methodology

This document records the multi-round offensive red-team review conducted against `rattle-async v0.7.0` before release.

- **Model and hardware:** `DeepSeek-V4.1-Flash-1214-Uncensored` (`dsv41-1214-uncensored-exl3-tf`, 1M context window) running locally on DGX Spark 1+2 (`spark1.tail1af4ee.ts.net:8888/v1`).
- **Important disclaimer:** An AI-assisted adversarial review is **not** a substitute for an independent third-party human security audit. Every candidate finding was independently verified against the source code and kernel/RFC specifications before accepting or rejecting it.
- **Threat personas:**
  - Round 1: `async-redteam`, `proof-auditor`, `poc-generator`.
  - Round 2 verification (on patched code): `async-redteam`, `poc-generator`.

## Round 1 findings and fixes

| ID | Severity | Persona | Location | Confirmed bug | Fix & verification |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ASYNC-R1-01` | **HIGH** | `async-redteam`, `poc-generator` | `crates/uring/src/local_uring.rt` | `LocalIoUring::queue_recv` and `queue_send` accepted borrowed slices (`&mut [u8]` / `&[u8]`) and submitted raw pointers to the kernel, creating a DMA use-after-free hazard if the caller dropped the buffer before CQE completion. Additionally, `submit_and_wait` unconditionally zeroed `pending_sqes` even on error, and `queue_sqe` did not wait for completions when the SQ ring was full with `pending_sqes == 0`. | Changed `queue_recv` and `queue_send` to take ownership of `OwnedBuf` (held in `in_flight` until CQE moves it to `completed_bufs` via `take_completed_buf`; `Drop` closes `ring_fd` before freeing `in_flight`). Fixed `pending_sqes` error accounting and SQ-full `IORING_ENTER_GETEVENTS` wait. |
| `ASYNC-R1-02` | **MEDIUM** | `poc-generator` | `crates/uring/src/lib.rt` | In `IoUringReactor::poll_once`, when `!g.wake_armed`, the wake `eventfd` was drained and `g.wake_armed = true; arm_wake = true;` was set before an early return on non-empty `due_wakers`, leaving `wake_armed == true` permanently without ever submitting `OP_POLL_ADD` for `wake_efd`. | Added `&& !arm_wake` to the early-return guard so `OP_POLL_ADD` is always submitted non-blocking (`min_c = 0`) whenever `arm_wake` is true. |
| `ASYNC-R1-03` | **MEDIUM** | `async-redteam` | `crates/net/src/tcp.rt` | `AsyncTcpStream::into_split` stored `fd: u32` with sentinel `0` in `SharedTcpFd`, which could close fd `0` (stdin) if a socket fd was ever cleared or uninitialized. | Changed `SharedTcpFd.fd` to `Option<u32>` so `Drop` only closes valid `Some(fd)`. |
| `ASYNC-R1-04` | **MEDIUM** | `async-redteam` | `crates/dns/src/resolver.rt` | `random_txid()` fell back to constant `0x5241` if `getrandom` failed. | Replaced constant fallback with splitmix64 mixing `monotonic_now_ms()` and stack address entropy (with zero `static AtomicU64` for stock Rattle `0.1.0` compatibility). |
| `ASYNC-R1-05` | **LOW** | `async-redteam` | `crates/reactor/src/epoll.rt` | `EpollReactor::poll_once` allocated 576 bytes (`48 * 12`) even when `event_stride == 16` (`48 * 16 = 768`), truncating the upper 12 events on 16-byte stride platforms. | Sized `buf` dynamically (`768` bytes for stride 16, `576` bytes for stride 12). |

## False positives filtered during triage

- **`async-redteam` `IORING_OP_TIMEOUT` `off=1` claim (Rounds 1 & 2):** Claimed passing `off = 1` sets `IORING_TIMEOUT_ABS` (causing busy-spin). Independently disproved against Linux `include/uapi/linux/io_uring.h`: in `struct io_uring_sqe`, `sqe->off` (offset 8) is the completion `count` (`1`), while `sqe->timeout_flags` lives in the `rw_flags` union at offset 28 (`op_flags = 0`, relative timeout). Verified live on Linux 6.12 `aarch64` Docker.

## Round 2 verification findings and fixes

Re-ran `async-redteam` and `poc-generator` against the patched `rattle-async` codebase:

- **Confirmed CRITICAL findings:** `0`
- **Confirmed HIGH / concurrency finding (`ASYNC-R2-01` -> FIXED):** `async-redteam` caught a genuine lost-wakeup bug in `crates/sync/src/lib.rt` (`Notify::notify_one`): when a waiter was already parked in `guard.waiters`, `notify_one` popped and woke the waker without storing a permit (`if waker.is_none() { guard.permits = true; }`), causing the woken `Notified::poll` to see `permits == false` and unchanged `epoch` and re-park forever. Fixed by changing `permits` to a counter (`usize`) that increments on waking a popped waiter (while still coalescing unconsumed stored permits to `1` when no waiters exist), and added regression test `[4/4]` in `tests/test_hardening.rt` verifying two parked waiters wake cleanly on back-to-back `notify_one()` calls.
- **Confirmed LOW finding (`ASYNC-R2-02` -> FIXED):** `poc-generator` noted `UringRing::push_sqe` in `crates/uring/src/lib.rt` only flushed when `*pending > 0`, leaving an SQ-full-with-`pending == 0` edge case. Updated `UringRing::push_sqe` to call `io_uring_enter(ring_fd, 0, 1, IORING_ENTER_GETEVENTS)` when `to_sub == 0`, matching `LocalIoUring::queue_sqe`.

## Round 3 final verification (`async-redteam`)

Re-ran `async-redteam` against the patched `rattle-async` codebase (including counted `Notify::notify_one` handover, `OwnedBuf` `LocalIoUring`, `arm_wake` guard, `UringRing::push_sqe`, and splitmix64 `random_txid()`):

- **Confirmed CRITICAL findings:** `0`
- **Confirmed HIGH findings:** `0`
- **Confirmed MEDIUM findings:** `0`
