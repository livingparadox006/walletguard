"""Post-quantum witness layer: Winternitz one-time signatures (WOTS-like).

This is a *hash-based* signature scheme built only on SHA-256 and HMAC-SHA256,
so its security does not rest on integer factorisation or discrete logs.  It is
a demo-grade Plan A implementation for WalletGuard, not a production scheme.

Parameters
----------
- ``n = 32``   : hash output size in bytes (SHA-256)
- ``w = 8``    : bits per Winternitz digit (chain length ``2**8 - 1 = 255``)
- ``len1 = 32``: message digits, one per SHA-256 digest byte
- ``len2 = 2`` : checksum digits (``sum(255 - d)`` fits in 16 bits)
- ``len = 34`` : hash chains in total; public key / signature = 34 * 32 B

Key derivation (deterministic, for tests)::

    sk_i = HMAC-SHA256(seed, b"sk" + i_be32)
    pk_i = H^255(sk_i)
    sig_i = H^digit(sk_i)

Verification recomputes the digits from ``sha256(message)`` plus the checksum
and checks ``H^(255 - digit)(sig_i) == pk_i`` for every chain.

Honest security tradeoffs
-------------------------
- **One-time only.**  Reusing one WOTS key for two different messages leaks
  enough of the chains to forge signatures.  Every signature therefore
  consumes a fresh index (``reserve_next_index``) *before* signing; a consumed
  index is refused with :class:`OTSReuseError`.  Index bookkeeping is only as
  durable as the wallet database (a restored backup can roll it back), so
  production deployments need a monotonic, tamper-evident counter.
- **No Merkle tree.**  Each index derives an independent one-time keypair and
  there is no authentication path binding them to a single root public key.
  The production path is XMSS/LMS-style: a Merkle tree over one-time keys with
  a root public key and per-signature authentication paths.
- **Demo address format.**  :func:`pq_address` is ``"pq1"`` + the first 20
  bytes of ``sha256(pk)`` in hex.  It is *not* a Bitcoin address, is not
  decodable by ``core.address`` (which is intentionally left untouched), and
  is not the BIP-360 / P2QRH proposal.  It exists only to display a stable PQ
  identity in this demo.
- Pure-Python, not constant-time, and the mock classical witness remains the
  only part that Bitcoin script would understand.  This module adds a parallel
  PQ witness; it does not change Bitcoin consensus behaviour.
"""
from __future__ import annotations

import hashlib
import hmac
import sqlite3
from datetime import datetime, timezone

# ---------------------------------------------------------------------------
# Parameters
# ---------------------------------------------------------------------------
N = 32               # hash output bytes (SHA-256)
W = 8                # Winternitz digit width in bits
CHAIN_MAX = (1 << W) - 1  # 255
LEN1 = 32            # message digits
LEN2 = 2             # checksum digits
LEN = LEN1 + LEN2    # 34 chains
PK_LEN = LEN * N     # 1088 bytes
SIG_LEN = LEN * N    # 1088 bytes

SCHEME_NAME = "wots-sha256-w8"


class OTSReuseError(Exception):
    """Raised when a one-time signature key index is used twice."""


# ---------------------------------------------------------------------------
# Primitives
# ---------------------------------------------------------------------------
def _as_bytes(value) -> bytes | None:
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value)
    return None


def _sk(seed: bytes, i: int) -> bytes:
    """Private chain start: HMAC-SHA256(seed, "sk" || i_be32)."""
    return hmac.new(seed, b"sk" + i.to_bytes(4, "big"), hashlib.sha256).digest()


def _hash_chain(value: bytes, steps: int) -> bytes:
    """Apply SHA-256 ``steps`` times (H^0 is the identity)."""
    for _ in range(steps):
        value = hashlib.sha256(value).digest()
    return value


def _digits(message: bytes) -> list[int]:
    """Message digest bytes followed by the 2-byte big-endian checksum."""
    digest = hashlib.sha256(message).digest()
    digits = list(digest)
    checksum = sum(CHAIN_MAX - d for d in digits)
    digits.extend(checksum.to_bytes(LEN2, "big"))
    return digits


# ---------------------------------------------------------------------------
# WOTS keygen / sign / verify
# ---------------------------------------------------------------------------
def wots_keygen(seed: bytes) -> bytes:
    """Derive the 1088-byte public key: 34 chains, each H^255(sk_i)."""
    seed = _as_bytes(seed)
    if not seed:
        raise ValueError("seed must be non-empty bytes")
    out = bytearray()
    for i in range(LEN):
        out.extend(_hash_chain(_sk(seed, i), CHAIN_MAX))
    return bytes(out)


def wots_sign(seed: bytes, message: bytes) -> bytes:
    """Sign ``message`` with the one-time key derived from ``seed``.

    The returned 1088-byte signature is ``H^digit(sk_i)`` per chain.  The
    caller is responsible for never reusing this (seed, key) pair.
    """
    seed = _as_bytes(seed)
    message = _as_bytes(message)
    if not seed:
        raise ValueError("seed must be non-empty bytes")
    if message is None:
        raise TypeError("message must be bytes-like")
    out = bytearray()
    for i, digit in enumerate(_digits(message)):
        out.extend(_hash_chain(_sk(seed, i), digit))
    return bytes(out)


def wots_verify(pk: bytes, message: bytes, sig: bytes) -> bool:
    """Return True iff ``sig`` is a valid WOTS signature of ``message`` for ``pk``.

    Malformed input (wrong type or length) returns False instead of raising.
    """
    pk = _as_bytes(pk)
    message = _as_bytes(message)
    sig = _as_bytes(sig)
    if pk is None or message is None or sig is None:
        return False
    if len(pk) != PK_LEN or len(sig) != SIG_LEN:
        return False
    ok = True
    for i, digit in enumerate(_digits(message)):
        chain = _hash_chain(sig[i * N:(i + 1) * N], CHAIN_MAX - digit)
        ok = hmac.compare_digest(chain, pk[i * N:(i + 1) * N]) and ok
    return ok


def pq_address(pk: bytes) -> str:
    """Demo PQ identity: "pq1" + first 20 bytes of sha256(pk) in hex.

    Not a Bitcoin address and not BIP-360; see the module docstring.
    """
    pk = _as_bytes(pk)
    if pk is None:
        raise TypeError("pk must be bytes-like")
    return "pq1" + hashlib.sha256(pk).hexdigest()[:40]


def seed_for_index(master_seed: bytes, index: int) -> bytes:
    """Derive the one-time key seed for ``index`` from a master seed.

    ``wots_keygen(seed)`` stays exactly as specified; index separation is done
    one level up so every index is an independent one-time keypair.
    """
    master_seed = _as_bytes(master_seed)
    if not master_seed:
        raise ValueError("master_seed must be non-empty bytes")
    if not isinstance(index, int) or isinstance(index, bool) or index < 0:
        raise ValueError(f"index must be a non-negative integer, got {index!r}")
    return hmac.new(
        master_seed, b"wots-index" + index.to_bytes(8, "big"), hashlib.sha256
    ).digest()


# ---------------------------------------------------------------------------
# One-time index tracking (persisted in the wallet SQLite database)
# ---------------------------------------------------------------------------
_INDEX_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS pq_ots (
    key_id TEXT NOT NULL,
    idx INTEGER NOT NULL,
    used_at TEXT NOT NULL,
    PRIMARY KEY (key_id, idx)
)
"""


def ensure_index_table(conn) -> None:
    """Create the one-time index table on demand (no app/db.py schema change)."""
    conn.execute(_INDEX_TABLE_SQL)


def used_indices(conn, key_id: str) -> list[int]:
    ensure_index_table(conn)
    rows = conn.execute(
        "SELECT idx FROM pq_ots WHERE key_id=? ORDER BY idx", (key_id,)
    ).fetchall()
    return [int(r[0]) for r in rows]


def next_index(conn, key_id: str) -> int:
    ensure_index_table(conn)
    row = conn.execute(
        "SELECT COALESCE(MAX(idx), -1) FROM pq_ots WHERE key_id=?", (key_id,)
    ).fetchone()
    return int(row[0]) + 1


def reserve_index(conn, key_id: str, index: int) -> int:
    """Mark ``(key_id, index)`` consumed; raise OTSReuseError if already used.

    The row is committed before any signature is produced, so a crash after
    this point burns the index instead of risking a reuse.
    """
    if not isinstance(index, int) or isinstance(index, bool) or index < 0:
        raise ValueError(f"index must be a non-negative integer, got {index!r}")
    ensure_index_table(conn)
    now = datetime.now(timezone.utc).isoformat()
    try:
        conn.execute(
            "INSERT INTO pq_ots (key_id, idx, used_at) VALUES (?,?,?)",
            (key_id, index, now),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.rollback()
        raise OTSReuseError(
            f"one-time signature key {key_id!r} index {index} was already used; "
            "WOTS keys must never sign twice"
        )
    return index


def reserve_next_index(conn, key_id: str) -> int:
    """Reserve and return the next unused index for ``key_id``.

    A concurrent reservation of the same index loses the INSERT race and is
    refused (fail closed) rather than reusing the key.
    """
    return reserve_index(conn, key_id, next_index(conn, key_id))
