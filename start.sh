#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
export WALLETGUARD_DEV="${WALLETGUARD_DEV:-1}"
nohup python3 app/main.py > data/server.log 2>&1 &
echo "WalletGuard started (PID $!)"
echo "http://127.0.0.1:8091"
