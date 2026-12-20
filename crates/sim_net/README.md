# `rattle_async_sim_net`

Built-in deterministic multi-host virtual TCP network & fault simulator (`SimCluster`, `SimTcpListener`, `SimTcpStream`) for `rattle-async`.

- Virtual hosts with seeded latency jitter, deterministic packet drops/retransmissions, bidirectional partitions, heals, and host crash/restart
- `SimTcpStream` implements `rattle_async_core::traits::{AsyncRead, AsyncWrite}`
- Bit-for-bit reproducible `trace_hash` across repeated runs with identical seed in `< 5 ms` wall time
