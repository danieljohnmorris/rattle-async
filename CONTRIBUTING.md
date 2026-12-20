# Contributing to `rattle-async`

Thank you for contributing to `rattle-async`! Every crate in this repository follows strict Rattle & AnTT formal verification engineering standards so downstream users can rely on zero-C, `0 axioms` / `0 holes` proofs and `maraca.dev` server-side verification.

## Hard Engineering Rules

1. **Plain `.rt` crate roots only** — never add `.rs` files.
2. **Every crate `<= 1,000 LOC`** — enforced automatically by `python3 scripts/ci_check.py`. Split cohesive functionality into a focused crate rather than bloating an existing crate.
3. **Zero `unsafe` pinning** — use Rattle's native `pin` fields (`pin inner: F`, `&pin mut self`). `Pin::new_unchecked` and `get_unchecked_mut` are banned.
4. **Zero `Waker::from_raw` / `RawWaker`** — implement `core::task::Task` directly on a 1-word `Arc<...>` handle with exact `Task::id()`.
5. **Zero `async fn` in traits** — use `poll_*(&pin mut self, cx: &mut Context<'_>, ...)` with `ghost` contract members and free `async fn` helpers.
6. **Zero C code & zero FFI axioms** — all base crates must remain compatible with stock Rattle `0.1.0` so `maraca publish` passes with `VERIFIED: yes`.
7. **Zero proof cheating** — never add `axioms`, `sorry`, `admit`, `postulate`, or weaken postconditions / strengthen `requires` to silence a proof failure. Every new proved kernel MUST include automated negative mutation tests in `scripts/prove.py` proving mutated invariants are rejected by AnTT with zero binary emitted.

## Local Verification Checklist

Before opening a pull request, run:

```bash
# 1. Static guardrails (LOC <= 1,000, manifests, banned tokens, .rt roots)
python3 scripts/ci_check.py

# 2. All 6 AnTT kernels + 18 negative mutation tests
python3 scripts/prove.py --suite all --target arm64-macos --negative
python3 scripts/prove.py --suite all --target aarch64-linux --negative
python3 scripts/prove.py --suite all --target x86_64-linux --negative

# 3. Runtime parity, 6-mode & 1,000-connection stress suites
python3 scripts/build.py tests/test_v04_tokio_parity.rt --layers full -o build/test_v04_tokio_parity && ./build/test_v04_tokio_parity
python3 scripts/build.py tests/test_six_modes.rt --layers full -o build/test_six_modes && ./build/test_six_modes
```

## Pull Request Style

- Keep PRs focused and atomic with clear commit messages.
- Include the exact command output of `scripts/ci_check.py`, `scripts/prove.py`, and relevant runtime tests in your PR description.
- All contributions are licensed under Apache-2.0.
