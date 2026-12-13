import unittest
from core.address import decode_address, bech32_encode, bech32_decode, base58check_encode, base58check_decode

class TestAddress(unittest.TestCase):
    def test_bech32_roundtrip(self):
        payload = bytes.fromhex("11"*20)
        addr = bech32_encode("tb", payload, "bech32")
        res = bech32_decode(addr)
        self.assertIsNotNone(res)
        hrp, version, data, spec = res
        self.assertEqual(hrp, "tb")
        self.assertEqual(version, 0)
        self.assertEqual(data, payload)
        self.assertEqual(spec, "bech32")

    def test_mainnet_rejected(self):
        # mainnet bech32 addr should be rejected
        addr = bech32_encode("bc", bytes.fromhex("11"*20), "bech32")
        self.assertIsNone(decode_address(addr))

    def test_decode_testnet(self):
        payload = bytes.fromhex("11"*20)
        addr = bech32_encode("tb", payload, "bech32")
        d = decode_address(addr)
        self.assertIsNotNone(d)
        self.assertEqual(d["script_type"], "p2wpkh")
        self.assertEqual(d["network"], "testnet")

    def test_base58check(self):
        payload = bytes.fromhex("11"*20)
        addr = base58check_encode(0x6F, payload)
        dec = base58check_decode(addr)
        self.assertIsNotNone(dec)
        ver, pl = dec
        self.assertEqual(ver, 0x6F)
        self.assertEqual(pl, payload)

    def test_base58_bad_checksum(self):
        addr = base58check_encode(0x6F, bytes.fromhex("11"*20))
        # corrupt last char
        bad = addr[:-1] + ("2" if addr[-1] != "2" else "3")
        self.assertIsNone(base58check_decode(bad))

if __name__ == "__main__":
    unittest.main()
