# Rattle Ecosystem Research & High-Impact Contribution Roadmap (`RA-028`)

> **Survey Date:** December 20, 2026 · **Data Sources:** Live GitHub API (`gh api` / `gh search`), inspected repository READMEs & manifests, and first-hand cross-target engineering from building [`danieljohnmorris/rattle-async`](https://github.com/danieljohnmorris/rattle-async) (`v0.1.0` & `v0.2.0`) and contributing [`xymoxy/rattle#4`](https://github.com/xymoxy/rattle/pull/4).
>
> **Executive Visual Summary:** [`docs/rattle-ecosystem-opportunities.pdf`](rattle-ecosystem-opportunities.pdf) (3-page visual brief).

---

## 1. Active Rattle Ecosystem Snapshot (Live GitHub Survey)

Rattle (`anthropics/rattle`) launched into explosive adoption (**20,942★**, **1,465 forks**, **260 open issues**). Within days, a distinct pattern emerged: **single-binary showcase applications** (`bob`, `andrewframes`, `opentick`) and **pure functional algorithm libraries** (`rattle-seeds`, `coilson` family) exploded first, while **cross-platform developer infrastructure, async networking protocols, and Apple Silicon/ARM64 tooling** remain dramatically underserved.

### 1.1 Compiler, Ports & Toolchains

| Repository | Stars / Forks | Last Push | Targets | Proof / Status | Notes |
|---|---:|---|---|---|---|
| [`anthropics/rattle`](https://github.com/anthropics/rattle) | **20,942★** / 1,465f | 2026-12-17 | `x86_64-linux` | Official compiler + AnTT prover | Bazel build; 4–6 hr bootstrap from source |
| [`RattleSolana/rattlec`](https://github.com/RattleSolana/rattlec) | 31★ / 0f | 2026-12-19 | Solana sBPF | Experimental compiler | Solana smart-contract compilation target |
| [`xymoxy/rattle`](https://github.com/xymoxy/rattle) | 5★ / 2f | 2026-12-19 | `arm64-macos`, `aarch64-linux`, `x86_64-linux` | Self-hosted native Apple Silicon | **Leading ARM64 fork**; includes `a6296342b` 12B↔16B epoll shim + our PR [`#4`](https://github.com/xymoxy/rattle/pull/4) (Darwin kqueue + non-blocking sockets) |
| [`jiayaoqijia/rattle-arm`](https://github.com/jiayaoqijia/rattle-arm) | 5★ / 0f | 2026-12-19 | `arm64-macos` | Community ARM64 port | Alternative Apple Silicon effort |
| [`mikamika06/rattle-wasm`](https://github.com/mikamika06/rattle-wasm) | 4★ / 1f | 2026-12-19 | `wasm32` | Unverified backend | Matches interpreter output in browser |
| [`rattle-tools/setup-rattle`](https://github.com/rattle-tools/setup-rattle) | 4★ / 0f | 2026-12-19 | `x86_64-linux` only | GitHub Action | Installs precompiled toolchain from [`rattle-toolchain`](https://github.com/rattle-tools/rattle-toolchain) (4★) |
| [`punnerud/rattle`](https://github.com/punnerud/rattle) | 3★ / 0f | 2026-12-20 | `arm64-macos` | WIP port | Small-program native macOS port |

### 1.2 Flagship Applications, Protocols & Verification Showcases

| Repository | Stars / Forks | Last Push | Domain | Proof Coverage | Why It Got Traction |
|---|---:|---|---|---|---|
| [`Bndrwe/bob`](https://github.com/Bndrwe/bob) | **1,210★** / 107f | 2026-12-20 | 3D path tracer | Memory-safe single binary | "One 1.08 MB file, zero deps" viral DX hook |
| [`Bndrwe/andrewframes`](https://github.com/Bndrwe/andrewframes) | **122★** / 9f | 2026-12-19 | Motion graphics engine | Pure Rattle rewrite | Clear visual output + benchmarkable showcase |
| [`RitOnchain/opentick`](https://github.com/RitOnchain/opentick) | **121★** / 12f | 2026-12-19 | TradingView alternative | Single native binary | Real end-user app, instant visual proof |
| [`ShuaixinHuang/sculta-rattle`](https://github.com/ShuaixinHuang/sculta-rattle) | 35★ / 2f | 2026-12-19 | AI-native 3D modeling | MCP integration | AI agent + native binary synergy |
| [`fatihuzuntas/rattle-anything`](https://github.com/fatihuzuntas/rattle-anything) | 23★ / 3f | 2026-12-19 | Porting workflow | Differential + AnTT | Workflow tool for porting existing code to Rattle |
| [`boracomet/rattly`](https://github.com/boracomet/rattly) | 21★ / 0f | 2026-12-19 | Gin-style HTTP/1.1 web | Unproved / early | Familiar ergonomics ("Gin for Rattle") draws stars fast |
| [`aeyakovenko/percolator-antt`](https://github.com/aeyakovenko/percolator-antt) | 10★ / 5f | 2026-12-19 | DeFi perps protocol | Functional AnTT proofs | High-stakes financial invariant proofs |
| [`BastianMIllan/rattlesnake`](https://github.com/BastianMIllan/rattlesnake) | 9★ / 0f | 2026-12-19 | Solana sBPF VM | Proved equal to formal spec | Equivalence proof against formal ISA semantics |
| [`jiayaoqijia/eth-rattle`](https://github.com/jiayaoqijia/eth-rattle) | 5★ / 0f | 2026-12-19 | Ethereum execution core | Proved no UB | High-value verification showcase |

### 1.3 Async Runtimes, Databases, Libraries & Package Tooling

| Category | Active Repositories | Target / Proof Reality |
|---|---|---|
| **Async Runtimes** | [`danieljohnmorris/rattle-async`](https://github.com/danieljohnmorris/rattle-async) (`v0.2.0`), [`chalfel/coil`](https://github.com/chalfel/coil), [`xuckless/ratio`](https://github.com/xuckless/ratio), [`KiwiPopLLC/rokio`](https://github.com/KiwiPopLLC/rokio) | **Only `rattle-async`** supports `arm64-macos` (`Kqueue`/`Poll`) + `aarch64-linux` (0 LSE) + `x86_64-linux`, ships zero-C dual-proved AnTT kernels (`core` + `sync`, 6/6 neg tests), `SimRuntime`, and a standalone zero-dep `rattle_async_core` traits crate. `coil`/`ratio`/`rokio` are `x86_64-linux` only (`ratio` requires C11 + FFI axioms). |
| **HTTP / Web / RPC** | [`chalfel/venom`](https://github.com/chalfel/venom), [`boracomet/rattly`](https://github.com/boracomet/rattly), [`KiwiPopLLC/raxum`](https://github.com/KiwiPopLLC/raxum), [`relationalproof/RattleWire`](https://github.com/relationalproof/RattleWire), [`relationalproof/akashi`](https://github.com/relationalproof/akashi), [`grandimam/fang`](https://github.com/grandimam/fang) | All HTTP/1.1 (+ WebSocket in `RattleWire`, proved radix router in `akashi`), all `x86_64-linux` bound. **Zero HTTP/2 (RFC 9113) or gRPC implementations exist.** |
| **TLS & Crypto** | [`apenugon/rattle-seeds`](https://github.com/apenugon/rattle-seeds) (`tls13`, `x25519`, `chacha20poly1305`, `ecdsa`, `x509`, `sha256`, `sha384`, `hmac` — 42 proved seeds!) | `rattle-seeds/tls13` is **100% AnTT-proved (0 axioms)**, but **blocking client-only** over `std::net::TcpStream`. **Zero async TLS 1.3 transports (`AsyncRead`/`AsyncWrite`) and zero TLS 1.3 servers exist!** |
| **Databases & Storage** | [`chalfel/fang`](https://github.com/chalfel/fang) (Postgres wire v3), [`KiwiPopLLC/rokio-postgres`](https://github.com/KiwiPopLLC/rokio-postgres), [`relationalproof/qedb`](https://github.com/relationalproof/qedb), [`relationalproof/parquet-rt`](https://github.com/relationalproof/parquet-rt), [`relationalproof/RattleKV`](https://github.com/relationalproof/RattleKV), [`ryogrid/JomoDB_rattle`](https://github.com/ryogrid/JomoDB_rattle) | Postgres drivers (`fang`, `rokio-postgres`) have **no functional AnTT proofs** and are locked to `x86_64-linux` runtimes. **No SQLite3 file-format driver exists.** |
| **Data Formats & Algos** | `apenugon/rattle-seeds` (`json`, `toml`, `gzip`, `lz4`, `tar`, `semver`, `uuid`, `utf8`, `crc32`, `elf_parse`), `iluebbe` (9 proved `coil*` crates: `coilson`, `coilregex`, `coilcsv`, `coildiff`, `coildate`, `coilmend`, `coilroute`, `coiltile`, `coilback`), [`relationalproof/rason`](https://github.com/relationalproof/rason), [`OnlyMyRailgun/rattle-roaringbitmap`](https://github.com/OnlyMyRailgun/rattle-roaringbitmap) | JSON/CSV/Regex/TOML/Base64 are **already well covered with AnTT proofs** — do **not** duplicate JSON! **CBOR, Protobuf, and CLI argument parsing remain completely empty.** |
| **Package Managers & DevX** | [`apenugon/maraca`](https://github.com/apenugon/maraca) (`maraca.dev`, `Seed.toml`), [`mikamika06/hiss`](https://github.com/mikamika06/hiss), [`mikamika06/rattleup`](https://github.com/mikamika06/rattleup), [`ohernandezdev/rattlekit`](https://github.com/ohernandezdev/rattlekit) (LSP), [`EuanSmith2/rattle-assure`](https://github.com/EuanSmith2/rattle-assure) (1★), [`dhruvildarji/rattle-audit`](https://github.com/dhruvildarji/rattle-audit), [`trapperl/guarantee-lab`](https://github.com/trapperl/guarantee-lab) | Fragmented across Bazel, `maraca.dev` (`Seed.toml`), and `hiss`. Proof-auditing tools exist as external checkers; **no in-crate property/fuzz testing library** exists. |
| **Curated Indexes** | [`lahavi/awesome-rattle`](https://github.com/lahavi/awesome-rattle) (6★), [`rattlelang/awesome-rattle`](https://github.com/rattlelang/awesome-rattle) (3★), [`rattle-community/rattle-lang.org`](https://github.com/rattle-community/rattle-lang.org) | High-leverage distribution channels — submitting PRs here drives immediate developer discovery. |

---

## 2. Concrete Compiler & Stdlib Gaps Inventory (Field-Tested)

Building and verifying `rattle-async v0.1.0` and `v0.2.0` across `arm64-macos`, `aarch64-linux`, and `x86_64-linux` surfaced **four concrete compiler/stdlib friction points** that affect every systems developer in Rattle today:

| Area | Specific Gap Observed | Current Status / Workaround | Upstream Contribution Opportunity |
|---|---|---|---|
| **1. Darwin (`arm64-macos`) Syscalls** | Missing `_kqueue`/`_kevent`, `ioctl_fionbio`, `setsockopt_reuseaddr`, `fcntl_getfl`, plus still-missing `TCP_NODELAY`, `SO_REUSEPORT`, `SO_NOSIGPIPE`, IPv6 (`AF_INET6`), `getaddrinfo` DNS, and `sendmsg`/`recvmsg`. | **Partially fixed in our PR [`xymoxy/rattle#4`](https://github.com/xymoxy/rattle/pull/4)** (`_kqueue`/`_kevent`, `FIONBIO`, `SO_REUSEADDR`, `fcntl_getfl`). Follow-up needed for `TCP_NODELAY` (eliminates macOS 40–100 ms delayed-ACK tail jitter!), `SO_NOSIGPIPE`, and DNS. | Follow-up PR `#5` to `xymoxy/rattle` adding `setsockopt_nodelay`, `setsockopt_reuseport`, and `SO_NOSIGPIPE` on Darwin sockets. |
| **2. `aarch64-linux` ABI & `io_uring`** | Unshimmed Linux `aarch64` uses 16-byte `epoll_event` (`data` at `+8`) while `x86_64-linux` uses 12-byte packed (`data` at `+4`). Fixed in `xymoxy/rattle` `a6296342b`, absent in older builds. Also `std::os::linux` lacks `io_uring_setup` / `io_uring_enter` / `io_uring_register` syscall wrappers. | `rattle-async` auto-probes 12B vs 16B at runtime; `OwnedRead`/`OwnedWrite` shipped in `v0.2.0` ready for `io_uring`. | Add pure-Rattle `io_uring_*` syscall intrinsics to `std::os::linux` (unlocks zero-C `io_uring` in `rattle-async v0.3`). |
| **3. Language & AnTT Ergonomics** | (a) AnTT forbids `requires`/`ensures` on trait `async fn` and rejects generic `async fn` bounded by traits with `async` methods; (b) `thread_local!` is `#[partial]` and breaks confined verified callers; (c) no unwinding (`SIGILL` on panic); (d) `--max-type-depth 128` limits deeply chained futures; (e) `rattle` `verdict` builds can take 60–95s cold logic-check per compiler version. | Worked around in `rattle-async` via `poll_*(&pin mut self)` + `ghost` members + free `async fn` helpers, explicit `Handle`, and cached `logic-cache/`. | Document canonical Rattle async patterns in `rattle-by-example` / `awesome-rattle`; publish `rattle_async_core` as the shared standard so library authors don't rediscover these walls. |
| **4. Prebuilt ARM64 CI & Packaging** | `rattle-tools/setup-rattle` ships **`x86_64-linux` only**. Apple Silicon (`arm64-macos`) and `aarch64-linux` developers face a 20+ minute bootstrap (or 4–6 hr cold Linux build). Package manifests are split across Bazel (`BUILD.bazel`), `maraca.dev` (`Seed.toml`), and `hiss`. | `rattle-async` ships all 3 manifest formats + cached `scripts/build.py`. | Contribute `arm64-macos` + `aarch64-linux` prebuilt release artifacts & CI matrix support to `xymoxy/rattle` / `rattle-tools/setup-rattle`. |

---

## 3. Ecosystem Building-Block Gap Matrix (10 Scored Candidates)

Each candidate is scored **1–5** across four axes (**Max = 20**):
- **Ecosystem Multiplier** — how many downstream Rattle apps & servers it directly unblocks
- **AnTT Proof Leverage** — how uniquely AnTT formal verification beats Rust ("why Rattle wins here")
- **Speed to `v0.1`** — inverse engineering effort to ship a proved, cross-target `v0.1.0`
- **Adoption & Star Potential** — developer pull, visual/security hook, and differentiation vs existing repos

| Rank | Missing Building Block | Existing Contenders (Verified Dec 2026) | Multiplier | AnTT Leverage | Speed to v0.1 | Adoption Potential | **Total (/20)** |
|---:|---|---|---:|---:|---:|---:|---:|
| **1** | **AnTT-Proved Async TLS 1.3 (`rattle-tls`)** (Client + Server over `rattle_async_core`) | `rattle-seeds/tls13` is blocking client-only; `coil` TLS is unverified client-only. **0 async TLS servers exist.** | 5.0 | 5.0 | 4.0 | 5.0 | **19.0** |
| **2** | **AnTT-Proved Async HTTP/2 + WebSockets (`rattle-h2`)** on `rattle_async_core` | `venom`/`rattly`/`RattleWire` are HTTP/1.1 `x86_64`-only. **0 HTTP/2 (RFC 9113) crates exist.** | 5.0 | 5.0 | 3.5 | 5.0 | **18.5** |
| **3** | **AnTT-Proved CLI Args + Config Parser (`rattle-cli`)** (`clap` for Rattle) | **ZERO CLI arg parsers exist anywhere in Rattle.** Every app hand-parses `env::args()`. | 5.0 | 4.0 | 5.0 | 4.5 | **18.5** |
| **4** | **Prebuilt `arm64-macos` + `aarch64-linux` Toolchain Action (`setup-rattle-arm64`)** | `rattle-tools/setup-rattle` is `x86_64-linux` only; `xymoxy/rattle#3` CI still open. | 5.0 | 2.0 | 4.5 | 4.5 | **16.0** |
| **5** | **AnTT-Proved Async PostgreSQL Driver (`rattle-pg`)** on `rattle_async_core` | `chalfel/fang` & `rokio-postgres` exist (unproved, `x86_64`-only, runtime-locked). | 4.5 | 4.5 | 3.5 | 3.5 | **16.0** |
| **6** | **Pure-Rattle Proved SQLite3 File-Format Driver (`rattle-sqlite`)** | `qedb` is a custom SQL engine, not SQLite3 compatible. No SQLite3 reader/writer exists. | 4.5 | 4.5 | 2.5 | 4.0 | **15.5** |
| **7** | **In-Crate Property/Fuzz + Contract-Mutation Harness (`rattle-prop`)** | `rattle-audit`/`rattle-assure` are external linters; no shrinking `proptest` + `SimRuntime` harness. | 4.0 | 4.5 | 4.0 | 3.0 | **15.5** |
| **8** | **Pure-Rattle `io_uring` Backend (`rattle-async v0.3` / `RA-029`)** | `ratio` uses C11 + FFI axioms; zero-C `io_uring` over `OwnedRead`/`OwnedWrite` is open. | 4.0 | 4.5 | 3.0 | 3.5 | **15.0** |
| **9** | **Proved CBOR (RFC 8949) / Protobuf Codec (`rattle-cbor`)** | JSON is crowded (`rattle-seeds/json`, `coilson`, `rason`), but binary RPC/IoT codecs are empty. | 3.5 | 4.5 | 4.5 | 2.5 | **15.0** |
| **10** | **Structured Tracing & OpenMetrics Telemetry (`rattle-trace`)** | None exist yet; needed once more production Rattle services deploy. | 3.5 | 3.0 | 4.5 | 3.0 | **14.0** |

---

## 4. Top 3 Recommended Next Projects (Concrete Repo Specs)

Building on top of `rattle-async` + `rattle_async_core` compounds value across the entire stack. Below are ready-to-execute specifications for our **Top 3** recommendations:

### Recommendation #1 (Highest Strategic & Security Impact): `danieljohnmorris/rattle-tls`
> **Tagline:** *A pure-Rattle, AnTT-verified Async TLS 1.3 (RFC 8446) client & server transport built over `rattle_async_core::{AsyncRead, AsyncWrite}`.*

- **Why Rattle Beats Rust Here:** TLS state-machine bugs (skipping `CertificateVerify`, early plaintext leakage, nonce reuse, downgrade confusion, record-length overflows — the historical root of OpenSSL/GnuTLS CVEs) are **exact finite-state + arithmetic invariants** that AnTT proves with `0 axioms` and `0 holes`!
- **Architecture (`<= 1,000 LOC` per crate, 3 targets: `arm64-macos`, `aarch64-linux`, `x86_64-linux`):**
  - `crates/tls_core` (`#![total]`, 0 OS deps, AnTT-proved): RFC 8446 client & server handshake FSM, transcript-hash state binding, 64-bit sequence-number monotonic nonce non-reuse proof (`seq < 2^64 - 1`, key-update before wrap), bounded record framing (`<= 16,384 B` plaintext / `16,640 B` ciphertext).
  - `crates/tls_crypto`: Pure-Rattle X25519 + ChaCha20-Poly1305 + HKDF-SHA256 + ECDSA P-256 / Ed25519 (interoperable with `apenugon/rattle-seeds` primitives via `Seed.toml` or self-contained zero-dep modules).
  - `crates/tls_async`: `TlsConnector`, `TlsAcceptor`, `TlsStream<S: AsyncRead + AsyncWrite>` — works seamlessly on `rattle-async` (`Kqueue`/`Epoll`/`Poll`), `SimRuntime` (deterministic handshake & MitM fault-injection testing with 0 wall sleeps!), and any future runtime adopting `rattle_async_core`.
- **Negative Proof Suite (4 mandatory mutations):** (1) allow app data before `Finished`, (2) skip `CertificateVerify` on server cert, (3) wrap AEAD sequence nonce without rekey/error, (4) accept oversized `> 16,384 B` TLS record.
- **Flagship Demo:** Cross-target HTTPS server (`rattle-async` + `rattle-tls`) verified live against `curl --tlsv1.3` and OpenSSL `s_client`, plus `SimRuntime` MitM tamper tests!
- **Timeline to `v0.1.0`:** ~4–6 days.

### Recommendation #2 (Highest Developer Ecosystem Pull): `danieljohnmorris/rattle-h2`
> **Tagline:** *Formally verified Async HTTP/2 (RFC 9113) + WebSocket (RFC 6455) server & client on `rattle_async_core`.*

- **Why Rattle Beats Rust Here:** HTTP/2 implementations suffer chronically from CVE-class protocol bugs — **CVE-2023-44487 (Rapid Reset)**, **flow-control window underflow/overflow**, **HPACK memory-bomb dynamic tables**, and **HTTP request smuggling**. AnTT can machine-check the RFC 9113 stream FSM, exact window arithmetic, HPACK bounded table eviction, and header-block validation with `0 axioms`.
- **Architecture (`<= 1,000 LOC` per crate):**
  - `crates/h2_core` (`#![total]`, AnTT-proved): 7-state RFC 9113 stream lifecycle (`Idle` → `Open` → `HalfClosed*` → `Closed`), stream-ID monotonicity, connection & per-stream window accounting (`<= 2^31 - 1`), bounded active-stream & reset-rate cap (provable Rapid-Reset bound), and HPACK dynamic table size invariant.
  - `crates/ws_core` (`#![total]`, AnTT-proved): RFC 6455 frame header/masking state machine + UTF-8 close-reason bounds.
  - `crates/h2_async`: Multiplexed `H2Server` & `H2Client` over any `S: AsyncRead + AsyncWrite` (`AsyncTcpStream` or `TlsStream<AsyncTcpStream>` via ALPN `h2`), tested deterministically with `SimRuntime` + live `h2load`/`curl --http2` interoperability!
- **Negative Proof Suite (4 mandatory mutations):** (1) illegal stream transition (`Closed -> Open`), (2) flow-control window overflow past `2^31 - 1`, (3) HPACK table exceeding `SETTINGS_HEADER_TABLE_SIZE`, (4) stream ID regression.
- **Timeline to `v0.1.0`:** ~5–7 days.

### Recommendation #3 (Fastest High-Multiplier Win — 1–2 Days!): `danieljohnmorris/rattle-cli`
> **Tagline:** *Zero-dependency, AnTT-verified `clap`-style CLI argument & subcommand parser for every Rattle binary (`arm64-macos`, `aarch64-linux`, `x86_64-linux`).*

- **Why Build It Now:** There is **zero** competition — not a single CLI parser exists in `rattle-seeds`, `iluebbe/coil*`, or `awesome-rattle`. Every single Rattle CLI (`bob`, `opentick`, `qedb`, `rattly`, `rattle-async` tools) re-invents ad-hoc `argv` loops.
- **Why Rattle Beats Rust Here:** AnTT proves that **parsing always terminates**, **flag collisions are impossible** (unique short/long names), **required args are guaranteed populated on `Ok`**, **unknown flags/missing values always return structured errors**, and **auto-generated `--help` covers 100% of registered flags** (`0 axioms`, `0 holes`).
- **Architecture (Single `<= 800 LOC` `#![total]` crate + `Seed.toml` / `Rattle.toml` / `BUILD.bazel`):**
  - Declarative `Command` / `Arg` builder (`--flag`, `-f`, `--opt=val`, `--opt val`, positionals, subcommands, `--` separator, env fallback, colored/plain `--help` and `--version`).
  - Instant publication to `maraca.dev` + PR to `lahavi/awesome-rattle` and `rattlelang/awesome-rattle`.
- **Timeline to `v0.1.0`:** **1–2 days** — immediate star/adoption catalyst while seeding `rattle-tls` right after!

---

## 5. Immediate Community Distribution Checklist

1. **Upstream Compiler Impact:** Track [`xymoxy/rattle#4`](https://github.com/xymoxy/rattle/pull/4) (Darwin `_kqueue`/`_kevent` + non-blocking sockets) and follow up with `TCP_NODELAY` + `SO_NOSIGPIPE`.
2. **Ecosystem Directories:** Open PRs listing `rattle-async v0.2.0` on [`lahavi/awesome-rattle`](https://github.com/lahavi/awesome-rattle), [`rattlelang/awesome-rattle`](https://github.com/rattlelang/awesome-rattle), and [`rattle-community/rattle-lang.org`](https://github.com/rattle-community/rattle-lang.org).
3. **`maraca.dev` Publication:** Publish `rattle_async_core` and `rattle_async` `0.2.0` seeds via [`docs/packaging.md`](packaging.md) once `maraca login` token is configured.
4. **Build Sequence:** Ship **`rattle-cli`** (2-day quick win, fills total ecosystem vacuum) → **`rattle-tls`** (flagship security moat over `rattle_async_core`) → **`rattle-h2`** (completes the verified async web/RPC stack on Rattle).
