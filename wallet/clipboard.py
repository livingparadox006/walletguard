"""Clipboard guard helpers."""
from __future__ import annotations

import hashlib


def canonicalise(address: str) -> str:
    return address.strip().lower()


def address_hash(address: str) -> str:
    return hashlib.sha256(canonicalise(address).encode()).hexdigest()


def lookalike(a: str, b: str) -> bool:
    a = canonicalise(a)
    b = canonicalise(b)
    if a == b:
        return False
    if len(a) < 8 or len(b) < 8:
        return False
    return a[:4] == b[:4] and a[-4:] == b[-4:] and a != b


def check_paste(pasted: str, known_addresses: list[str], selected_contact: str = None) -> dict:
    c = canonicalise(pasted)
    h = address_hash(pasted)
    in_book = c in [canonicalise(x) for x in known_addresses]
    mismatch = False
    if selected_contact is not None:
        mismatch = canonicalise(selected_contact) != c
    look = False
    for k in known_addresses:
        if lookalike(c, k):
            look = True
            break
    return {"canonical": c, "hash": h, "in_address_book": in_book,
            "selected_mismatch": mismatch, "lookalike": look}