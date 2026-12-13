#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
export WALLETGUARD_NETWORK="${WALLETGUARD_NETWORK:-regtest}"
export WALLETGUARD_DEV="${WALLETGUARD_DEV:-1}"
python3 app/main.py
