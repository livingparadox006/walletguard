import unittest
from core.psbt import decode_psbt, PSBT_MAGIC

class TestPSBT(unittest.TestCase):
    def test_magic(self):
        self.assertEqual(PSBT_MAGIC, b"psbt\xff")

    def test_decode_invalid(self):
        with self.assertRaises(ValueError):
            decode_psbt(b"\x00"*10)

    def test_decode_minimal_psbt(self):
        # Construct a minimal PSBT v0 with unsigned tx
        import struct
        # unsigned tx: version 1, 0 inputs? need at least? Use 1 input 1 output
        tx = b"\x01\x00\x00\x00"
        tx += b"\x01"
        tx += b"\x00"*32
        tx += struct.pack("<I", 0)
        tx += b"\x00"
        tx += struct.pack("<I", 0xFFFFFFFE)
        tx += b"\x01"
        tx += struct.pack("<q", 100000)
        spk = bytes.fromhex("76a914" + "11"*20 + "88ac")
        tx += bytes([len(spk)]) + spk
        tx += b"\x00\x00\x00\x00"
        # psbt
        b = PSBT_MAGIC
        # global map: unsigned tx key 0x00
        b += b"\x01"  # key len 1? Actually key is single byte 0x00 with len varint 1
        # varint encoding: key length varint
        from core.varint import encode_varint
        b += encode_varint(0)  # empty key
        b += encode_varint(len(tx)) + tx  # value
        b += b"\x00"  # separator
        # one input map (empty-ish) + separator
        b += b"\x00"
        # one output map
        b += b"\x00"
        txdec = decode_psbt(b)
        self.assertTrue(txdec.get("is_psbt"))
        self.assertEqual(len(txdec["inputs"]), 1)
        self.assertEqual(len(txdec["outputs"]), 1)

if __name__ == "__main__":
    unittest.main()
