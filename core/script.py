"""Bitcoin script parsing and classification."""
from __future__ import annotations

OP_RETURN = 0x6A


def classify_script(script_hex: str) -> str:
    b = bytes.fromhex(script_hex) if script_hex else b""
    n = len(b)
    # p2pkh: 76 a9 14 <20> 88 ac
    if n == 25 and b[0] == 0x76 and b[1] == 0xA9 and b[2] == 0x14 and b[23] == 0x88 and b[24] == 0xAC:
        return "p2pkh"
    # p2sh: a9 14 <20> 87
    if n == 23 and b[0] == 0xA9 and b[1] == 0x14 and b[22] == 0x87:
        return "p2sh"
    # p2wpkh: 00 14 <20>
    if n == 22 and b[0] == 0x00 and b[1] == 0x14:
        return "p2wpkh"
    # p2wsh: 00 20 <32>
    if n == 34 and b[0] == 0x00 and b[1] == 0x20:
        return "p2wsh"
    # p2tr: 51 20 <32>
    if n == 34 and b[0] == 0x51 and b[1] == 0x20:
        return "p2tr"
    # op_return
    if n >= 1 and b[0] == OP_RETURN:
        return "op_return"
    return "unknown"


def parse_script(script_hex: str) -> dict:
    st = classify_script(script_hex)
    data_hex = ""
    if st == "op_return":
        # skip OP_RETURN and push
        b = bytes.fromhex(script_hex)
        # extract data after opcode(s)
        # simple: if second byte is push length
        if len(b) >= 2:
            pushlen = b[1]
            if 1 + 1 + pushlen <= len(b):
                data_hex = b[2:2 + pushlen].hex()
            else:
                data_hex = b[1:].hex()
    return {"script_type": st, "hex": script_hex, "data_hex": data_hex}


def is_standard(script_type: str) -> bool:
    return script_type in ("p2pkh", "p2sh", "p2wpkh", "p2wsh", "p2tr", "op_return")
