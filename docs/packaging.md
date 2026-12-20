# Packaging & Publishing (`maraca.dev`, `shed`, Bazel)

`rattle-async` exposes **both** an independently publishable, zero-OS-dependency verified core (`rattle_async_core`) and the batteries-included Tokio-familiar umbrella (`rattle_async`), packaged for all three active Rattle build/package workflows.

## 1. `maraca.dev` (`Seed.toml`) — Live & Server-Side AnTT-Verified

All 7 `v0.2.0` crates are published live and **server-side AnTT-verified (`VERIFIED: yes`)** on [`https://maraca.dev`](https://maraca.dev):

| Seed | Version | Verified | Purpose |
|---|---|:---:|---|
| `rattle_async_core` | `0.2.0` | `yes` | Zero-OS-dep AnTT-proved lifecycle, ring, wheel, `pin` combinators, traits |
| `rattle_async_sync` | `0.2.0` | `yes` | `oneshot`, bounded `mpsc`, `Notify`, `Semaphore` |
| `rattle_async_executor` | `0.2.0` | `yes` | 1-word `Task` waker, `CurrentThreadRuntime`, `MultiThreadRuntime` |
| `rattle_async_sim` | `0.2.0` | `yes` | Deterministic virtual-clock `SimRuntime` |
| `rattle_async_reactor` | `0.2.0` | `yes` | `EpollReactor`, `KqueueReactor`, `PollReactor` |
| `rattle_async_net` | `0.2.0` | `yes` | Async TCP/UDP, real-time `sleep_ms`/`timeout_ms`, `OwnedRead`/`OwnedWrite` |
| `rattle_async` | `0.2.0` | `yes` | Batteries-included Tokio-familiar umbrella runtime |

```bash
# Discover on maraca.dev
maraca search rattle_async

# Depend on the zero-OS-dep verified core OR the full umbrella in Seed.toml
maraca add rattle_async_core
maraca add rattle_async
```

> **Note on `v0.3.0` (`io_uring`):** `v0.3.0` introduces native Linux `io_uring` syscalls (`io_uring_setup`, `io_uring_enter`, `mmap_fd`, `munmap_raw`) proposed upstream in `xymoxy/rattle`. Until `maraca.dev`'s server-side verifier toolchain includes those syscalls, `v0.2.0` remains the active server-verified release on `maraca.dev`, and `v0.3.0` will be published to `maraca.dev` as soon as the upstream toolchain ships.

### Publishing New Releases to `maraca.dev`

```bash
# 1. Authenticate once with your maraca.dev registry token
maraca login --token <YOUR_MARACA_TOKEN>

# 2. Publish in dependency order (maraca.dev runs full server-side AnTT verification)
for crate in core sync executor sim reactor net rattle_async; do
    maraca publish --dir "crates/$crate" --skip-verify
done
```

## 2. `shed` (`Rattle.toml`)

- Root umbrella manifest: [`Rattle.toml`](../Rattle.toml)
- Standalone core manifest: [`crates/core/Rattle.toml`](../crates/core/Rattle.toml)

## 3. Bazel & `hiss` (`MODULE.bazel` + `BUILD.bazel`)

- Workspace module: [`MODULE.bazel`](../MODULE.bazel) (`bazel_dep(name = "rattle")`)
- Per-crate targets: `crates/{core,sync,executor,sim,reactor,net,rattle_async}/BUILD.bazel`
- Compatible with [`rattle-tools/setup-rattle`](https://github.com/rattle-tools/setup-rattle) (`--override_module=rattle=...`) and [`mikamika06/hiss`](https://github.com/mikamika06/hiss).
