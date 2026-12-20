# rattle_async_net

Cross-platform pure-Rattle async networking and real-time timers (`993 LOC`, zero C dependencies) for `arm64-macos`, `aarch64-linux`, and `x86_64-linux`.

## Install

```bash
maraca add rattle_async_net
```

## Highlights

- **TCP & UDP:** `AsyncTcpListener`, `AsyncTcpStream`, `AsyncUdpSocket`, `SocketAddrV4` with automatic Linux/Darwin `sockaddr_in` and non-blocking syscall handling.
- **Borrowed & Completion I/O:** Implements both `AsyncRead`/`AsyncWrite` and `OwnedRead`/`OwnedWrite` (plus `OwnedMemIo` for zero-syscall tests).
- **Timers:** `sleep_ms`, `sleep_until`, `timeout_ms`, `Deadline`, `Elapsed`.

## Repository

[danieljohnmorris/rattle-async](https://github.com/danieljohnmorris/rattle-async) — Apache-2.0.
