"""Raw Bitcoin transaction decoder."""
from __future__ import annotations

import hashlib

from core.varint import decode_varint
from core.script import classify_script, parse_script
from core.address import decode_address


def _need(data: bytes, off: int, n: int, what: str):
    """Raise ValueError unless ``n`` bytes are available at ``off``."""
    if n < 0 or off < 0 or off + n > len(data):
        raise ValueError(
            f"tx: truncated {what} at offset {off}: need {n} bytes, "
            f"have {max(0, len(data) - off)}")


def _read_varint_buf(data, off, what="varint"):
    try:
        v, c = decode_varint(data, off)
    except ValueError as e:
        raise ValueError(f"tx: {what}: {e}") from e
    return v, off + c


def decode_tx(raw_hex: str) -> dict:
    try:
        data = bytes.fromhex(raw_hex.strip())
    except (ValueError, AttributeError) as e:
        raise ValueError(f"tx: invalid hex: {e}") from e
    if len(data) < 10:
        raise ValueError(f"tx: too short ({len(data)} bytes)")
    off = 0
    _need(data, off, 4, "version")
    version = int.from_bytes(data[off:off + 4], "little")
    off += 4

    # detect segwit: marker 0x00 followed by a non-zero flag
    is_segwit = False
    if data[off] == 0x00 and data[off + 1] != 0x00:
        is_segwit = True
        off += 2  # marker + flag

    # inputs
    vin_count, off = _read_varint_buf(data, off, "input count")
    # each input is at least 32+4+1+4 = 41 bytes; guards against absurd counts
    if vin_count * 41 > len(data) - off:
        raise ValueError(
            f"tx: input count {vin_count} exceeds remaining {len(data) - off} bytes")
    inputs = []
    for i in range(vin_count):
        _need(data, off, 32, f"input[{i}].txid")
        txid = data[off:off + 32][::-1].hex()
        off += 32
        _need(data, off, 4, f"input[{i}].vout")
        vout = int.from_bytes(data[off:off + 4], "little")
        off += 4
        script_len, off = _read_varint_buf(data, off, f"input[{i}].script length")
        _need(data, off, script_len, f"input[{i}].scriptSig")
        script_sig = data[off:off + script_len].hex()
        off += script_len
        _need(data, off, 4, f"input[{i}].sequence")
        sequence = int.from_bytes(data[off:off + 4], "little")
        off += 4
        inputs.append({
            "txid": txid,
            "vout": vout,
            "script_sig": script_sig,
            "sequence": sequence,
            "witness": [],
        })

    # outputs
    vout_count, off = _read_varint_buf(data, off, "output count")
    # each output is at least 8+1 = 9 bytes
    if vout_count * 9 > len(data) - off:
        raise ValueError(
            f"tx: output count {vout_count} exceeds remaining {len(data) - off} bytes")
    outputs = []
    for i in range(vout_count):
        _need(data, off, 8, f"output[{i}].value")
        value = int.from_bytes(data[off:off + 8], "little")
        off += 8
        spk_len, off = _read_varint_buf(data, off, f"output[{i}].script length")
        _need(data, off, spk_len, f"output[{i}].scriptPubKey")
        spk = data[off:off + spk_len].hex()
        off += spk_len
        st = classify_script(spk)
        addr = None
        parsed = parse_script(spk)
        outputs.append({
            "index": i,
            "value": value,
            "script_pubkey": spk,
            "script_type": st,
            "address": addr,
            "data_hex": parsed.get("data_hex", ""),
            "is_op_return": st == "op_return",
        })

    # witness (serialized witness bytes are needed for the vsize calculation)
    witness_size = 0
    if is_segwit:
        witness_start = off
        for i, inp in enumerate(inputs):
            wc, off = _read_varint_buf(data, off, f"input[{i}].witness count")
            wits = []
            for j in range(wc):
                item_len, off = _read_varint_buf(
                    data, off, f"input[{i}].witness[{j}] length")
                _need(data, off, item_len, f"input[{i}].witness[{j}]")
                wits.append(data[off:off + item_len].hex())
                off += item_len
            inp["witness"] = wits
        witness_size = off - witness_start

    _need(data, off, 4, "locktime")
    locktime = int.from_bytes(data[off:off + 4], "little")
    off += 4

    # vsize: weight = base*3 + total, vsize = ceil(weight/4)
    total_size = len(data)
    base_size = total_size - witness_size - (2 if is_segwit else 0)
    weight = base_size * 3 + total_size
    vsize = (weight + 3) // 4

    tx = {
        "version": version,
        "locktime": locktime,
        "is_segwit": is_segwit,
        "inputs": inputs,
        "outputs": outputs,
        "size_bytes": total_size,
        "vsize": vsize,
        "weight": weight,
    }
    return tx


def enrich_tx(tx: dict, context: dict | None = None) -> dict:
    """Add derived fields: addresses, amount_sats, fee, feerate, sighash, op_return."""
    ctx = context or {}
    outputs = tx.get("outputs", [])
    change_addrs = set(ctx.get("change_addresses", []) or [])
    wallet_addrs = set(ctx.get("wallet_addresses", []) or [])
    for out in outputs:
        addr = out.get("address")
        if addr is None:
            # try derive address from script using network from context
            addr = script_to_address(out.get("script_pubkey", ""), ctx.get("network", "regtest"))
            out["address"] = addr
        out["is_change"] = bool(addr and addr in change_addrs)
    # recipient outputs = non-change outputs
    recip_outs = [o for o in outputs if not o.get("is_change")]
    if recip_outs:
        amount = sum(o.get("value", 0) for o in recip_outs)
    else:
        amount = max((o.get("value", 0) for o in outputs), default=0)
    tx["amount_sats"] = amount
    # fee: if prevout values provided in context
    input_values = ctx.get("input_values", [])
    if input_values and len(input_values) == len(tx.get("inputs", [])):
        total_in = sum(input_values)
        total_out = sum(o.get("value", 0) for o in outputs)
        fee = total_in - total_out
    else:
        fee = ctx.get("fee_sats", 0)
    tx["fee_sats"] = fee
    # feerate: use virtual size (weight/4), not raw byte size
    vsize = tx.get("vsize") or tx.get("size_bytes", 1) or 1
    feerate = fee / vsize if vsize else 0.0
    tx["feerate_sat_vb"] = ctx.get("feerate_sat_vb", feerate)
    # op_return
    tx["has_op_return"] = any(o.get("script_type") == "op_return" for o in outputs)
    op_data = ""
    for o in outputs:
        if o.get("script_type") == "op_return":
            op_data = o.get("data_hex", "")
    tx["op_return_data"] = op_data
    # sighash
    tx["sighash_type"] = ctx.get("sighash_type")
    return tx


def script_to_address(spk_hex: str, network: str = "regtest") -> str | None:
    """Derive address from scriptPubKey (best effort) for testnet/regtest."""
    from core.script import classify_script
    st = classify_script(spk_hex)
    b = bytes.fromhex(spk_hex) if spk_hex else b""
    # network hrp
    if network == "mainnet":
        return None
    hrp = "bcrt" if network == "regtest" else "tb"
    if st == "p2wpkh":
        # 00 14 <20>
        payload = b[2:]
        from core.address import bech32_encode
        return bech32_encode(hrp, payload, "bech32")
    if st == "p2wsh":
        payload = b[2:]
        from core.address import bech32_encode
        return bech32_encode(hrp, payload, "bech32")
    if st == "p2tr":
        payload = b[2:]
        from core.address import bech32_encode
        return bech32_encode(hrp, payload, "bech32m", 1)
    if st == "p2pkh":
        # base58check version for regtest/testnet
        payload = b[3:23]
        ver = 0xC4 if network in ("regtest",) else 0x6F
        # testnet/regtest p2pkh version 0x6F (testnet) / 0xC4? Common regtest p2pkh = 0x6F too? Use 0x6F for testnet. regtest often 0x6F.
        from core.address import base58check_encode
        return base58check_encode(0x6F, payload)
    if st == "p2sh":
        payload = b[2:22]
        from core.address import base58check_encode
        return base58check_encode(0xC4, payload)
    return None


def decode_psbt_or_tx(data: bytes) -> dict:
    # if starts with magic, psbt
    if data[:5] == b"psbt\xff" or data[:4] == b"psbt":
        pass
    return None
