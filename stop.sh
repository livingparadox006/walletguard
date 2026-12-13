#!/usr/bin/env bash
cd "$(dirname "$0")"
pkill -f "app/main.py" 2>/dev/null && echo "Stopped." || echo "Not running."
