"""Integer satoshis only. No floats in the decision path."""
from __future__ import annotations

import math

SATOSHIS_PER_BTC = 100_000_000


def btc_to_sats(btc: str | float | int) -> int:
    """Convert a BTC amount to satoshis. Accepts string to avoid float loss.

    The sign is preserved for negative amounts. Strings with more than 8
    decimal places are rejected rather than silently truncated.
    """
    if isinstance(btc, str):
        s = btc.strip()
        if not s:
            raise ValueError("empty BTC amount")
        neg = False
        if s[0] in "+-":
            neg = s[0] == "-"
            s = s[1:]
        if s.count(".") > 1:
            raise ValueError(f"invalid BTC amount: {btc!r}")
        whole_s, _, frac_s = s.partition(".")
        if not whole_s and not frac_s:
            raise ValueError(f"invalid BTC amount: {btc!r}")
        if whole_s and not whole_s.isdigit():
            raise ValueError(f"invalid BTC amount: {btc!r}")
        if frac_s and not frac_s.isdigit():
            raise ValueError(f"invalid BTC amount: {btc!r}")
        if len(frac_s) > 8:
            raise ValueError(
                f"BTC amount has more than 8 decimal places: {btc!r}")
        frac = (frac_s + "0" * 8)[:8]
        sats = int(whole_s or "0") * SATOSHIS_PER_BTC + int(frac or "0")
        return -sats if neg else sats
    if isinstance(btc, float):
        if not math.isfinite(btc):
            raise ValueError(f"invalid BTC amount: {btc!r}")
        # Round to nearest sat (best effort; prefer string input)
        return int(round(btc * SATOSHIS_PER_BTC))
    return int(btc) * SATOSHIS_PER_BTC


def sats_to_btc_str(sats: int) -> str:
    """Format satoshis as BTC string with 8 decimals."""
    neg = sats < 0
    s = abs(sats)
    whole = s // 100_000_000
    frac = s % 100_000_000
    result = f"{whole}.{frac:08d}"
    return ("-" + result) if neg else result


def fmt_sats(sats: int) -> str:
    """Human-readable satoshi amount."""
    return f"{sats:,} sat"


# Dust thresholds by script type (satoshis)
DUST_THRESHOLDS = {
    "p2pkh": 546,
    "p2sh": 540,
    "p2wpkh": 294,
    "p2wsh": 330,
    "p2tr": 330,
}


def is_dust(amount_sats: int, script_type: str) -> bool:
    threshold = DUST_THRESHOLDS.get(script_type, 546)
    return 0 < amount_sats < threshold
