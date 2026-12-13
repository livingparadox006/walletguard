"""PSBT building from send form."""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timezone, timedelta

from core.address import decode_address
from core.varint import encode_varint
from wallet.keys import derive_change_address
from wallet.clipboard import canonicalise, address_hash, check_paste


NONCE_TTL_SECONDS = 90


def canonicalise_paste(pasted: str) -> str:
    return canonicalise(pasted)


def paste_hash(pasted: str) -> str:
    return address_hash(pasted)


def clipboard_check(pasted: str, known_addresses: list[str], selected_contact: str = None) -> dict:
    return check_paste(pasted, known_addresses, selected_contact)


def _script_pubkey(addr_info: dict) -> bytes:
    """Build the scriptPubKey for a decoded address."""
    st = addr_info["script_type"]
    h = bytes.fromhex(addr_info["hash"])
    if st == "p2wpkh":
        return b"\x00\x14" + h
    if st == "p2wsh":
        return b"\x00\x20" + h
    if st == "p2tr":
        return b"\x51\x20" + h
    if st == "p2pkh":
        return b"\x76\xa9\x14" + h + b"\x88\xac"
    if st == "p2sh":
        return b"\xa9\x14" + h + b"\x87"
    raise ValueError(f"unsupported script type: {st}")


def _txid_bytes(txid: str) -> bytes:
    """32-byte outpoint hash; mock-chain txids are arbitrary strings."""
    try:
        raw = bytes.fromhex(str(txid))
        if len(raw) == 32:
            return raw
    except ValueError:
        pass
    return hashlib.sha256(str(txid).encode()).digest()


def _serialize_unsigned_tx(inputs: list[dict], outputs: list[tuple[int, bytes]]) -> bytes:
    """Legacy (non-witness) transaction serialization for PSBT_GLOBAL_UNSIGNED_TX."""
    tx = (1).to_bytes(4, "little")  # version
    tx += encode_varint(len(inputs))
    for u in inputs:
        tx += _txid_bytes(u.get("txid", ""))
        tx += int(u.get("vout", 0)).to_bytes(4, "little")
        tx += b"\x00"  # empty scriptSig
        tx += (0xFFFFFFFF).to_bytes(4, "little")  # sequence
    tx += encode_varint(len(outputs))
    for value, spk in outputs:
        tx += int(value).to_bytes(8, "little")
        tx += encode_varint(len(spk)) + spk
    tx += (0).to_bytes(4, "little")  # locktime
    return tx


def _psbt_bytes(unsigned_tx: bytes, n_inputs: int, n_outputs: int) -> bytes:
    """Minimal valid PSBT v0 (BIP174).

    magic | global map | input maps | output maps
    - global map: PSBT_GLOBAL_UNSIGNED_TX (key 0x00, empty key data)
    - per-input/output maps are empty (no UTXO/signature metadata yet), each
      terminated by its 0x00 separator. This is structurally valid PSBT and is
      exercised by core.psbt.decode_psbt.
    """
    b = b"psbt\xff"
    b += encode_varint(1) + b"\x00"  # key type 0x00 = PSBT_GLOBAL_UNSIGNED_TX
    b += encode_varint(len(unsigned_tx)) + unsigned_tx
    b += b"\x00"  # global map separator
    b += b"\x00" * n_inputs  # empty input maps
    b += b"\x00" * n_outputs  # empty output maps
    return b


def build_psbt(conn, wallet_id: int, recipient: str, amount_sats: int,
               fee_sats: int, ack_clipboard: bool = False) -> dict:
    wallet = conn.execute("SELECT * FROM wallets WHERE id=?", (wallet_id,)).fetchone()
    if wallet is None:
        raise ValueError("wallet not found")
    # Recipient must be a decodable non-mainnet address.
    addr_info = decode_address(recipient) if recipient else None
    if addr_info is None:
        raise ValueError("invalid recipient address (mainnet and undecodable addresses are refused)")
    amount = int(amount_sats)
    fee = int(fee_sats)
    if amount <= 0:
        raise ValueError("amount must be positive")
    if fee < 0:
        raise ValueError("fee must be non-negative")
    # utxos from mock chain
    from chain.mock import get_chain
    chain = get_chain()
    addrs = [r["address"] for r in conn.execute(
        "SELECT address FROM addresses WHERE wallet_id=?", (wallet_id,)).fetchall()]
    utxos = []
    for a in addrs:
        utxos.extend(chain.get_utxos(a))
    total_in = sum(u["value"] for u in utxos)
    if total_in < amount + fee:
        # Never clamp change to 0: that silently turns the shortfall into fee.
        raise ValueError(
            f"insufficient funds: {total_in} sat available, {amount + fee} sat required "
            f"(amount {amount} + fee {fee})")
    change = total_in - amount - fee
    # Reuse an existing change address; derive one only when none exists.
    row = conn.execute(
        "SELECT address FROM addresses WHERE wallet_id=? AND is_change=1 ORDER BY id LIMIT 1",
        (wallet_id,)).fetchone()
    change_addr = row["address"] if row else derive_change_address(conn, wallet_id)
    change_info = decode_address(change_addr)
    if change_info is None:
        raise ValueError("derived change address is not decodable")
    outputs = [(amount, _script_pubkey(addr_info))]
    if change > 0:
        outputs.append((change, _script_pubkey(change_info)))
    # Real minimal PSBT: magic + unsigned tx + per-input/output maps.
    unsigned_tx = _serialize_unsigned_tx(utxos, outputs)
    psbt_bytes = _psbt_bytes(unsigned_tx, len(utxos), len(outputs))
    psbt_sha = hashlib.sha256(psbt_bytes).hexdigest()
    nonce = secrets.token_hex(16)
    expires = datetime.now(timezone.utc) + timedelta(seconds=NONCE_TTL_SECONDS)
    cur = conn.execute(
        "INSERT INTO txs (wallet_id, psbt_sha256, raw_hex, direction, amount_sats, "
        "fee_sats, recipient, nonce, nonce_expires_at, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (wallet_id, psbt_sha, psbt_bytes.hex(), "out", amount, fee, recipient,
         nonce, expires.isoformat(), datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()
    tx_id = cur.lastrowid
    preview = {
        "recipient": recipient,
        "amount_sats": amount,
        "fee_sats": fee,
        "change_sats": change,
        "change_address": change_addr,
        "change_derived": True,
        "inputs": utxos,
        "total_input_sats": total_in,
    }
    return {"tx_id": tx_id, "nonce": nonce, "nonce_expires_at": expires.isoformat(),
            "psbt_sha256": psbt_sha, "preview": preview}
