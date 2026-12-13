"""Signing choke point. Only module that produces signatures.

Plan A adds a post-quantum witness on top of the existing classical mock
witness: after every gate passes, a WOTS one-time signature (wallet/pq.py) is
produced over the same payload and returned alongside the classical signature.
The classical witness is unchanged; nothing here changes Bitcoin consensus.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from core.address import decode_address
from core.engine import max_severity
from core.rules.registry import evaluate
from core.state import StateMachine
from wallet.keys import pq_seed_for_wallet
from wallet.pq import (
    OTSReuseError,  # noqa: F401  (re-exported: callers of sign_tx may catch it)
    SCHEME_NAME as PQ_SCHEME,
    pq_address,
    reserve_next_index,
    seed_for_index,
    wots_keygen,
    wots_sign,
)


class SigningNotAllowed(Exception):
    pass


class NonceInvalid(Exception):
    pass


def assert_signing_allowed(sm: StateMachine):
    allowed, msg = sm.is_signing_allowed()
    if not allowed:
        raise SigningNotAllowed(msg)


_CAPABILITY_TOKEN = object()


class _SigningCapability:
    """Opaque, single-use proof that every signing gate has passed.

    Minted only by :func:`_mint_capability`, which is called from ``sign_tx``
    after the state machine, nonce, replay and severity checks. The class is
    private to this module so callers cannot construct one themselves.
    """

    __slots__ = ("tx_id", "payload", "_token", "_consumed")

    def __init__(self, tx_id: int, payload: str, token: object):
        self.tx_id = tx_id
        self.payload = payload
        self._token = token
        self._consumed = False

    def consume(self) -> str:
        if self._consumed:
            raise SigningNotAllowed("signing capability already used")
        self._consumed = True
        return self.payload


def _mint_capability(tx_id: int, payload: str) -> _SigningCapability:
    return _SigningCapability(tx_id, payload, _CAPABILITY_TOKEN)


def _produce_signature(capability: _SigningCapability) -> str:
    """Private signing primitive: only accepts a capability minted by sign_tx."""
    if (not isinstance(capability, _SigningCapability)
            or capability._token is not _CAPABILITY_TOKEN):
        raise SigningNotAllowed("signature production requires a signing capability")
    payload = capability.consume()
    # Mock signing primitive (regtest only). Returns a hex signature.
    return hashlib.sha256(("SIG:" + payload).encode()).hexdigest()


def _script_type_for(address: str | None) -> str:
    """Derive script type from an address; unknown addresses fail closed."""
    if not address:
        return "unknown"
    info = decode_address(address)
    return info["script_type"] if info else "unknown"


def _change_addresses(conn, wallet_id) -> set[str]:
    if wallet_id is None:
        return set()
    rows = conn.execute(
        "SELECT address FROM addresses WHERE wallet_id=? AND is_change=1",
        (wallet_id,),
    ).fetchall()
    return {r["address"] for r in rows}


def evaluate_tx(conn, tx_id: int, context: dict | None = None) -> tuple[list, str]:
    context = context or {}
    row = conn.execute("SELECT * FROM txs WHERE id=?", (tx_id,)).fetchone()
    if row is None:
        raise ValueError("tx not found")
    recipient = row["recipient"]
    tx = {
        "inputs": [],
        "outputs": [{
            "address": recipient,
            "value": row["amount_sats"],
            # WG-007 needs a real script type, not the "unknown" default.
            "script_type": _script_type_for(recipient),
            # Change info comes from the wallet key chain recorded for this tx.
            "is_change": bool(recipient and recipient in _change_addresses(conn, row["wallet_id"])),
        }],
        "fee_sats": row["fee_sats"],
        "recipient": recipient,
        "amount_sats": row["amount_sats"],
    }
    if row["feerate_sat_vb"] is not None:
        tx["feerate_sat_vb"] = row["feerate_sat_vb"]
    findings = evaluate(tx, context)
    # store findings
    now = datetime.now(timezone.utc).isoformat()
    conn.execute("DELETE FROM findings WHERE tx_id=?", (tx_id,))
    for f in findings:
        conn.execute(
            "INSERT INTO findings (tx_id, rule_id, rule_version, severity, message, evidence_json, created_at) "
            "VALUES (?,?,?,?,?,?,?)",
            (tx_id, f.rule_id, f.rule_version, f.severity, f.message,
             json.dumps(f.evidence), now),
        )
    conn.commit()
    # update tx verdict/severity
    sev = max_severity(findings)
    conn.execute("UPDATE txs SET verdict=?, severity=? WHERE id=?",
                 ("BLOCK" if sev in ("HIGH", "CRITICAL") else "ALLOW", sev, tx_id))
    conn.commit()
    return findings, sev


def sign_tx(conn, tx_id: int, nonce: str, context: dict | None = None,
            acknowledged: bool = False) -> dict:
    context = dict(context or {})
    row = conn.execute("SELECT * FROM txs WHERE id=?", (tx_id,)).fetchone()
    if row is None:
        raise ValueError("tx not found")
    # Replay guard: a signed transaction can never be signed again.
    if row["signed_at"] is not None:
        raise SigningNotAllowed("transaction already signed")
    # Nonce validation. Reject NULL on either side: None == None must not pass.
    stored_nonce = row["nonce"]
    if nonce is None or stored_nonce is None or stored_nonce != nonce:
        raise NonceInvalid("invalid nonce")
    exp = row["nonce_expires_at"]
    if exp:
        try:
            dt = datetime.fromisoformat(exp)
        except (ValueError, TypeError):
            raise NonceInvalid("bad nonce expiry")
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > dt:
            raise NonceInvalid("nonce expired")
    sm = StateMachine(conn)
    assert_signing_allowed(sm)
    # Hand the already-validated nonce to the rule engine so WG-011 sees the
    # same single-use token the signer checked (a default context must not
    # self-lock the wallet).
    context["signing_nonce"] = nonce
    context["nonce_valid"] = True
    findings, sev = evaluate_tx(conn, tx_id, context)
    # state update based on findings
    sm.on_findings(findings)
    # re-check signing allowed after state update
    allowed, msg = sm.is_signing_allowed()
    if not allowed:
        raise SigningNotAllowed(msg)
    if sev == "CRITICAL":
        raise SigningNotAllowed("CRITICAL finding: signing refused")
    if sev == "HIGH":
        # block, require cool-down
        raise SigningNotAllowed("HIGH finding: blocked, 15-min cool-down required")
    if sev == "MEDIUM" and not acknowledged:
        return {"status": "needs_acknowledgement", "findings": [f.to_dict() for f in findings],
                "severity": sev}
    # PQ witness (Plan A): reserve the one-time index BEFORE producing any
    # signature. A consumed index raises OTSReuseError and nothing is signed.
    # A burned index (failure after this point) is intentional: never reuse.
    pq_key_id, pq_master_seed = pq_seed_for_wallet(conn)
    pq_index = reserve_next_index(conn, pq_key_id)
    pq_seed = seed_for_index(pq_master_seed, pq_index)
    # produce signature: capability is minted only after every gate above
    payload = row["psbt_sha256"] or str(tx_id)
    capability = _mint_capability(tx_id, payload)
    sig = _produce_signature(capability)
    pq_pubkey = wots_keygen(pq_seed)
    pq_signature = wots_sign(pq_seed, payload.encode())
    now = datetime.now(timezone.utc).isoformat()
    # Consume the nonce atomically with signing; a concurrent/replayed call
    # updates zero rows and is rejected.
    cur = conn.execute(
        "UPDATE txs SET signed_at=?, raw_hex=?, nonce=NULL, nonce_expires_at=NULL "
        "WHERE id=? AND nonce=? AND signed_at IS NULL",
        (now, sig, tx_id, nonce),
    )
    if cur.rowcount != 1:
        conn.rollback()
        raise NonceInvalid("nonce already consumed or transaction signed")
    conn.commit()
    return {
        "status": "signed",
        "signature": sig,
        "tx_id": tx_id,
        # Post-quantum witness (demo WOTS; see wallet/pq.py for tradeoffs).
        "pq_scheme": PQ_SCHEME,
        "pq_pubkey": pq_pubkey.hex(),
        "pq_address": pq_address(pq_pubkey),
        "pq_signature": pq_signature.hex(),
        "pq_key_id": pq_key_id,
        "pq_key_index": pq_index,
    }
