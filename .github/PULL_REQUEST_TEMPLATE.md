## Summary
<!-- Describe what this PR changes and why. -->

## Verification Checklist
- [ ] Plain `.rt` crate roots only (no `.rs` files)
- [ ] Every crate strictly `<= 1,000 LOC` (`python3 scripts/ci_check.py`)
- [ ] Zero `unsafe` pinning, zero `Waker::from_raw`, zero `async fn` in traits, zero C code
- [ ] Zero proof cheating (`0 axioms`, `0 holes`, negative mutation tests pass)
- [ ] Stock Rattle `0.1.0` / `maraca.dev` compatibility preserved on all base crates

## Real Command Output
```text
<!-- Paste output of ci_check.py, prove.py, and runtime tests here -->
```
