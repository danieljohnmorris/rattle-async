# Epic E3 — Cross-Platform Reactor, Async Net & Umbrella `rattle_async`

**Milestone:** M3 — Reactor, Net & Umbrella (`crates/reactor`, `crates/net`, `crates/rattle_async`)
**Goal:** Deliver the **first pure-Rattle cross-platform async I/O reactor** running natively on `arm64-macos`, `aarch64-linux`, and `x86_64-linux` with zero C code and zero compiler patches, wrapped in a Tokio-familiar `rattle_async` umbrella crate.

---

## Ticket `RA-014`: Portable `PollReactor` (`poll` + `pipe2`)

### Technical Specification
- Uses `std::os::linux::poll` (`struct pollfd`: 8 bytes `[fd: i32, events: i16, revents: i16]`, identical layout & flags `POLLIN=1, POLLOUT=4, POLLERR=8, POLLHUP=16` on both Linux and Darwin) + `std::os::linux::pipe2` self-pipe wakeup.
- Tracks registered FDs in an indexed table mapping `fd -> (read_waker, write_waker, interest)`.
- `wake()` writes 1 byte to `pipe_w` (coalesced via an `AtomicBool` so repeated cross-thread wakes do 1 syscall); `poll()` drains `pipe_r` only when `POLLIN` is reported (never blocks even without `O_NONBLOCK`).

### Acceptance Criteria
- [ ] Cross-thread wakeup interrupts a blocked `poll(timeout=5000ms)` in `< 20ms` on `arm64-macos` and `aarch64-linux`.

---

## Ticket `RA-015`: Linux `EpollReactor` (`epoll` + `eventfd2`)

### Technical Specification
- Uses `std::os::linux::{epoll_create1, epoll_ctl_add, epoll_ctl_mod, epoll_ctl_del, epoll_pwait, eventfd2}` with edge-triggered `EPOLLET` (`0x8000_0000`) and packed 12-byte x86-64 `struct epoll_event` layout (automatically repacked to 16-byte aarch64 by `linux_runtime.rt` on `aarch64-linux`!).
- Runtime auto-detection: probes `epoll_create1(EPOLL_CLOEXEC)` once — if `>= 0` (Linux `x86_64` or `aarch64`), uses `EpollReactor`; if `-38` (`-ENOSYS`, Darwin `arm64-macos`), seamlessly selects `PollReactor`!

### Acceptance Criteria
- [ ] Auto-selects `EpollReactor` on `aarch64-linux` Docker and `PollReactor` on `arm64-macos` from the exact same `.rt` codebase.

---

## Ticket `RA-016`: `crates/net` & Umbrella `crates/rattle_async`

### Technical Specification
- Portable raw non-blocking TCP & UDP socket layer (`crates/net`):
  - Handles the Linux vs. Darwin ABI differences cleanly in pure Rattle:
    - Linux: `AF_INET=2`, `SOCK_STREAM | SOCK_CLOEXEC`, `sockaddr_in` `[2, 0, port_hi, port_lo, ip0..ip3, ...]`, `ioctl_fionbio`, `MSG_DONTWAIT = 0x40`, `MSG_NOSIGNAL = 0x4000`.
    - Darwin (`arm64-macos`): `AF_INET=2`, `SOCK_STREAM=1`, `sockaddr_in` `[16, 2, port_hi, port_lo, ip0..ip3, ...]`, `MSG_DONTWAIT = 0x80`, poll-guarded `accept()` so `accept` never blocks!
  - Exposes `AsyncTcpListener`, `AsyncTcpStream`, `AsyncUdpSocket` implementing `AsyncRead` & `AsyncWrite`.
  - Exposes `time::sleep`, `time::timeout`, `time::Deadline` backed by the proved timer wheel + reactor poll timeout.
- Umbrella `crates/rattle_async`:
  - Re-exports `Runtime`, `Handle`, `block_on`, `task`, `time`, `sync`, `net`, `io`, `sim`, `join!`, `select!`.

### Acceptance Criteria
- [ ] Single pure-Rattle `AsyncTcpListener` / `AsyncTcpStream` / `AsyncUdpSocket` implementation passes loopback read/write/timeout tests on BOTH `arm64-macos` and `aarch64-linux`.

---

## Ticket `RA-017`: Flagship Examples & Cross-Target Verification (`Gates 3–5`)

### Technical Specification
- `examples/tcp_echo`: Concurrent async TCP echo server + harness launching 32–64 concurrent clients, checking byte-for-byte echo integrity and timeout handling.
- `examples/http_server`: Concurrent async HTTP/1.1 server (`GET /health`, `POST /echo`, keep-alive) + graceful shutdown via `Notify` and `timeout`.
- `examples/sim_deterministic`: Virtual-clock deterministic simulation example.

### Acceptance Criteria
- [ ] **Gate 3 (`arm64-macos`):** `codesign -v -v` valid; `tcp_echo` and `http_server` pass live loopback multi-client tests natively on Apple Silicon.
- [ ] **Gate 4 (`aarch64-linux`):** Static-PIE ELF64 (zero `PT_INTERP`), `0` LSE opcodes verified via disassembly, executes and passes inside `linux/arm64` Docker (`FROM scratch` & standard container) using `EpollReactor`.
- [ ] **Gate 5 (`x86_64-linux`):** Clean ELF64 cross-compile verified.
