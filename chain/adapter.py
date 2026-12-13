"""Abstract chain adapter interface."""
from __future__ import annotations

from abc import ABC, abstractmethod


class ChainAdapter(ABC):
    @abstractmethod
    def get_balance(self, address: str) -> int:
        ...

    @abstractmethod
    def get_utxos(self, address: str) -> list[dict]:
        ...

    @abstractmethod
    def broadcast_tx(self, raw_hex: str) -> str:
        ...

    @abstractmethod
    def get_tx(self, txid: str) -> dict | None:
        ...