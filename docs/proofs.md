# Formal verification

`rattle-async` puts its core concurrency state machines and bounds checks in pure `#![total]` functions proved with Rattle's native theorem prover (AnTT). The live runtime crates call those proved functions directly rather than duplicating the logic.

All 7 kernels pass `rattle theorem` and `rattle verdict` with `0 axioms` and `0 holes` across `arm64-macos`, `aarch64-linux`, and `x86_64-linux`.

## AnTT verification kernels

| Kernel | Target file | Properties proved | Live runtime callers | Verdicts | Negative mutations |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `core` | `crates/core/tests/verify_core.rt` | 6-state task lifecycle (single-poller exclusivity, no lost wakeups, terminal finality), power-of-two ring math, timer wheel math | `executor`, `sync`, `reactor` | 3/3 | 3/3 rejected |
| `sync` | `crates/sync/tests/verify_sync.rt` | `oneshot` single delivery, bounded `mpsc` FIFO and close invariants, `Semaphore` permit conservation, `Notify` broadcast epoch | `crates/sync` | 3/3 | 3/3 rejected |
| `uring` | `crates/uring/tests/verify_uring.rt` | 4-state `io_uring` in-flight DMA buffer ownership (cancelling a future never frees the buffer before the kernel CQE returns) | `crates/uring` | 3/3 | 3/3 rejected |
| `scale` | `crates/reactor/tests/verify_scale.rt` | Generational `Slab` ABA epoch safety, 64-slot hashed timer wheel placement, bounded deque invariants | `crates/reactor` | 3/3 | 3/3 rejected |
| `channels` | `crates/channels/tests/verify_channels.rt` | `broadcast` lag and cursor wraparound, `watch` version monotonicity, `AsyncRwLock` reader/writer exclusivity | `crates/channels` | 3/3 | 3/3 rejected |
| `laws` | `crates/core/tests/verify_runtime_laws.rt` | LIFO slot starvation cap (`<= 3`), half-steal batch conservation, bounded blocking pool permit cap, cooperative poll budget (`128`) yield guarantee | `executor`, `net`, `channels` | 3/3 | 3/3 rejected |
| `dns` | `crates/dns/tests/verify_dns.rt` | RFC 1035 compression-pointer cycle impossibility (`target_off < cur_off && hops < 16`), label/QNAME bounds, RR `RDLENGTH` bounds, TXID/`QR=1` authenticity, bounded CNAME chain hops (`<= 8`) | `crates/dns` | 3/3 | 4/4 rejected |

Total: 21/21 target verdicts (`0 axioms`, `0 holes`), 22/22 non-dead negative invariant mutations rejected with zero binary emitted, and 7/7 `aarch64-linux` static-PIE proof binaries executed in `FROM scratch` Linux containers with `0` ARMv8.1 LSE opcodes.

## Negative mutation testing

Every negative mutation injects a deliberate bug into a temporary copy of the kernel, ensures the mutated file still parses cleanly, and verifies that `rattle theorem` fails specifically on the broken contract with zero binary emitted.

## Reproducing locally

```sh
# Run all 7 kernels and all 22 negative mutations
python3 scripts/prove.py --suite all --target arm64-macos --negative
python3 scripts/prove.py --suite all --target aarch64-linux --negative
python3 scripts/prove.py --suite all --target x86_64-linux --negative

# Verify static-PIE ELF64 and zero ARMv8.1 LSE opcodes on aarch64-linux binaries
python3 scripts/check_aarch64_elf.py build/rattle_async_verify_core-aarch64-linux
```
