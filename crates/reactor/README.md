# rattle_async_reactor

Cross-platform pure-Rattle readiness and timer reactor (`966 LOC`, zero C dependencies) supporting `arm64-macos`, `aarch64-linux` (static-PIE, 0 LSE), and `x86_64-linux`.

## Install

```bash
maraca add rattle_async_reactor
```

## Backends (Auto-Selected at Runtime)

- **`KqueueReactor`** — Native O(1) Darwin `_kqueue`/`_kevent` + `FIONBIO` self-pipe on Apple Silicon (`4.4×` faster median HTTP/1.1 vs `PollReactor`).
- **`EpollReactor`** — Edge-triggered Linux `epoll_create1` + `eventfd2` with automatic 12B/16B `epoll_event` ABI probing and sticky edge-readiness latches.
- **`PollReactor`** — Portable `poll(2)` + `pipe2(2)` fallback across all three targets.

## Repository

[danieljohnmorris/rattle-async](https://github.com/danieljohnmorris/rattle-async) — Apache-2.0.
