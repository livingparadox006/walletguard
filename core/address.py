"""Bitcoin address decoding/encoding: base58check, bech32/bech32m."""
from __future__ import annotations

import hashlib

# Base58 alphabet
_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_B58_MAP = {c: i for i, c in enumerate(_B58)}

BECH32_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def _sha256(b: bytes) -> bytes:
    return hashlib.sha256(b).digest()


def _hash160(b: bytes) -> bytes:
    return hashlib.new("ripemd160", hashlib.sha256(b).digest()).digest()


def base58check_decode(s: str) -> tuple[int, bytes] | None:
    """Decode base58check. Returns (version_byte, payload) or None on failure."""
    # Convert
    num = 0
    for c in s:
        if c not in _B58_MAP:
            return None
        num = num * 58 + _B58_MAP[c]
    # Count leading zeros
    leading = 0
    for c in s:
        if c == "1":
            leading += 1
        else:
            break
    # Convert to bytes
    raw = num.to_bytes((num.bit_length() + 7) // 8, "big") if num > 0 else b""
    raw = b"\x00" * leading + raw
    if len(raw) < 5:
        return None
    payload = raw[:-4]
    checksum = raw[-4:]
    if hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4] != checksum:
        return None
    version = payload[0]
    return version, payload[1:]


def base58check_encode(version: int, payload: bytes) -> str:
    data = bytes([version]) + payload
    checksum = hashlib.sha256(hashlib.sha256(data).digest()).digest()[:4]
    raw = data + checksum
    # leading zeros
    leading = 0
    for b in raw:
        if b == 0:
            leading += 1
        else:
            break
    num = int.from_bytes(raw, "big")
    out = ""
    while num > 0:
        num, r = divmod(num, 58)
        out = _B58[r] + out
    out = "1" * leading + out
    return out


# Bech32 polymod
def _bech32_polymod(values):
    GEN = [0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3]
    chk = 1
    for v in values:
        b = chk >> 25
        chk = ((chk & 0x1FFFFFF) << 5) ^ v
        for i in range(5):
            if (b >> i) & 1:
                chk ^= GEN[i]
    return chk


def _bech32_hrp_expand(hrp):
    return [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp]


def _bech32_create_checksum(hrp, data, spec):
    # spec: "bech32" or "bech32m"
    values = _bech32_hrp_expand(hrp) + data
    const = 1 if spec == "bech32" else 0x2BC830A3
    polymod = _bech32_polymod(values + [0] * 6) ^ const
    return [(polymod >> (5 * (5 - i))) & 31 for i in range(6)]


def _bech32_verify_checksum(hrp, data):
    # returns spec name or None
    const = _bech32_polymod(_bech32_hrp_expand(hrp) + data)
    if const == 1:
        return "bech32"
    if const == 0x2BC830A3:
        return "bech32m"
    return None


def _convertbits(data, frombits, tobits, pad=True):
    acc = 0
    bits = 0
    ret = []
    maxv = (1 << tobits) - 1
    for d in data:
        if d < 0 or (d >> frombits):
            return None
        acc = (acc << frombits) | d
        bits += frombits
        while bits >= tobits:
            bits -= tobits
            ret.append((acc >> bits) & maxv)
    if pad:
        if bits:
            ret.append((acc << (tobits - bits)) & maxv)
    else:
        if bits >= frombits or ((acc << (tobits - bits)) & maxv):
            return None
    return ret


def bech32_decode(s: str):
    """Decode bech32/bech32m. Returns (hrp, data_bytes, spec) or None."""
    if not s or any(c.isspace() for c in s):
        return None
    # case mixing not allowed
    if s.lower() != s and s.upper() != s:
        return None
    s = s.lower()
    pos = s.rfind("1")
    if pos < 1 or pos + 7 > len(s):
        return None
    hrp = s[:pos]
    data_part = s[pos + 1:]
    data = []
    for c in data_part:
        if c not in BECH32_CHARSET:
            return None
        data.append(BECH32_CHARSET.index(c))
    spec = _bech32_verify_checksum(hrp, data)
    if spec is None:
        return None
    data = data[:-6]
    if not data:
        return None
    version = data[0]
    conv = _convertbits(data[1:], 5, 8, pad=False)
    if conv is None:
        return None
    return hrp, version, bytes(conv), spec


def bech32_encode(hrp: str, data: bytes, spec: str = "bech32", version: int = 0) -> str:
    conv = _convertbits(list(data), 8, 5, pad=True)
    groups = [version] + (conv or [])
    checksum = _bech32_create_checksum(hrp, groups, spec)
    return hrp + "1" + "".join(BECH32_CHARSET[d] for d in groups + checksum)


# Network HRP mapping
HRP_NETWORK = {
    "bc": "mainnet",
    "tb": "testnet",
    "bcrt": "regtest",
    "sb": "signet",
}

ALLOWED_HRPS = {"tb", "bcrt", "sb"}  # mainnet 'bc' rejected


def decode_address(addr: str) -> dict | None:
    """Decode an address into dict with keys: type, network, hash, script_type, hrp/version."""
    # Try bech32 first
    res = bech32_decode(addr)
    if res is not None:
        hrp, version, data, spec = res
        if hrp not in HRP_NETWORK or hrp == "bc":
            return None
        network = HRP_NETWORK[hrp]
        if version == 0:
            if spec != "bech32":
                return None
            if len(data) == 20:
                st = "p2wpkh"
            elif len(data) == 32:
                st = "p2wsh"
            else:
                return None
        elif version == 1:
            if spec != "bech32m":
                return None
            if len(data) == 32:
                st = "p2tr"
            else:
                return None
        else:
            return None
        return {"type": "bech32", "network": network, "hrp": hrp, "script_type": st,
                "witness_version": version, "hash": data.hex(), "spec": spec}
    # base58check
    dec = base58check_decode(addr)
    if dec is not None:
        version, payload = dec
        if version == 0x00:  # P2PKH mainnet? reject mainnet; but version 0x00 is mainnet. For testnet p2pkh version is 0x6F.
            # mainnet rejected
            return None
        if version == 0x6F:
            return {"type": "base58", "network": "testnet", "script_type": "p2pkh",
                    "hash": payload.hex(), "version": version}
        if version == 0xC4:
            return {"type": "base58", "network": "regtest", "script_type": "p2pkh",
                    "hash": payload.hex(), "version": version}
        if version == 0x05:  # mainnet p2sh rejected
            return None
        if version == 0xC4:
            pass
        if version in (0x3A,):  # testnet p2sh? 0xC4? Let's handle common
            pass
        # p2sh testnet version 0xC4? Actually testnet p2sh = 0xC4. regtest p2sh = 0xC4 too. mainnet p2sh=0x05 rejected.
        # Generic: accept non-mainnet versions
        # Map known
        # We'll treat version 0xC4 as p2sh for test/regnet
        if version == 0xC4:
            return {"type": "base58", "network": "testnet/regtest", "script_type": "p2sh",
                    "hash": payload.hex(), "version": version}
        # testnet p2sh is 0xC4; regtest also. mainnet 0x05 rejected (already above)
        return None
    return None


def _decode_bech32_addr(hrp, addr, spec):
    res = bech32_decode(addr)
    if res is None:
        return None
    hrp, data, spec = res
    if hrp not in HRP_NETWORK or hrp == "bc":
        return None
    network = HRP_NETWORK[hrp]
    # get 5-bit groups
    s = addr.lower()
    pos = s.rfind("1")
    groups = [BECH32_CHARSET.index(c) for c in s[pos + 1:]]
    # remove checksum
    groups = groups[:-6]
    if not groups:
        return None
    witness_version = groups[0]
    # convert rest to bytes
    conv = _convertbits(groups[1:], 5, 8, pad=False)
    if conv is None:
        return None
    data_bytes = bytes(conv)
    # classify
    if witness_version == 0:
        if spec != "bech32":
            return None
        if len(data_bytes) == 20:
            st = "p2wpkh"
        elif len(data_bytes) == 32:
            st = "p2wsh"
        else:
            return None
    elif witness_version == 1:
        if spec != "bech32m":
            return None
        if len(data_bytes) == 32:
            st = "p2tr"
        else:
            return None
    else:
        return None
    return {"type": "bech32", "network": network, "hrp": hrp, "script_type": st,
            "witness_version": witness_version, "hash": data_bytes.hex(), "spec": spec}


def is_mainnet_address(addr: str) -> bool:
    # quick check
    if addr.lower().startswith("bc1") or addr.startswith("1") or addr.startswith("3"):
        # could be mainnet; verify via decode returns None for mainnet anyway
        return True
    return False


def address_network(addr: str) -> str | None:
    d = decode_address(addr)
    if d is None:
        return None
    return d.get("network")
