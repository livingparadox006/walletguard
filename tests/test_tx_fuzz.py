"""Seeded fuzzing for the raw transaction decoder.

Properties: decode_tx raises only ValueError on arbitrary/truncated/mutated
input, every strict prefix of a valid tx is rejected, and a valid tx
round-trips with the expected fields.
"""
import random
import unittest

from core.tx import decode_tx
from core.varint import encode_varint

SEED = 0xF00D


def _build_tx(segwit=False, n_in=2, n_out=2) -> bytes:
    b = (2).to_bytes(4, "little")
    if segwit:
        b += b"\x00\x01"
    b += encode_varint(n_in)
    for i in range(n_in):
        b += bytes([i]) * 32
        b += i.to_bytes(4, "little")
        b += b"\x00"  # empty scriptSig
        b += b"\xfd\xff\xff\xff"  # sequence
    b += encode_varint(n_out)
    for i in range(n_out):
        b += (1000 + i).to_bytes(8, "little")
        spk = bytes.fromhex("0014" + f"{i:02x}" * 20)
        b += encode_varint(len(spk)) + spk
    if segwit:
        for _ in range(n_in):
            b += b"\x01" + b"\x01\xaa"  # one witness item of one byte
    b += b"\x00\x00\x00\x00"  # locktime
    return b


class TestTxFuzz(unittest.TestCase):
    def _decode_or_valueerror(self, raw_hex):
        try:
            return decode_tx(raw_hex)
        except Exception as exc:  # noqa: BLE001 - the assertion is the point
            self.assertIsInstance(
                exc, ValueError,
                f"decode_tx leaked {type(exc).__name__}: {exc} on {raw_hex[:80]}")
            return None

    def test_valid_tx_roundtrip(self):
        raw = _build_tx(segwit=False, n_in=2, n_out=2)
        tx = decode_tx(raw.hex())
        self.assertEqual(tx["version"], 2)
        self.assertFalse(tx["is_segwit"])
        self.assertEqual(len(tx["inputs"]), 2)
        self.assertEqual(len(tx["outputs"]), 2)
        self.assertEqual(tx["outputs"][1]["value"], 1001)
        self.assertEqual(tx["outputs"][0]["script_type"], "p2wpkh")
        self.assertGreater(tx["vsize"], 0)

    def test_valid_segwit_tx_roundtrip(self):
        tx = decode_tx(_build_tx(segwit=True, n_in=1, n_out=1).hex())
        self.assertTrue(tx["is_segwit"])
        self.assertEqual(len(tx["inputs"]), 1)
        self.assertEqual(tx["inputs"][0]["witness"], ["aa"])
        self.assertGreaterEqual(tx["weight"], tx["size_bytes"])

    def test_truncated_valid_tx_always_rejected(self):
        raw = _build_tx(segwit=True)
        for cut in range(len(raw)):
            with self.subTest(cut=cut):
                with self.assertRaises(ValueError):
                    decode_tx(raw[:cut].hex())

    def test_seeded_fuzz_never_leaks_other_exceptions(self):
        rng = random.Random(SEED)
        for _ in range(300):
            n = rng.randrange(0, 120)
            raw_hex = bytes(rng.randrange(256) for _ in range(n)).hex()
            self._decode_or_valueerror(raw_hex)

    def test_mutated_valid_tx(self):
        rng = random.Random(SEED + 1)
        valid = bytearray(_build_tx(segwit=True))
        for _ in range(200):
            mutated = bytearray(valid)
            pos = rng.randrange(len(mutated))
            mutated[pos] ^= 1 << rng.randrange(8)
            self._decode_or_valueerror(bytes(mutated).hex())

    def test_odd_hex_rejected(self):
        with self.assertRaises(ValueError):
            decode_tx("abc")

    def test_non_hex_rejected(self):
        with self.assertRaises(ValueError):
            decode_tx("zzzz")

    def test_too_short_rejected(self):
        with self.assertRaises(ValueError):
            decode_tx("0100")

    def test_absurd_input_count_rejected(self):
        raw = (1).to_bytes(4, "little") + b"\xff" + (2 ** 40).to_bytes(8, "little")
        with self.assertRaises(ValueError):
            decode_tx(raw.hex())

    def test_huge_witness_count_terminates_with_valueerror(self):
        raw = ((1).to_bytes(4, "little") + b"\x00\x01"  # segwit marker/flag
               + b"\x01"  # 1 input
               + b"\x00" * 32 + b"\x00" * 4 + b"\x00" + b"\xff\xff\xff\xff"
               + b"\x00"  # 0 outputs
               + b"\xff" + (2 ** 40).to_bytes(8, "little"))  # absurd witness count
        with self.assertRaises(ValueError):
            decode_tx(raw.hex())


if __name__ == "__main__":
    unittest.main()
