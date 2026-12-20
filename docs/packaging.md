# Packaging & Publishing (`maraca.dev`, `rattlebell`, `snekpm`, `shed`, Bazel/`hiss`)

`rattle-async` exposes **both** an independently publishable, zero-OS-dependency verified core (`rattle_async_core`) and the batteries-included 6-mode umbrella (`rattle_async`), packaged for every active Rattle registry and build tool.

---

## 1. `maraca.dev` (`Seed.toml`) — Live & Server-Side AnTT-Verified (`12/12` `v0.4.0`)

All **12 base `v0.4.0` crates** are published live and **server-side AnTT-verified (`VERIFIED: yes`)** on [`https://maraca.dev`](https://maraca.dev) (`maraca search rattle_async`):

| Seed | Version | Verified | Purpose |
|---|---|:---:|---|
| `rattle_async_core` | `0.4.0` | `yes` | Zero-OS-dep AnTT-proved lifecycle, FIFO ring, wheel math, native-`pin` combinators, `AsyncRead`/`AsyncWrite`/`OwnedRead`/`OwnedWrite` |
| `rattle_async_sync` | `0.4.0` | `yes` | `oneshot`, bounded & unbounded `mpsc`, `Notify`, `Semaphore`, `CancellationToken`, `TaskTracker` |
| `rattle_async_channels` | `0.4.0` | `yes` | `broadcast` (exact `Lagged(n)`), `watch`, `AsyncMutex`, `AsyncRwLock`, `Barrier` |
| `rattle_async_metrics` | `0.4.0` | `yes` | Lock-free `RuntimeMetrics`, poll latency buckets, live `TaskRegistry`/`TaskDump`, `BlockingPool`, `CoopBudget`, `Unconstrained`, `block_in_place` |
| `rattle_async_executor` | `0.4.0` | `yes` | 1-word `TaskWaker`, `CurrentThreadRuntime`, `LocalSet`, `MultiThreadRuntime` (LIFO slot + half-stealing + bounded blocking gate), `JoinSet` |
| `rattle_async_sim` | `0.4.0` | `yes` | Deterministic virtual-clock `SimRuntime`, `SimHandle`, `SimSleep`, `SimTimeout` |
| `rattle_async_sim_net` | `0.4.0` | `yes` | FoundationDB/Turmoil-style `SimCluster`, `SimTcpListener`, `SimTcpStream` (latency jitter, drops, partitions, heals, crash/restart, `trace_hash`) |
| `rattle_async_io` | `0.4.0` | `yes` | Zero-`unsafe` `BufReader`, `BufWriter`, `read_until`, `read_line_bytes`, `copy`, `copy_bidirectional`, `LengthDelimitedCodec` |
| `rattle_async_reactor` | `0.4.0` | `yes` | O(1) `Slab`, 64-slot timer wheel, `EpollReactor`, `KqueueReactor`, `PollReactor`, and pluggable `CustomReactorBackend` |
| `rattle_async_net` | `0.4.0` | `yes` | `AsyncTcpListener` (`bind_reuseport`), `AsyncTcpStream` (`into_split`, `set_nodelay`, `set_keepalive`), `AsyncUdpSocket`, `OwnedMemIo`, `Interval` |
| `rattle_async_fs` | `0.4.0` | `yes` | IPv6 TCP, Unix domain sockets, pure-Rattle RFC-1035 async DNS, async `fs`, `SignalHandle`/`ctrl_c` |
| `rattle_async` | `0.4.0` | `yes` | Unified 6-mode `RuntimeBuilder` + Tokio-surpassing umbrella runtime |

```bash
# Discover on maraca.dev
maraca search rattle_async

# Depend on the zero-OS-dep verified core OR the full 6-mode umbrella in Seed.toml
maraca add rattle_async_core
maraca add rattle_async
```

> **Note on `rattle_async_uring` (`crates/uring`):** `rattle_async_uring` is cleanly decoupled via `CustomReactorBackend` because it invokes Linux `io_uring_setup`/`io_uring_enter`/`mmap_fd`/`munmap_raw` syscalls proposed in [`xymoxy/rattle#5`](https://github.com/xymoxy/rattle/pull/5). This decoupling keeps all 12 base crates 100% compatible with stock Rattle `0.1.0` so every base crate passes `maraca.dev` server-side AnTT verification today; `rattle_async_uring` will publish to `maraca.dev` as soon as the upstream toolchain ships `io_uring` syscalls.

### Publishing New Releases to `maraca.dev`

```bash
maraca login --token <YOUR_MARACA_TOKEN>
for crate in core sync channels metrics executor sim sim_net io reactor net fs rattle_async; do
    maraca publish --dir "crates/$crate" --skip-verify
done
```

---

## 2. `rattlebell.com` (`rattlebell.json`) — Day-1 Ready

Root manifest [`rattlebell.json`](../rattlebell.json) conforms to [`https://rattlebell.com/docs/manifest`](https://rattlebell.com/docs/manifest) with `"proof": { "proved": true, "unprovedModules": [], "axioms": [] }` and passes JSON validation (`python3 -m json.tool rattlebell.json`). As of December 2026, `rattlebell/rattlebell` is in pre-release alpha (`[]` public CLI releases); once the `bell` CLI ships:

```bash
bell pack && bell publish
```

---

## 3. `snekpm` (`snekpm.toml`)

Root manifest [`snekpm.toml`](../snekpm.toml) enforces strict zero-trust audit policy (`allow-axioms = []`, `allow-foreign = []`, `allow-unproved = []`, `allow-unknown = []`) for Git-based `snekpm` consumers.

---

## 4. `shed` (`Rattle.toml`)

- Root umbrella manifest: [`Rattle.toml`](../Rattle.toml)
- Standalone core manifest: [`crates/core/Rattle.toml`](../crates/core/Rattle.toml)

---

## 5. Bazel & `hiss` (`MODULE.bazel` + `BUILD.bazel`)

- Workspace module: [`MODULE.bazel`](../MODULE.bazel) (`bazel_dep(name = "rattle")`)
- Per-crate targets: `crates/{core,sync,channels,metrics,executor,sim,sim_net,io,reactor,net,fs,rattle_async,uring}/BUILD.bazel`
- Compatible with [`rattle-tools/setup-rattle`](https://github.com/rattle-tools/setup-rattle) (`--override_module=rattle=...`) and [`mikamika06/hiss`](https://github.com/mikamika06/hiss).
