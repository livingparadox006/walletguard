# WalletGuard — Project Report

**Project**: `walletguard` · Python 3.11+ · stdlib-first · local-first
**Date**: Dec 11, 2026 · **Status**: hardened, post-quantum witness layer added, 169/169 tests passing

---

## 1. What it is

WalletGuard is a pre-sign transaction guard for Bitcoin: every transaction is decoded and evaluated by 18 deterministic rules before it can be signed, the AI only explains findings (it has zero authority over verdicts), and a 24-hour panic lock freezes signing when compromise is detected. Everything runs locally against a mock chain (mainnet hard-refused), with a hash-chained audit log and a liquid-glass web UI (Dashboard, Live Simulator, Wallet).

Differentiator: deterministic and explainable, not black-box ML. A pre-sign guard with a panic lock does not exist as a maintained open-source project on GitHub in this form.

---

## 2. Current status snapshot

| Check | Result |
|-------|--------|
| Test suite | 169/169 passing (~3.7 s), no expected failures |
| File permissions | `data/` 0700, `walletguard.db` 0600, `data/keys/` 0700, key blobs 0600 |
| Manifest | regenerated, 97 entries, app-tamper check consistent |
| Live server probes | pages `/`, `/sim`, `/wallet` → 200; traversal → 404; no `Access-Control-Allow-Origin`; evil `Host` → 400; `POST /api/db/reset` without token → 403; `/api/sim/*` without dev mode → blocked; `/api/alerts` → 200 |
| Compile check | `compileall` clean |

---

## 3. Architecture

| Layer | Modules | Role |
|-------|---------|------|
| CLI | `walletguard.py` | scan, verify-audit, sim, demo, db reset, manifest |
| HTTP API | `app/main.py`, `app/db.py`, `app/config.py` | local server on 127.0.0.1:8091, token-gated mutations, static pages |
| Core engine | `core/engine.py`, `core/rules/` (21 rules), `core/state.py`, `core/audit.py` | rule evaluation, max-severity verdict, lockdown state machine, hash-chained audit |
| Decoders | `core/tx.py`, `core/psbt.py`, `core/varint.py`, `core/script.py`, `core/address.py`, `core/sats.py` | bounds-checked parsing of untrusted data |
| Wallet | `wallet/keys.py`, `wallet/build.py`, `wallet/sign.py`, `wallet/pq.py`, `wallet/clipboard.py` | key storage, PSBT building, signing choke point, PQ witness |
| Chain | `chain/mock.py` | mock regtest chain + faucet (10 tBTC/call) |
| Simulator | `sim/scenarios.py`, `sim/hostint.py` | 8 attack scenarios |
| Alerts | `alerts/` | dashboard, desktop, SMTP routing |
| UI | `static/` | liquid-glass pages with live polling |

---

## 4. Security posture: before → after

Four independent reviews (threat model, code quality, SAST, test coverage) were run, all findings were fixed, and the fixes were re-verified with tests and live probes.

### Fixed (verified)

| Finding | Before | After |
|---------|--------|-------|
| Path traversal in `/static/` | Key files, DB and source readable | realpath containment + extension allowlist → 404 |
| Lockdown bypass | `/api/db/reset`, `/api/sim/advance-clock`, scenarios reset LOCKDOWN→NORMAL | Gated behind `DEV_MODE` + Origin/Host/JSON/token checks; clock changes audited with actor `dev` |
| CORS/CSRF | `Access-Control-Allow-Origin: *`, no checks | Wildcard removed; Host/Origin validation; per-session token (0600) for mutations |
| Key storage | XOR, hardcoded passphrase, 0644 | Authenticated `v2‖salt‖nonce‖ct‖HMAC`, per-install passphrase, 0600/0700, legacy migration, tamper detected |
| Signing choke point | Public stateless primitive; `sign_tx` unused; signing always blocked | Private capability-gated primitive; clean txs sign; nonce consumed atomically; replay/NULL nonce rejected |
| Decoders | `IndexError` crashes, silent truncation, unbounded counts | `ValueError` with messages; canonical varints; PSBT count caps; sighash key `0x03`; version `0xFB` |
| Clearance | Failed open on corrupt timestamp; static salt; no lockout | Fails closed; per-install salt; constant-time compare; 5 attempts then exponential lockout |
| Rule errors | Downgraded to INFO (fail open) | HIGH "Rule error" (fail closed) |
| WG-004 foreign change | Could never fire on enriched txs | Fires via claim marker and implied-change value |
| Audit chain | Edits detected, tail deletion not | Edits and non-tail deletions detected; tail limitation documented |
| API/test surface | `/api/alerts` broken; `/api/tx/{id}/evaluate` crashed | Both fixed; `/api/test/*` consistently dev-gated |
| DB/log perms | 0644 | 0600 |

### Remaining limitations (honest)

- Key storage is obfuscation-grade, not a vault: the per-install passphrase lives beside the blobs. Production needs an OS keyring/HSM.
- The CSRF token is not local-process authentication: any process running as the user can read `data/server.token`.
- Audit tail truncation cannot be detected without an external anchor.
- Clearance is rate-limited and salted but still a recovery-code scheme; out-of-band confirmation would be stronger.
- The host-integrity manifest is self-referential (it lives next to the code it attests).
- Mock cryptography is documented: SHA-256 mock signatures, non-BIP32 derivation, mock chain. Mainnet is refused.

---

## 5. Post-quantum layer

Plan A implemented: hash-based Winternitz one-time signatures (w=8, SHA-256) as a parallel PQ witness.

- `wallet/pq.py`: `wots_keygen/sign/verify`, 34 chains × 32 B (1088 B pk/sig), checksum-protected digits, `seed_for_index` for per-index keys, persisted one-time index table `pq_ots` with fail-closed reuse (`OTSReuseError`).
- `wallet/sign.py`: after all gates, reserves a fresh index before signing, produces the PQ witness alongside the classical one, returns `pq_scheme/pq_pubkey/pq_address/pq_signature/pq_key_index`.
- `wallet/keys.py`: PQ master seed derived from the stored wallet secret.
- 3 new rules: WG-019 PQ one-time key reuse → CRITICAL · WG-020 legacy exposed-pubkey address → MEDIUM · WG-021 missing PQ witness → LOW.
- Verified: round-trip OK, tampered message/signature/wrong pk rejected, reuse refused, rules fire only on their contexts.
- Honest limits: one-time only, no Merkle tree yet (XMSS/LMS is the production path), pure-Python non-constant-time, `pq1…` is a demo address format, not BIP-360.

---

## 6. Test suite

169 tests across 18 files, ~3.7 s, stdlib `unittest` only:

| Area | Files |
|------|-------|
| Signing choke point | `test_sign.py` (15) |
| 18-rule matrix + fail-closed | `test_rules_matrix.py` (3) |
| Decoder fuzzing | `test_psbt_fuzz.py` (17), `test_tx_fuzz.py` (10) |
| HTTP API (traversal, CSRF, dev gating) | `test_api.py` (26) |
| Wallet building | `test_build.py` (8) |
| Key storage | `test_wallet.py` (9) |
| Clearance/lockout | `test_clearance.py` (13) |
| Audit chain | `test_audit_chain.py` (7) |
| Simulator scenarios | `test_scenarios.py` (2) |
| Post-quantum | `test_pq.py` (25) |
| Original suite | 34 tests preserved |

---

## 7. Repository hygiene

- `.gitignore` prompt-injection payload removed; runtime artifacts ignored.
- Permissions tightened (0700/0600).
- Duplicate presentation builders (`build_ppt_anna*.py`, `build_ppt.py`, `create_assets.py`) still clutter the root.
- No git repository initialized yet.

---

## 8. Roadmap

| Stage | Content |
|-------|---------|
| NOW | Hardened demo, 169 tests, PQ witness, liquid-glass UI, mock chain |
| NEXT | Signet integration, hardware wallet support, real PSBT storage, UI sign/broadcast routes |
| LATER | OS-keyring key storage, anchored audit chain, authenticated local API, Merkle-tree PQ (XMSS/LMS) |
| VISION | Default pre-sign safety layer for Bitcoin wallets |

---

## 9. Verdict

| Lens | Verdict |
|------|---------|
| Idea | Strong, differentiated, judge-friendly |
| Hackathon demo | Ready: all critical findings fixed and verified; runs offline in seconds |
| Production / real funds | Not yet: key storage and local-process trust need platform-backed guarantees |

WalletGuard has moved from "promising prototype with critical holes" to "hardened prototype whose security claims are backed by tests and verification." Remaining risks are architectural (platform trust, external anchoring) rather than implementation bugs.
