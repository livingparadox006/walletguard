# WalletGuard

A local-first Bitcoin transaction guard that inspects every transaction before it is
signed, explains the risk in plain language, and freezes signing for 24 hours when it
sees evidence of compromise.

One-liner: "Your wallet, but with a bodyguard that never sleeps and can't be sweet-talked."

## Threat model

### In scope
- Malicious or tampered transaction data (deterministic decode + 18 rules)
- Clipboard address substitution (known-address comparison + lookalike detection)
- Change-output redirection (change must derive from this wallet's key chain)
- Risky sighash flags (SIGHASH_NONE / SINGLE / ANYONECANPAY)
- Fee griefing / accidental overpay (fee rate vs rolling median)
- Debugger or ptrace attach (TracerPid in /proc/self/status)
- LD_PRELOAD / LD_AUDIT injection (environment + /proc/self/maps)
- App binary or config modified on disk (hash manifest, best-effort)
- Allowlist edited outside the app (checksum)
- Automated signing without a human (single-use UI nonce, 90 s TTL)
- Prompt injection through OP_RETURN or labels (model has zero authority)
- Rapid signing velocity (HIGH -> CRITICAL escalation)

### Partially in scope
- App tamper: detected, not prevented (see honest framing below)

### Out of scope
- Stolen seed phrase
- Root / OS-level compromise
- Exchange or counterparty compromise
- Social engineering the user
- Reversing a broadcast transaction

## Honest framing

The 24-hour lock is a guardrail for a user under active attack — a brake, not a vault.
An attacker with your seed phrase can still spend elsewhere; WalletGuard cannot stop that.
It buys time and makes automated theft noisy.

## Architecture

Signing boundary (choke point):

```
wallet UI -> build PSBT -> decode -> rule engine -> verdict
    |                          |            |             |
paste capture                  |      host integrity      |
(clipboard)                    |      checks              |
                               v            v             v
                          findings      CRITICAL?   risk state machine
                               |            |        (NORMAL/SUSPICIOUS/LOCKDOWN)
                               +------------+---> state
sign.py  <-- assert_signing_allowed() <-- state
(ONLY signature path)
```

`wallet/sign.py` is the only module that can produce a signature. It begins with
`state.assert_signing_allowed()` then `engine.evaluate()`. An invariant test enumerates
every HTTP route and CLI command and proves none can sign during LOCKDOWN.

Components: `core/`, `wallet/`, `chain/`, `alerts/`, `explain/`, `sim/`, `app/`,
`static/`, `tests/`.

## Post-quantum layer

WalletGuard adds a **parallel post-quantum witness** behind the same signing choke
point. The design is deliberately crypto-agile: the guard sits above the signing
primitive, so it protects whichever scheme is in use.

- **Scheme:** Winternitz one-time signatures (WOTS-like), `w=8`, SHA-256.
  34 hash chains (32 message digits + 2 checksum digits), 1088-byte public key and
  signature. Implementation: `wallet/pq.py`; integration: `wallet/sign.py`.
- **Key derivation:** the WOTS seed comes from the stored wallet secret
  (`wallet/keys.py`), with per-index keys derived by HMAC so every signature uses a
  fresh one-time key.
- **One-time enforcement:** the index is committed to the `pq_ots` table *before*
  signing; reuse raises `OTSReuseError` (fail closed). WOTS keys must never sign twice.
- **PQ rules:** `WG-019` one-time key reuse (CRITICAL), `WG-020` legacy exposed-pubkey
  address (MEDIUM), `WG-021` missing PQ witness (LOW).
- **Tests:** `tests/test_pq.py` (25 tests).

Honest limits: this is demo-grade. There is no Merkle tree yet (the production path is
XMSS/LMS), the `pq1…` identity is a demo format and **not** BIP-360/P2QRH, and the
implementation is pure Python and not constant-time. Our current witness is
hash-based, which is the family NIST standardized as **SLH-DSA (FIPS 205, from
SPHINCS+)**; for key establishment and primary signatures the ecosystem standard is
**ML-KEM (FIPS 203)** and **ML-DSA (FIPS 204)**. As with any PQ migration, add new
schemes in hybrid mode alongside existing cryptography, then migrate once validated.

## Quick start

```
cd ~/walletguard
export WALLETGUARD_NETWORK=regtest
export WALLETGUARD_DEV=1
python3 walletguard.py serve
# open http://127.0.0.1:8091
```

Or use the scripts: `./run.sh`, `./start.sh`, `./stop.sh`.

## Configuration (environment variables)

| Variable | Default | Notes |
|---|---|---|
| WALLETGUARD_PORT | 8091 | |
| WALLETGUARD_DB | data/walletguard.db | |
| WALLETGUARD_NETWORK | regtest | only regtest/testnet/signet |
| WALLETGUARD_LOCKDOWN_HOURS | 24 | |
| WALLETGUARD_CLEARANCE_MINUTES | 15 | |
| WALLETGUARD_OUTFLOW_PCT | 10 | |
| WALLETGUARD_OUTFLOW_ABS_SATS | 50000000 | |
| WALLETGUARD_FEE_SPIKE_SAT_VB | 5 | |
| WALLETGUARD_SMTP_MODE | file | file writes .eml |
| WALLETGUARD_SMTP_HOST | (unset) | |
| WALLETGUARD_SMTP_PORT | 587 | STARTTLS |
| WALLETGUARD_SMTP_USER/PASS | (unset) | never logged |
| WALLETGUARD_EMAIL_TO | (unset) | |
| WALLETGUARD_EMAIL_MIN_SEVERITY | HIGH | |
| WALLETGUARD_LLAMA_URL | http://127.0.0.1:8081 | |
| WALLETGUARD_MODEL | Qwen2.5-1.5B-Instruct-Q4_K_M.gguf | |
| WALLETGUARD_DEV | 0 | enables sim + clock advance |

## CLI reference

```
walletguard serve                 # run the app
walletguard scan <tx.json|psbt>   # offline verdict, no server needed
walletguard verify-audit          # walk the hash chain
walletguard sim <scenario>        # stage an attack
walletguard sim advance-clock 24h # dev: demonstrate expiry
walletguard demo                  # full scripted storyline
walletguard manifest              # regenerate data/manifest.json
walletguard db-reset              # wipe and reseed
```

## API reference (summary)

See project info for full list. Key endpoints:
- GET /api/health, GET /api/state
- POST /api/state/clearance
- POST /api/sim/{scenario} (dev only)
- GET /api/audit, GET /api/audit/verify

## Testing

```
python -m unittest discover -s tests
```

## Key hygiene

Regtest keys only. Keys stored scrypt-encrypted on disk. Mainnet is hard-refused in
code. Do not reuse these patterns for real funds.

## Storage requirements

No blockchain download. Minimum ~2 MB to start; typical ~20-50 MB; worst ~450 MB.
Models and vendor are symlinked from ~/foreshadow (not copied).

## Known risks

| Risk | Impact | Mitigation |
|---|---|---|
| Clipboard capture depends on UI | Attack via another app bypasses detection | Signing still gated by nonce and host checks |
| 24h lock bypassable by restoring seed elsewhere | Containment gap | Documented; only hard defence is hardware wallet |
| Hash manifest detects but doesn't prevent tampering | False confidence | Stated plainly in UI and README |
| Mock chain lacks reorg/mempool realism | Bugs in live mode | Adapter interface kept thin |
| LLM injection surface | Bad advice shown to user | Model has no authority; fenced input; injection test |
| SMTP credentials in env | Leakage | Never logged; .eml file mode by default |
| Regtest keys on disk | Teaches bad habits | scrypt at rest, mainnet hard-refused, README section |
| notify-send unavailable here | Desktop channel looks broken | Fallback to log + in-page toast |

## Open questions

1. Project name (default walletguard).
2. Thresholds are reasonable but arbitrary.
3. Regtest keys: real keys vs watch-only.

## Manifest

`data/manifest.json` contains SHA-256 of every `.py` and static asset. Regenerate
with `walletguard manifest` or `python3 tools/gen_manifest.py`.
