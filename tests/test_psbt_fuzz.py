"""Seeded fuzzing for the PSBT decoder and varint codec.

Properties: decoders raise only ValueError on arbitrary/truncated input
(never IndexError/struct.error/OverflowError), every strict prefix of a valid
PSBT is rejected, varint round-trips, non-canonical encodings are refused, and
map counts are capped.
"""
import random
import unittest

from core.psbt import MAX_PSBT_MAPS, PSBT_MAGIC, decode_psbt
from core.varint import decode_varint, encode_varint
from wallet.build import _psbt_bytes, _serialize_unsigned_tx

SEED = 0x5EED


def _valid_psbt() -> bytes:
    inputs = [{"txid": "aa" * 32, "vout": 0}]
    outputs = [(100_000, bytes.fromhex("0014" + "11" * 20))]
    unsigned = _serialize_unsigned_tx(inputs, outputs)
    return _psbt_bytes(unsigned, len(inputs), len(outputs))


class TestVarint(unittest.TestCase):
    def test_roundtrip_property(self):
        rng = random.Random(SEED)
        values = [0, 1, 0xFC, 0xFD, 0xFF, 0xFFFF, 0x10000, 0xFFFFFFFF,
                  0x100000000, 2 ** 64 - 1]
        values += [rng.randrange(0, 2 ** 64) for _ in range(200)]
        for value in values:
            encoded = encode_varint(value)
            decoded, consumed = decode_varint(encoded)
            self.assertEqual(decoded, value)
            self.assertEqual(consumed, len(encoded))

    def test_non_canonical_rejected(self):
        non_canonical = [
            b"\xfd" + (1).to_bytes(2, "little"),
            b"\xfd" + (0xFC).to_bytes(2, "little"),
            b"\xfe" + (0xFFFF).to_bytes(4, "little"),
            b"\xff" + (0xFFFFFFFF).to_bytes(8, "little"),
            b"\xff" + (0).to_bytes(8, "little"),
        ]
        for data in non_canonical:
            with self.subTest(data=data.hex()):
                with self.assertRaises(ValueError):
                    decode_varint(data)

    def test_truncated_rejected(self):
        for data in (b"", b"\xfd", b"\xfd\x01", b"\xfe\x01\x02",
                     b"\xff\x01\x02\x03"):
            with self.subTest(data=data.hex()):
                with self.assertRaises(ValueError):
                    decode_varint(data)

    def test_offset_out_of_range_rejected(self):
        with self.assertRaises(ValueError):
            decode_varint(b"\x01", 5)
        with self.assertRaises(ValueError):
            decode_varint(b"\x01", -1)

    def test_negative_encode_rejected(self):
        with self.assertRaises(ValueError):
            encode_varint(-1)


class TestPsbtFuzz(unittest.TestCase):
    def _decode_or_valueerror(self, data):
        try:
            decode_psbt(data)
        except Exception as exc:  # noqa: BLE001 - the assertion is the point
            self.assertIsInstance(
                exc, ValueError,
                f"decode_psbt leaked {type(exc).__name__}: {exc} on {data.hex()[:80]}")

    def test_truncated_valid_psbt_always_rejected(self):
        valid = _valid_psbt()
        for cut in range(len(valid)):
            with self.subTest(cut=cut):
                with self.assertRaises(ValueError):
                    decode_psbt(valid[:cut])

    def test_random_bytes_never_leak_other_exceptions(self):
        rng = random.Random(SEED)
        for _ in range(200):
            n = rng.randrange(0, 160)
            data = bytes(rng.randrange(256) for _ in range(n))
            self._decode_or_valueerror(data)

    def test_random_bytes_behind_magic(self):
        rng = random.Random(SEED + 1)
        for _ in range(200):
            n = rng.randrange(0, 160)
            data = PSBT_MAGIC + bytes(rng.randrange(256) for _ in range(n))
            self._decode_or_valueerror(data)

    def test_mutated_valid_psbt(self):
        rng = random.Random(SEED + 2)
        valid = bytearray(_valid_psbt())
        for _ in range(200):
            mutated = bytearray(valid)
            pos = rng.randrange(len(mutated))
            mutated[pos] ^= 1 << rng.randrange(8)
            self._decode_or_valueerror(bytes(mutated))

    def test_input_count_cap(self):
        b = PSBT_MAGIC
        b += encode_varint(1) + b"\x02"
        b += encode_varint(4) + (MAX_PSBT_MAPS + 1).to_bytes(4, "little")
        b += b"\x00"
        with self.assertRaises(ValueError):
            decode_psbt(b)

    def test_output_count_cap(self):
        b = PSBT_MAGIC
        b += encode_varint(1) + b"\x03"
        b += encode_varint(4) + (MAX_PSBT_MAPS + 1).to_bytes(4, "little")
        b += b"\x00"
        with self.assertRaises(ValueError):
            decode_psbt(b)

    def test_count_exceeding_buffer_rejected(self):
        b = PSBT_MAGIC
        b += encode_varint(1) + b"\x02"
        b += encode_varint(4) + (10).to_bytes(4, "little")
        b += b"\x00"
        with self.assertRaises(ValueError):
            decode_psbt(b)

    def test_undecodable_unsigned_tx_raises(self):
        b = PSBT_MAGIC
        b += encode_varint(1) + b"\x00"  # PSBT_GLOBAL_UNSIGNED_TX key
        b += encode_varint(2) + b"\xde\xad"  # 2-byte "tx": too short to decode
        b += b"\x00"
        with self.assertRaises(ValueError):
            decode_psbt(b)

    def test_sighash_key_and_v2_version(self):
        b = PSBT_MAGIC
        # PSBT_GLOBAL_VERSION = 0xFB
        b += encode_varint(1) + b"\xfb" + encode_varint(4) + (2).to_bytes(4, "little")
        # PSBT_GLOBAL_INPUT_COUNT = 0x02
        b += encode_varint(1) + b"\x02" + encode_varint(4) + (1).to_bytes(4, "little")
        # PSBT_GLOBAL_OUTPUT_COUNT = 0x03
        b += encode_varint(1) + b"\x03" + encode_varint(4) + (1).to_bytes(4, "little")
        b += b"\x00"
        # input map with PSBT_IN_SIGHASH_TYPE = 0x03
        b += encode_varint(1) + b"\x03" + encode_varint(1) + b"\x01" + b"\x00"
        # empty output map
        b += b"\x00"
        tx = decode_psbt(b)
        self.assertTrue(tx["is_psbt"])
        self.assertEqual(tx["psbt_version"], 2)
        self.assertEqual(tx["sighash_type"], 1)
        self.assertEqual(len(tx["psbt_inputs"]), 1)
        self.assertEqual(len(tx["psbt_outputs"]), 1)

    def test_wrong_magic_rejected(self):
        with self.assertRaises(ValueError):
            decode_psbt(b"psbt\x00" + b"\x00")

    def test_map_without_separator_rejected(self):
        with self.assertRaises(ValueError):
            decode_psbt(PSBT_MAGIC + b"\x01\x00\x01\xaa")

    def test_key_length_past_buffer_rejected(self):
        with self.assertRaises(ValueError):
            decode_psbt(PSBT_MAGIC + b"\x05\x00")


if __name__ == "__main__":
    unittest.main()
