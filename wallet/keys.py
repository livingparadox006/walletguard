"""Regtest wallet key management (regtest only).

Wallet secrets are stored on disk with authenticated encryption built from
stdlib primitives only:

    version (1 byte, 0x02) || salt (16) || nonce (16) || ciphertext (n) || tag (32)

- A passphrase is stretched with scrypt into 64 bytes: enc_key (32) and
  mac_key (32).  PBKDF2-HMAC-SHA256 is used if scrypt is unavailable.
- The ciphertext is the secret XORed with a keystream of
  HMAC-SHA256(enc_key, nonce || counter_be32) blocks (CTR mode).
- The tag is HMAC-SHA256(mac_key, version || salt || nonce || ciphertext)
  (encrypt-then-MAC) and is checked with hmac.compare_digest.

The passphrase comes from WALLETGUARD_KEY_PASSPHRASE when set, otherwise from
a per-install random secret kept at <store_dir>/.passphrase (0600).  Key blobs
and the install secret are written 0600 inside a 0700 directory.

Legacy blobs (16-byte salt || XOR(32-byte secret), no MAC) are still readable
and are transparently re-encrypted to the new format on first successful load.

The post-quantum (WOTS) signing seed is derived from the same stored wallet
secret with HMAC-SHA256 domain separation (:func:`derive_pq_seed`); it is never
written to disk on its own.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from datetime import datetime, timezone

from app.config import ALLOWED_NETWORKS, NETWORK
from core.address import bech32_encode


# ---------------------------------------------------------------------------
# On-disk format
# ---------------------------------------------------------------------------
MAGIC_VERSION = 0x02
SALT_LEN = 16
NONCE_LEN = 16
TAG_LEN = 32
HEADER_LEN = 1 + SALT_LEN + NONCE_LEN
MIN_BLOB_LEN = HEADER_LEN + 1 + TAG_LEN  # at least one byte of plaintext

# Legacy (pre-hardening) format: scrypt("walletguard", salt, 32) XOR secret.
LEGACY_SALT_LEN = 16
LEGACY_SECRET_LEN = 32
LEGACY_BLOB_LEN = LEGACY_SALT_LEN + LEGACY_SECRET_LEN

# KDF parameters (scrypt: 128 * n * r = 16 MiB of memory).
SCRYPT_N = 16384
SCRYPT_R = 8
SCRYPT_P = 1
PBKDF2_ITERATIONS = 600_000

PASSPHRASE_ENV = "WALLETGUARD_KEY_PASSPHRASE"
LEGACY_PASSPHRASE_ENV = "WALLETGUARD_LEGACY_PASSPHRASE"
INSTALL_SECRET_FILE = ".passphrase"

# The old hardcoded passphrase is kept ONLY to decrypt pre-existing legacy
# blobs during migration.  It is never used to write new blobs.  Override with
# WALLETGUARD_LEGACY_PASSPHRASE if an installation used a different one.
LEGACY_DEFAULT_PASSPHRASE = "walletguard"


def _hrp_for_network(network: str) -> str:
    return {"regtest": "bcrt", "testnet": "tb", "signet": "sb"}.get(network, "tb")


def _validate_network(network: str):
    if network not in ALLOWED_NETWORKS:
        raise ValueError(f"Network '{network}' not allowed. Mainnet is refused.")
    if network == "mainnet":
        raise ValueError("Mainnet refused.")


# ---------------------------------------------------------------------------
# Key derivation and authenticated encryption
# ---------------------------------------------------------------------------
def _derive_keys(passphrase: bytes, salt: bytes) -> tuple[bytes, bytes]:
    """Stretch a passphrase into (enc_key, mac_key)."""
    try:
        material = hashlib.scrypt(
            passphrase, salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=64
        )
    except (AttributeError, ValueError):
        # OpenSSL build without scrypt (or parameter rejected): slower but safe.
        material = hashlib.pbkdf2_hmac(
            "sha256", passphrase, salt, PBKDF2_ITERATIONS, dklen=64
        )
    return material[:32], material[32:]


def _keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    """HMAC-SHA256 in counter mode, used as the encryption keystream."""
    out = bytearray()
    counter = 0
    while len(out) < length:
        block = hmac.new(
            key, nonce + counter.to_bytes(4, "big"), hashlib.sha256
        ).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])


def _xor_bytes(data: bytes, key_stream: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(data, key_stream))


def _encrypt(secret: bytes, passphrase: bytes) -> bytes:
    salt = secrets.token_bytes(SALT_LEN)
    nonce = secrets.token_bytes(NONCE_LEN)
    enc_key, mac_key = _derive_keys(passphrase, salt)
    ciphertext = _xor_bytes(secret, _keystream(enc_key, nonce, len(secret)))
    header = bytes([MAGIC_VERSION]) + salt + nonce
    tag = hmac.new(mac_key, header + ciphertext, hashlib.sha256).digest()
    return header + ciphertext + tag


def _decrypt(blob: bytes, passphrase: bytes) -> bytes:
    salt = blob[1:1 + SALT_LEN]
    nonce = blob[1 + SALT_LEN:HEADER_LEN]
    ciphertext = blob[HEADER_LEN:-TAG_LEN]
    tag = blob[-TAG_LEN:]
    enc_key, mac_key = _derive_keys(passphrase, salt)
    expected = hmac.new(mac_key, blob[:-TAG_LEN], hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected):
        raise ValueError("key blob authentication failed (wrong passphrase or tampered file)")
    return _xor_bytes(ciphertext, _keystream(enc_key, nonce, len(ciphertext)))


def _legacy_key(passphrase: bytes, salt: bytes) -> bytes:
    return hashlib.scrypt(passphrase, salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=32)


def _legacy_passphrase() -> bytes:
    return os.environ.get(LEGACY_PASSPHRASE_ENV, LEGACY_DEFAULT_PASSPHRASE).encode()


def _decrypt_legacy(blob: bytes) -> bytes:
    """Decrypt the old unauthenticated format: salt || XOR(secret, scrypt(salt))."""
    salt = blob[:LEGACY_SALT_LEN]
    ciphertext = blob[LEGACY_SALT_LEN:]
    key = _legacy_key(_legacy_passphrase(), salt)
    return _xor_bytes(ciphertext, (key * (len(ciphertext) // len(key) + 1))[:len(ciphertext)])


# ---------------------------------------------------------------------------
# Passphrase resolution and private file handling
# ---------------------------------------------------------------------------
def _as_bytes(passphrase: str | bytes) -> bytes:
    return passphrase.encode() if isinstance(passphrase, str) else bytes(passphrase)


def _ensure_private_dir(store_dir: str) -> None:
    os.makedirs(store_dir, mode=0o700, exist_ok=True)
    if (os.stat(store_dir).st_mode & 0o777) != 0o700:
        os.chmod(store_dir, 0o700)


def _write_private(path: str, data: bytes) -> None:
    """Write data with 0600 permissions, regardless of the process umask."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.fchmod(fd, 0o600)  # also fixes a pre-existing permissive file
        view = memoryview(data)
        while view:
            written = os.write(fd, view)
            view = view[written:]
        os.fsync(fd)
    finally:
        os.close(fd)


def _install_secret(store_dir: str) -> bytes:
    """Per-install random passphrase, generated once and stored 0600."""
    path = os.path.join(store_dir, INSTALL_SECRET_FILE)
    try:
        with open(path, "rb") as f:
            data = f.read()
        if len(data) < 32:
            raise ValueError(f"install secret {path} is truncated")
        return data
    except FileNotFoundError:
        pass
    _ensure_private_dir(store_dir)
    secret = secrets.token_bytes(32)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        with open(path, "rb") as f:
            return f.read()
    try:
        os.fchmod(fd, 0o600)
        os.write(fd, secret)
        os.fsync(fd)
    finally:
        os.close(fd)
    return secret


def _resolve_passphrase(store_dir: str, passphrase: str | bytes | None) -> bytes:
    """Explicit passphrase > WALLETGUARD_KEY_PASSPHRASE > per-install secret."""
    if passphrase is not None:
        return _as_bytes(passphrase)
    env_value = os.environ.get(PASSPHRASE_ENV)
    if env_value:
        return env_value.encode()
    return _install_secret(store_dir)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def generate_secret() -> bytes:
    return os.urandom(32)


def fingerprint_of(secret: bytes) -> str:
    return hashlib.sha256(secret).hexdigest()[:16]


def derive_address(secret: bytes, network: str, index: int = 0) -> str:
    _validate_network(network)
    hrp = _hrp_for_network(network)
    payload = hashlib.sha256(secret + str(index).encode()).digest()[:20]
    return bech32_encode(hrp, payload, "bech32")


# ---------------------------------------------------------------------------
# Post-quantum (WOTS) seed derivation
# ---------------------------------------------------------------------------
PQ_SEED_CONTEXT = b"walletguard-pq-wots-seed-v1"
DEMO_PQ_KEY_ID = "demo"

# Public demo material ONLY, used when the database has no wallet (tests or a
# fresh install).  It is not a secret and must never protect real funds.
_DEMO_PQ_SEED_MATERIAL = hashlib.sha256(b"walletguard-pq-demo-key-v1").digest()


def derive_pq_seed(secret: bytes) -> bytes:
    """Derive the WOTS master seed from a wallet secret.

    HMAC-SHA256 with a fixed context string keeps the PQ seed independent of
    the address derivation, so exposing one never reveals the other.
    """
    if not isinstance(secret, (bytes, bytearray)) or not secret:
        raise ValueError("secret must be non-empty bytes")
    return hmac.new(bytes(secret), PQ_SEED_CONTEXT, hashlib.sha256).digest()


def pq_seed_for_wallet(conn, store_dir: str = "data/keys") -> tuple[str, bytes]:
    """Return ``(pq_key_id, master_seed)`` for the newest wallet.

    The seed always comes from the encrypted wallet secret on disk.  Only when
    no wallet exists (unit tests, first-run demo) does it fall back to
    deterministic, *public* demo material -- never a hardcoded private key.
    """
    wallet = get_wallet(conn)
    if wallet is None:
        return DEMO_PQ_KEY_ID, derive_pq_seed(_DEMO_PQ_SEED_MATERIAL)
    secret = load_secret(wallet["fingerprint"], store_dir)
    return wallet["fingerprint"], derive_pq_seed(secret)


def store_secret(secret: bytes, fingerprint: str, store_dir: str = "data/keys",
                 passphrase: str | bytes | None = None) -> str:
    if not isinstance(secret, (bytes, bytearray)) or not secret:
        raise ValueError("secret must be non-empty bytes")
    _ensure_private_dir(store_dir)
    passphrase_bytes = _resolve_passphrase(store_dir, passphrase)
    blob = _encrypt(bytes(secret), passphrase_bytes)
    path = os.path.join(store_dir, f"{fingerprint}.key")
    _write_private(path, blob)
    return path


def load_secret(fingerprint: str, store_dir: str = "data/keys",
                passphrase: str | bytes | None = None) -> bytes:
    path = os.path.join(store_dir, f"{fingerprint}.key")
    with open(path, "rb") as f:
        blob = f.read()

    if len(blob) >= MIN_BLOB_LEN and blob[0] == MAGIC_VERSION:
        return _decrypt(blob, _resolve_passphrase(store_dir, passphrase))

    if len(blob) == LEGACY_BLOB_LEN:
        secret = _decrypt_legacy(blob)
        if fingerprint_of(secret) != fingerprint:
            raise ValueError(
                f"legacy key {fingerprint} failed its fingerprint check; "
                "wrong WALLETGUARD_LEGACY_PASSPHRASE or corrupted file"
            )
        # Migrate to the authenticated format on first successful load.
        _ensure_private_dir(store_dir)
        _write_private(path, _encrypt(secret, _resolve_passphrase(store_dir, passphrase)))
        return secret

    raise ValueError(
        f"key blob {fingerprint} has an unrecognised format "
        f"(length {len(blob)}, version {blob[0] if blob else 'empty'})"
    )


def create_wallet(conn, network: str = None, label: str = "default",
                  store_dir: str = "data/keys") -> dict:
    network = network or NETWORK
    _validate_network(network)
    secret = generate_secret()
    fp = fingerprint_of(secret)
    addr = derive_address(secret, network, 0)
    store_secret(secret, fp, store_dir)
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.execute(
        "INSERT INTO wallets (label, network, fingerprint, created_at) VALUES (?,?,?,?)",
        (label, network, fp, now),
    )
    conn.commit()
    wallet_id = cur.lastrowid
    conn.execute(
        "INSERT INTO addresses (wallet_id, address, script_type, derivation_path, is_change, created_at) "
        "VALUES (?,?,?,?,0,?)",
        (wallet_id, addr, "p2wpkh", "m/84'/0'/0'/0/0", now),
    )
    conn.commit()
    try:
        from chain.mock import get_chain
        get_chain().faucet(addr, amount_sats=1_000_000_000)
    except Exception:
        pass
    return {"wallet_id": wallet_id, "fingerprint": fp, "address": addr,
            "network": network, "label": label}


def get_wallet(conn) -> dict | None:
    row = conn.execute("SELECT * FROM wallets ORDER BY id DESC LIMIT 1").fetchone()
    if row is None:
        return None
    return dict(row)


def list_addresses(conn, wallet_id: int = None) -> list[dict]:
    if wallet_id is None:
        w = get_wallet(conn)
        if w is None:
            return []
        wallet_id = w["id"]
    rows = conn.execute(
        "SELECT * FROM addresses WHERE wallet_id=? ORDER BY id", (wallet_id,)
    ).fetchall()
    return [dict(r) for r in rows]


def derive_change_address(conn, wallet_id: int, index: int = 0) -> str:
    w = conn.execute("SELECT * FROM wallets WHERE id=?", (wallet_id,)).fetchone()
    if w is None:
        raise ValueError("wallet not found")
    network = w["network"]
    fp = w["fingerprint"]
    secret = load_secret(fp)
    addr = derive_address(secret, network, 1000 + index)
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO addresses (wallet_id, address, script_type, derivation_path, is_change, created_at) "
        "VALUES (?,?,?,?,1,?)",
        (wallet_id, addr, "p2wpkh", f"m/84'/0'/0'/1/{index}", now),
    )
    conn.commit()
    return addr
