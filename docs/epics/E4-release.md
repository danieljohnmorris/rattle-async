# Epic E4 — Packaging, Documentation & Public `v0.1.0` Release

**Milestone:** M4/M5 — Packaging & Release
**Goal:** Ship clean manifests for Bazel, `shed` (`Rattle.toml`), and `maraca.dev` (`maraca.toml`), record real verified gate measurements & binary footprints in `README.md`, sync `PM_BOARD.md` + `docs/pm-board.html`, and publish `v0.1.0` on `danieljohnmorris/rattle-async`.

---

## Ticket `RA-020`: Packaging Manifests, Measured Benchmarks & `v0.1.0` Tag

### Acceptance Criteria
- [ ] `BUILD.bazel` / `MODULE.bazel` present and consistent with all crate sources/deps.
- [ ] `Rattle.toml` (`shed`) and `maraca.toml` (for `rattle_async_core` and `rattle_async`) present and valid.
- [ ] `README.md` documents exact quickstart commands, binary sizes, AnTT verdict output (`0 axioms, 0 holes`), negative proof test results, and cross-target test output across `arm64-macos`, `aarch64-linux`, and `x86_64-linux`.
- [ ] `PM_BOARD.md` and `docs/pm-board.html` reflect all completed tickets.
- [ ] Clean git commit history pushed to `https://github.com/danieljohnmorris/rattle-async` with annotated tag `v0.1.0`.
