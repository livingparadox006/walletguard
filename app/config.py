"""Configuration from environment variables."""
from __future__ import annotations

import os


def env(key: str, default: str = "") -> str:
    return os.environ.get(key, default)


def env_int(key: str, default: int) -> int:
    try:
        return int(os.environ.get(key, str(default)))
    except ValueError:
        return default


PORT = env_int("WALLETGUARD_PORT", env_int("PORT", 8091))
DB_PATH = env("WALLETGUARD_DB", "data/walletguard.db")
NETWORK = env("WALLETGUARD_NETWORK", "regtest")
LOCKDOWN_HOURS = env_int("WALLETGUARD_LOCKDOWN_HOURS", 24)
CLEARANCE_MINUTES = env_int("WALLETGUARD_CLEARANCE_MINUTES", 15)
OUTFLOW_PCT = env_int("WALLETGUARD_OUTFLOW_PCT", 10)
OUTFLOW_ABS_SATS = env_int("WALLETGUARD_OUTFLOW_ABS_SATS", 50_000_000)
FEE_SPIKE_SAT_VB = env_int("WALLETGUARD_FEE_SPIKE_SAT_VB", 5)
SMTP_MODE = env("WALLETGUARD_SMTP_MODE", "file")
SMTP_HOST = env("WALLETGUARD_SMTP_HOST", "")
SMTP_PORT = env_int("WALLETGUARD_SMTP_PORT", 587)
SMTP_USER = env("WALLETGUARD_SMTP_USER", "")
SMTP_PASS = env("WALLETGUARD_SMTP_PASS", "")
EMAIL_TO = env("WALLETGUARD_EMAIL_TO", "")
EMAIL_MIN_SEVERITY = env("WALLETGUARD_EMAIL_MIN_SEVERITY", "HIGH")
LLAMA_URL = env("WALLETGUARD_LLAMA_URL", "http://127.0.0.1:8081")
MODEL = env("WALLETGUARD_MODEL", "Qwen2.5-1.5B-Instruct-Q4_K_M.gguf")
DEV_MODE = env("WALLETGUARD_DEV", "0") == "1"

ALLOWED_NETWORKS = {"regtest", "testnet", "signet"}


def validate_network():
    if NETWORK not in ALLOWED_NETWORKS:
        raise ValueError(
            f"Network '{NETWORK}' not allowed. Only regtest/testnet/signet. "
            "Mainnet is refused."
        )
