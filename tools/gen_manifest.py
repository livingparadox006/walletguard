"""Generate data/manifest.json: SHA-256 of every .py + static asset."""
from __future__ import annotations

import hashlib
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def should_include(rel: str) -> bool:
    parts = rel.split(os.sep)
    if any(p in ("__pycache__", "models", "vendor", ".git") for p in parts):
        return False
    if rel.endswith(".py"):
        return True
    static_root = os.path.join(ROOT, "static")
    full = os.path.join(ROOT, rel)
    if full.startswith(static_root + os.sep) or full == static_root:
        return os.path.isfile(full)
    return False


def main():
    entries = {}
    for dirpath, dirs, filenames in os.walk(ROOT):
        # prune
        dirs[:] = [d for d in dirs if d not in ("__pycache__", "models", "vendor", ".git")]
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            if os.path.islink(full):
                continue
            rel = os.path.relpath(full, ROOT)
            if not should_include(rel):
                continue
            with open(full, "rb") as f:
                h = hashlib.sha256(f.read()).hexdigest()
            entries[rel.replace(os.sep, "/")] = h
    out_path = os.path.join(ROOT, "data", "manifest.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(entries, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"Wrote {len(entries)} entries to {out_path}")


if __name__ == "__main__":
    main()
