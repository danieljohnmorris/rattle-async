# Packaging & Publishing (`maraca.dev`, `shed`, Bazel)

`rattle-async` exposes **both** an independently publishable, zero-OS-dependency verified core (`rattle_async_core`, 912 LOC) and the batteries-included Tokio-familiar umbrella (`rattle_async`), packaged for all three active Rattle build/package workflows.

## 1. `maraca.dev` (`Seed.toml`)

[`maraca`](https://github.com/apenugon/maraca) uses `Seed.toml` manifests (`[seed]`, `[toolchain]`, `[dependencies]`) and publishes proof-carrying seeds via an authenticated `maraca.dev` token.

Manifests included in this repository:
- Standalone verified core: [`crates/core/Seed.toml`](../crates/core/Seed.toml) (`rattle_async_core`)
- Umbrella runtime: [`Seed.toml`](../Seed.toml) & [`crates/rattle_async/Seed.toml`](../crates/rattle_async/Seed.toml) (`rattle_async`)
- Peer layer seeds: `crates/{sync,executor,sim,reactor,net}/Seed.toml`

### Publishing to `maraca.dev` (requires your personal `maraca.dev` token)

```bash
# 1. Authenticate once with your maraca.dev registry token
maraca login --registry https://maraca.dev --token <YOUR_MARACA_TOKEN>

# 2. Publish the zero-OS-dep AnTT-verified core first
(cd crates/core && maraca shake && maraca publish)

# 3. Publish intermediate layers in dependency order
(cd crates/sync && maraca publish)
(cd crates/executor && maraca publish)
(cd crates/sim && maraca publish)
(cd crates/reactor && maraca publish)
(cd crates/net && maraca publish)

# 4. Publish the batteries-included umbrella
(cd crates/rattle_async && maraca publish)
```

## 2. `shed` (`Rattle.toml`)

- Root umbrella manifest: [`Rattle.toml`](../Rattle.toml)
- Standalone core manifest: [`crates/core/Rattle.toml`](../crates/core/Rattle.toml)

## 3. Bazel & `hiss` (`MODULE.bazel` + `BUILD.bazel`)

- Workspace module: [`MODULE.bazel`](../MODULE.bazel) (`bazel_dep(name = "rattle")`)
- Per-crate targets: `crates/{core,sync,executor,sim,reactor,net,rattle_async}/BUILD.bazel`
- Compatible with [`rattle-tools/setup-rattle`](https://github.com/rattle-tools/setup-rattle) (`--override_module=rattle=...`) and [`mikamika06/hiss`](https://github.com/mikamika06/hiss).
