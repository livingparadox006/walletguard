"""Bitcoin variable-length integer (varint) encode/decode."""
from __future__ import annotations


def decode_varint(data: bytes, offset: int = 0) -> tuple[int, int]:
    """Decode a varint. Returns (value, bytes_consumed).

    Raises ValueError on an empty/out-of-range buffer, a truncated
    multi-byte read, or a non-canonical (non-minimal) encoding.
    """
    if offset < 0 or offset >= len(data):
        raise ValueError(
            f"varint: offset {offset} out of range for buffer of {len(data)} bytes")
    first = data[offset]
    if first < 0xFD:
        return first, 1
    if first == 0xFD:
        width = 2
    elif first == 0xFE:
        width = 4
    else:  # 0xFF
        width = 8
    available = len(data) - offset - 1
    if available < width:
        raise ValueError(
            f"varint: truncated 0x{first:02X} at offset {offset}: "
            f"need {width} bytes, have {available}")
    val = int.from_bytes(data[offset + 1:offset + 1 + width], "little")
    # Reject non-canonical (non-minimal) encodings.
    if first == 0xFD and val < 0xFD:
        raise ValueError(f"varint: non-canonical 0xFD encoding of {val}")
    if first == 0xFE and val <= 0xFFFF:
        raise ValueError(f"varint: non-canonical 0xFE encoding of {val}")
    if first == 0xFF and val <= 0xFFFFFFFF:
        raise ValueError(f"varint: non-canonical 0xFF encoding of {val}")
    return val, width + 1


def encode_varint(value: int) -> bytes:
    if value < 0:
        raise ValueError(f"varint: cannot encode negative value {value}")
    if value < 0xFD:
        return bytes([value])
    if value <= 0xFFFF:
        return b"\xFD" + value.to_bytes(2, "little")
    if value <= 0xFFFFFFFF:
        return b"\xFE" + value.to_bytes(4, "little")
    return b"\xFF" + value.to_bytes(8, "little")
