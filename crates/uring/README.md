# `rattle_async_uring`

Pure-Rattle, zero-C-dependency Linux `io_uring` completion & readiness reactor powering `rattle-async`'s `IoUringReactor` backend (`RA-029`).

- Direct Linux `io_uring_setup` (425), `io_uring_enter` (426), `mmap_fd`, and `munmap_raw` syscalls — zero C, zero `liburing`.
- Supports one-shot `IORING_OP_POLL_ADD` readiness polling, `IORING_OP_TIMEOUT` timer integration, and true completion-based `IORING_OP_READ` / `IORING_OP_WRITE` / `IORING_OP_SEND` / `IORING_OP_RECV` / `IORING_OP_NOP` on heap-owned `OwnedBuf` buffers.
- Implements the AnTT-proved 4-state `InflightOp` ownership model (`tests/verify_uring.rt`, `0 axioms`, `0 holes`, `3/3` negative mutations rejected) guaranteeing zero use-after-free when dropping an in-flight future.
