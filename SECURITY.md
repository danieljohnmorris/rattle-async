# Security Policy

## Verification boundary

`rattle-async` separates formally proved pure logic from partial runtime and OS syscall glue:

| Layer | Verification level | Notes |
| :--- | :--- | :--- |
| 7 `#![total]` AnTT kernels (`verify_core`, `verify_sync`, `verify_uring`, `verify_scale`, `verify_channels`, `verify_runtime_laws`, `verify_dns`) | Formally proved in AnTT (`0 axioms`, `0 holes`) | Checked across `arm64-macos`, `aarch64-linux`, and `x86_64-linux` (21/21 verdicts, 22 non-dead negative mutations). See [docs/proofs.md](docs/proofs.md). |
| Direct proof-to-code laws (`rattle_async_core::laws`, `lifecycle`, `ring`, `wheel`, `rattle_async_dns::laws`) | Formally proved and called live | Pure `#![total]` functions invoked directly by `executor`, `metrics`, `channels`, `sync`, `net`, `reactor`, `dns`, and `uring`. |
| 13 base crates on `maraca.dev` | Server-verified (`VERIFIED: yes`) | Stock Rattle `0.1.0` compatible, zero C, zero FFI axioms, every crate `<= 1,000 LOC`. |
| Executor, sync, and OS reactor glue (`#[partial]` / `#[unconfined]`) | Memory-safe Rattle + OS syscalls | Checked by Rattle's ownership, native `pin`, and confinement rules, plus tested live on macOS and Linux 6.12 Docker (`FROM scratch`, 0 LSE). OS kernels and thread scheduling remain in the TCB. |
| Optional `rattle_async_uring` (`crates/uring`) | Kernel-checked + proved DMA state machine | Uses owned `OwnedBuf` transfers for `LocalIoUring` and invokes AnTT-proved `uring_op_on_drop` / `uring_op_on_cqe` in `IoUringReactor` to prevent DMA use-after-free on cancelled operations. |

## Audit status

`rattle-async` has been reviewed with multi-round AI-assisted adversarial audits (`DeepSeek-V4.1-Flash-1214-Uncensored`), with all confirmed findings fixed and covered by tests (see [docs/security-audit-deepseek.md](docs/security-audit-deepseek.md)). It has not undergone an independent third-party human security audit.

## Supported versions

| Version | Supported |
| :--- | :--- |
| `0.8.x` | Yes |
| `0.7.x` | Security fixes only |
| `< 0.7.0` | No |

## Reporting a vulnerability

Report security issues privately via [GitHub Security Advisories](https://github.com/danieljohnmorris/rattle-async/security/advisories/new). For non-sensitive formal proof gaps, open an issue using the `Proof Gap` template.
