"""Deterministic mock chain (no reorg, no mempool)."""
from __future__ import annotations

import hashlib
import time
from chain.adapter import ChainAdapter


class MockChain(ChainAdapter):
    def __init__(self):
        self.utxos: dict[str, list[dict]] = {}
        self.txs: dict[str, dict] = {}
        self._counter = 0

    def faucet(self, address: str, amount_sats: int = 1_000_000_000):
        self.utxos.setdefault(address, [])
        self.utxos[address].append({
            "txid": "faucet",
            "vout": 0,
            "value": amount_sats,
            "address": address,
        })

    def get_balance(self, address: str) -> int:
        return sum(u["value"] for u in self.utxos.get(address, []))

    def get_utxos(self, address: str) -> list[dict]:
        return list(self.utxos.get(address, []))

    def broadcast_tx(self, raw_hex: str) -> str:
        self._counter += 1
        txid = hashlib.sha256((raw_hex + str(self._counter)).encode()).hexdigest()
        self.txs[txid] = {"txid": txid, "raw_hex": raw_hex, "time": time.time()}
        return txid

    def get_tx(self, txid: str) -> dict | None:
        return self.txs.get(txid)


_CHAIN = MockChain()


def get_chain() -> MockChain:
    return _CHAIN