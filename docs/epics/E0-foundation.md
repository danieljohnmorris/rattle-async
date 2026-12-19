# Epic E0 — Foundation, Cross-Target Harness & Public Repository

**Milestone:** M0 — Repo & Tooling
**Goal:** Establish a clean, developer-ready monorepo with reproducible build & AnTT formal verification drivers across all 3 targets (`arm64-macos`, `aarch64-linux`, `x86_64-linux`), upstream Bazel rules, and public GitHub repository `danieljohnmorris/rattle-async`.

---

## Ticket `RA-006`: Public Repo, Apache-2.0 License, Build/Prove Drivers & Bazel Skeletons

### User Story
As a Rattle developer (on Apple Silicon macOS or Linux), I want a zero-friction build and formal-proof CLI (`scripts/build.py`, `scripts/prove.py`) alongside standard Bazel files (`MODULE.bazel`, `BUILD.bazel`) so I can compile, prove, and cross-compile `rattle-async` in one command.

### Technical Specification
- Add Apache-2.0 `LICENSE` at repo root.
- Create `scripts/build.py`:
  - Wraps `/Users/dan/code/rattle/build/rattle build --unproved` (overridable via `--rattle-bin` / `$RATTLE_BIN`).
  - Supports `--target arm64-macos | aarch64-linux | x86_64-linux`, `--o3`, `--threads N`.
  - Automatically wires Rattle stdlib crates (`core`, `os`, `global`, `access`, `alloc`, `heap`, `std`) plus `rattle-async` workspace crates (`rattle_async_core`, `rattle_async_executor`, `rattle_async_reactor`, `rattle_async_net`, `rattle_async`) and target example/test root.
- Create `scripts/prove.py`:
  - Reuses the cached 42-library AnTT checked logic in `/Users/dan/code/rattle/build/logic-cache` (generating it via `rattle logic` if missing).
  - Runs `rattle theorem` + `rattle verdict` emitting verified binaries for `--target arm64-macos`, `--target aarch64-linux`, and `--target x86_64-linux`.
  - Supports `--negative-mutation <target> <old> <new>` to prove that mutating a contract or implementation causes AnTT to reject with exit code != 0 and emit no executable.
- Add upstream-compatible `MODULE.bazel` and `BUILD.bazel` files for every crate.
- Create public GitHub repo `danieljohnmorris/rattle-async` with topics `rattle`, `antt`, `async`, `formal-verification`, `arm64`, `systems-programming`.

### Acceptance Criteria
- [ ] `python3 scripts/build.py --smoke --target arm64-macos` compiles and runs natively (exit 0, `codesign -v -v` passes).
- [ ] `python3 scripts/build.py --smoke --target aarch64-linux` emits a valid static-PIE AArch64 ELF64.
- [ ] `python3 scripts/build.py --smoke --target x86_64-linux` emits a valid x86-64 ELF64.
- [ ] Public repository `https://github.com/danieljohnmorris/rattle-async` exists and has initial commits pushed on `main`.
