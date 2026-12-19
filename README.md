# rattle-async

**A layered, AnTT-verified, cross-platform async foundation and runtime for [Rattle](https://github.com/anthropics/rattle).**

> **Status:** Architecture & planning phase (pre-v0.1). See [`PLAN.md`](PLAN.md), [`PM_BOARD.md`](PM_BOARD.md), [`docs/design-walkthrough.pdf`](docs/design-walkthrough.pdf), and [`docs/pm-board.html`](docs/pm-board.html).

## Why `rattle-async`?

Existing Rattle async runtimes (`coil`, `rokio`, `ratio`) each target `x86_64-linux` only and couple their traits, combinators, and I/O directly to one execution model. `rattle-async` takes a **layered, pure-Rattle, zero-C-axiom** approach designed around Rattle's strengths (native `pin` fields, linear types, AnTT formal proofs, and multi-target backends):

1. **Runtime-agnostic async core (`crates/core`)** — The missing `futures` + async-traits foundation for the Rattle ecosystem: zero-`unsafe` `pin` combinators (`Stage`, `Either`, `Join`, `Race`, `Fuse`, `YieldNow`), AnTT-proved task lifecycle state machine, bounded ring channels (`oneshot`, `mpsc`, `Notify`, `Semaphore`), hashed timer wheel, and `AsyncRead`/`AsyncWrite`/`Stream` traits.
2. **Pluggable executors (`crates/executor`)** — Thread-per-core / local executor by default (no `Send + 'static` tax, zero hot-path locks, deterministic poll turns), plus a **deterministic virtual-clock `SimRuntime`** for reproducible testing and an optional multi-threaded pool using Rattle's 1-word `core::task::Task` wakers & `Mutex<T, Leveled>`.
3. **First cross-platform Rattle I/O reactor (`crates/reactor`, `crates/net`)** — Portable `poll` + `pipe2` driver running out-of-the-box on **`arm64-macos`**, **`aarch64-linux`**, and **`x86_64-linux`**, paired with a fast Linux `epoll` + `eventfd2` driver (using `linux_runtime.rt`'s 12B↔16B `epoll_event` shim on ARM64 Linux) and optional Darwin `kqueue` acceleration.

## Repository Layout

```text
rattle-async/
├── PLAN.md                      # Architecture, design rationale & verification plan
├── PM_BOARD.md                  # Milestone Kanban board & acceptance gates
├── docs/
│   ├── design-walkthrough.pdf   # 2-page visual decision & architecture walkthrough
│   └── pm-board.html            # Interactive visual planning board (open in browser)
├── crates/
│   ├── core/                    # Runtime-agnostic traits, pin combinators, proved state machines
│   ├── executor/                # LocalRuntime, SimRuntime, optional PoolRuntime
│   ├── reactor/                 # ReactorDriver trait: poll+pipe2 (portable) & epoll+eventfd2 (Linux)
│   └── net/                     # AsyncTcpListener, AsyncTcpStream, AsyncUdpSocket
├── examples/                    # Echo server, concurrent timers, deterministic sim tests
├── tests/                       # Cross-target & AnTT negative proof tests
└── scripts/                     # Zero-Bazel build/prove helpers for arm64-macos, aarch64-linux, x86_64-linux
```

## License

Apache-2.0
