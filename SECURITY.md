# Security & Formal Verification Policy

## Reporting a Vulnerability

If you discover a soundness issue, memory-safety violation, reactor fd bug, proof gap, or denial-of-service vector in `rattle-async`:

- Open a **Private Security Advisory** on [danieljohnmorris/rattle-async](https://github.com/danieljohnmorris/rattle-async/security/advisories/new) for sensitive reports.
- For non-sensitive formal proof gaps (e.g., an unverified invariant or missing negative mutation test), open an issue using the **Proof Gap / Verification Issue** template.

We aim to acknowledge reports within 48 hours and provide a verified fix + regression negative-mutation test promptly.

## Explicit AnTT Verification Boundary

Transparency about what is — and is not — formally proved is a core principle of the Rattle Verified Stack:

| Layer | Trust / Verification Status | Details |
| :--- | :--- | :--- |
| **6 `#![total]` AnTT Kernels** (`verify_core`, `verify_sync`, `verify_uring`, `verify_scale`, `verify_channels`, `verify_laws`) | **Formally Proved (`0 axioms`, `0 holes`)** | Machine-checked by AnTT across `arm64-macos`, `aarch64-linux`, and `x86_64-linux` with **18 automated negative mutation tests** proving mutated invariants fail verification with zero binary emitted. |
| **Direct Proof-to-Code Laws** (`rattle_async_core::laws`, `lifecycle`, `ring`, `wheel`) | **Formally Proved & Executed Live** | Pure `#![total]` transition functions invoked directly by `executor`, `metrics`, `channels`, `sync`, `net`, `reactor`, and `uring`. |
| **12 Base Crates on `maraca.dev`** | **Server-Verified (`VERIFIED: yes`)** | Every base crate (`core`, `sync`, `channels`, `metrics`, `executor`, `sim`, `sim_net`, `io`, `reactor`, `net`, `fs`, `rattle_async`) passes `maraca.dev` server-side AnTT contract checking with zero C code and zero FFI axioms. |
| **Executor / Sync / Reactor Glue** (`#[partial]` / `#[unconfined]`) | **Memory-Safe Partial Rattle + OS Syscalls** | Concurrency loops, mutexes, and raw kernel syscalls (`epoll`, `kqueue`, `poll`, `io_uring`, sockets) are checked by Rattle's ownership/pinning/confinement rules and tested live on native macOS & Linux 6.12 Docker (`FROM scratch`, 0 LSE), but kernel syscall correctness and OS thread liveness remain part of the Trusted Computing Base (TCB). |
| **Decoupled `rattle_async_uring` (`crates/uring`)** | **Kernel-Checked + Proved DMA State Machine** | Uses direct Linux `io_uring_setup`/`io_uring_enter`/`mmap_fd` syscalls and directly invokes AnTT-proved `uring_op_on_drop` / `uring_op_on_cqe` to prevent use-after-free on cancelled in-flight DMA buffers. |

### Supported Versions

| Version | Supported |
| :--- | :---: |
| `0.5.x` | Yes |
| `0.4.x` | Security fixes only |
| `< 0.4.0` | No |
