import unittest
from core.tx import decode_tx

# A simple regtest tx hex (non-segwit) with one input one output
# version 1, 1 input, 1 output, locktime 0
SAMPLE = "0100000001" + "00"*32 + "ffffffff" + "00" + "fdffffff" + "00000000"

class TestTx(unittest.TestCase):
    def test_decode_basic(self):
        # Build a minimal valid tx manually
        import struct
        # version
        b = b"\x01\x00\x00\x00"
        # 1 input
        b += b"\x01"
        b += b"\x00"*32  # txid
        b += struct.pack("<I", 0)  # vout
        b += b"\x00"  # script_sig len 0
        b += struct.pack("<I", 0xFFFFFFFF)  # sequence
        # 1 output
        b += b"\x01"
        b += struct.pack("<q", 100000)  # value
        spk = bytes.fromhex("76a914" + "11"*20 + "88ac")
        b += bytes([len(spk)]) + spk
        # locktime
        b += b"\x00\x00\x00\x00"
        tx = decode_tx(b.hex())
        self.assertEqual(tx["version"], 1)
        self.assertEqual(len(tx["inputs"]), 1)
        self.assertEqual(len(tx["outputs"]), 1)
        self.assertEqual(tx["outputs"][0]["value"], 100000)
        self.assertEqual(tx["outputs"][0]["script_type"], "p2pkh")

if __name__ == "__main__":
    unittest.main()
