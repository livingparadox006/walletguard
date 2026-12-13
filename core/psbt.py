"""PSBT (BIP174 v0 / BIP370 v2) decoder, read-only."""
from __future__ import annotations

import struct

from core.varint import decode_varint
from core.tx import decode_tx, enrich_tx


PSBT_MAGIC = b"psbt\xff"
MAX_PSBT_MAPS = 100_000


def _read_map(data, off):
    """Read a key-value map until separator byte 0x00.

    Returns (entries list of (keybytes, valuebytes), new_offset).
    Raises ValueError on a truncated map, a length that runs past the
    end of the buffer, or a map with no separator.
    """
    entries = []
    while True:
        if off >= len(data):
            raise ValueError("psbt: unterminated map (missing 0x00 separator)")
        if data[off] == 0x00:
            return entries, off + 1
        keylen, c = decode_varint(data, off)
        off += c
        if keylen > len(data) - off:
            raise ValueError(
                f"psbt: key length {keylen} exceeds remaining {len(data) - off} bytes")
        key = data[off:off + keylen]
        off += keylen
        vallen, c = decode_varint(data, off)
        off += c
        if vallen > len(data) - off:
            raise ValueError(
                f"psbt: value length {vallen} exceeds remaining {len(data) - off} bytes")
        val = data[off:off + vallen]
        off += vallen
        entries.append((key, val))


def decode_psbt(b: bytes) -> dict:
    if not b.startswith(PSBT_MAGIC):
        raise ValueError("Not a PSBT")
    off = len(PSBT_MAGIC)
    # global map
    global_entries, off = _read_map(b, off)
    globals_ = _parse_global(global_entries)
    # Determine version
    psbt_version = globals_.get("version", 0)

    # inputs
    inputs = []
    # number of inputs determined by unsigned tx or input count
    num_inputs = globals_.get("input_count", None)
    if num_inputs is None:
        # from unsigned tx
        utx = globals_.get("unsigned_tx")
        if utx:
            num_inputs = len(utx.get("inputs", []))
        else:
            num_inputs = 0
    if num_inputs > MAX_PSBT_MAPS:
        raise ValueError(f"psbt: implausible input count {num_inputs}")
    if num_inputs > len(b) - off:  # each map needs at least its separator
        raise ValueError(
            f"psbt: input count {num_inputs} exceeds remaining {len(b) - off} bytes")
    for _ in range(num_inputs):
        entries, off = _read_map(b, off)
        inputs.append(_parse_input(entries))

    # outputs
    num_outputs = globals_.get("output_count", None)
    if num_outputs is None:
        utx = globals_.get("unsigned_tx")
        if utx:
            num_outputs = len(utx.get("outputs", []))
        else:
            num_outputs = 0
    if num_outputs > MAX_PSBT_MAPS:
        raise ValueError(f"psbt: implausible output count {num_outputs}")
    if num_outputs > len(b) - off:
        raise ValueError(
            f"psbt: output count {num_outputs} exceeds remaining {len(b) - off} bytes")
    outputs_maps = []
    for _ in range(num_outputs):
        entries, off = _read_map(b, off)
        outputs_maps.append(_parse_output(entries))

    # Build tx from unsigned tx
    utx = globals_.get("unsigned_tx")
    if utx is None:
        tx = {"version": 0, "inputs": [], "outputs": [], "is_segwit": False, "locktime": 0}
    else:
        tx = utx
    # attach psbt info
    tx["psbt_version"] = psbt_version
    tx["psbt_inputs"] = inputs
    tx["psbt_outputs"] = outputs_maps
    tx["is_psbt"] = True
    # sighash from inputs
    sighashes = set()
    for inp in inputs:
        if "sighash_type" in inp:
            sighashes.add(inp["sighash_type"])
    if sighashes:
        tx["sighash_type"] = next(iter(sighashes))
    return tx


def _parse_global(entries):
    g = {}
    unsigned_tx = None
    input_count = None
    output_count = None
    version = 0
    for key, val in entries:
        if key == b"\x00":
            # PSBT_GLOBAL_UNSIGNED_TX (v0)
            try:
                unsigned_tx = decode_tx(val.hex())
            except ValueError as e:
                raise ValueError(f"psbt: invalid unsigned transaction: {e}") from e
        elif len(key) == 1 and key[0] == 0x02:
            # PSBT_GLOBAL_INPUT_COUNT (v2)
            input_count = int.from_bytes(val, "little")
        elif len(key) == 1 and key[0] == 0x03:
            # PSBT_GLOBAL_OUTPUT_COUNT (v2)
            output_count = int.from_bytes(val, "little")
        elif len(key) == 1 and key[0] == 0xFB:
            # PSBT_GLOBAL_VERSION
            version = int.from_bytes(val, "little")
        else:
            pass
    g["unsigned_tx"] = unsigned_tx
    g["input_count"] = input_count
    g["output_count"] = output_count
    g["version"] = version
    return g


def _parse_input(entries):
    info = {}
    for key, val in entries:
        if len(key) == 1:
            t = key[0]
            if t == 0x00:
                # non-witness utxo
                pass
            elif t == 0x01:
                pass
            elif t == 0x03:
                # PSBT_IN_SIGHASH_TYPE (BIP174)
                info["sighash_type"] = int.from_bytes(val, "little")
            elif t == 0x0E:
                pass
        # store raw
    return info


def _parse_output(entries):
    return {}


def load_psbt_file(path: str) -> dict:
    with open(path, "rb") as f:
        b = f.read()
    # maybe hex text
    text = b.decode("ascii", errors="ignore").strip()
    if text and all(c in "0123456789abcdefABCDEF" for c in text.replace("\n", "").replace(" ", "")):
        hexs = text.replace("\n", "").replace(" ", "")
        try:
            b = bytes.fromhex(hexs)
        except Exception:
            pass
    if b.startswith(PSBT_MAGIC):
        tx = decode_psbt(b)
    else:
        # try raw tx hex
        tx = decode_tx(b.hex() if not text else text)
    return tx


def enrich_from_psbt(tx, ctx):
    return enrich_tx(tx, ctx)
