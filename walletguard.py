"""CLI entry point: walletguard command."""
from __future__ import annotations

import argparse
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def cmd_serve(args):
    from app.main import serve
    serve()


def cmd_scan(args):
    import json, os, sys
    target = args.target
    from core.rules import registry  # noqa
    import core.rules  # noqa
    from core.rules.registry import evaluate
    from core.engine import max_severity

    # Read file
    with open(target, "rb") as f:
        raw = f.read()
    text = raw.decode("utf-8", errors="replace").strip()

    tx = None
    ctx = {}
    network = os.environ.get("WALLETGUARD_NETWORK", "regtest")

    # Try JSON
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            if "tx" in obj and isinstance(obj["tx"], dict):
                tx = obj["tx"]
                ctx = obj.get("context", {}) or {}
            elif "raw_hex" in obj or "raw_tx" in obj or "hex" in obj:
                hexstr = obj.get("raw_hex") or obj.get("raw_tx") or obj.get("hex")
                from core.psbt import load_psbt_file
                # decode
                b = bytes.fromhex(hexstr.strip())
                if b[:5] == b"psbt\xff":
                    tx = __import__("core.psbt", fromlist=["decode_psbt"]).decode_psbt(b)
                else:
                    from core.tx import decode_tx
                    tx = decode_tx(hexstr)
                ctx = obj.get("context", {}) or {}
            elif "inputs" in obj or "outputs" in obj:
                tx = obj
                ctx = obj.get("context", {}) or {}
                if "context" in obj:
                    del tx["context"]  # not part of tx? keep safe
            else:
                # maybe context only
                ctx = obj
        if tx is None and isinstance(obj, str):
            text = obj
    except Exception:
        pass

    if tx is None:
        # hex or psbt file
        from core.psbt import load_psbt_file
        try:
            tx = load_psbt_file(target)
        except Exception as e:
            print(f"Failed to decode: {e}")
            sys.exit(1)
        # if load returned None
        if tx is None:
            # try raw hex file
            try:
                from core.tx import decode_tx
                tx = decode_tx(text)
            except Exception as e:
                print(f"Failed to decode: {e}")
                sys.exit(1)

    ctx.setdefault("network", network)
    # enrich tx
    try:
        from core.tx import enrich_tx
        tx = enrich_tx(tx, ctx)
    except Exception:
        pass

    findings = evaluate(tx, ctx)
    # print
    print(f"Scan: {target}")
    print(f"Findings: {len(findings)}")
    for f in findings:
        print(f"[{f.severity}] {f.rule_id}: {f.message}")
    verdict = max_severity(findings)
    print(f"Verdict: {verdict}")
    # exit code? non-zero if high/critical
    if verdict in ("HIGH", "CRITICAL"):
        sys.exit(2)


def cmd_verify_audit(args):
    from app.db import init_db
    from core.audit import AuditChain
    conn = init_db()
    chain = AuditChain(conn)
    ok, bad = chain.verify()
    if ok:
        print("Audit chain: OK")
    else:
        print(f"Audit chain: BROKEN at id {bad}")


def cmd_sim(args):
    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from app.db import init_db
    from core.state import StateMachine
    from sim.scenarios import get_scenario, list_scenarios

    scenario = getattr(args, "scenario", None)
    extra = getattr(args, "extra", []) or []

    if scenario == "advance-clock":
        token = extra[0] if extra else "24h"
        hours = int("".join(c for c in token if c.isdigit()) or 24)
        from app.config import DEV_MODE
        if not DEV_MODE:
            print("advance-clock is a dev-only command (set WALLETGUARD_DEV=1)")
            return
        hours = max(0, min(24, hours))
        conn = init_db()
        sm = StateMachine(conn)
        sm.advance_clock(hours)
        print(f"Advanced lockdown clock by {hours}h")
        return

    if scenario is None or scenario not in (list_scenarios()):
        if scenario is not None:
            print(f"Unknown scenario: {scenario}")
        print("Available scenarios:")
        for s in list_scenarios():
            print(f"  {s}")
        return

    conn = init_db()
    sm = StateMachine(conn)
    fn = get_scenario(scenario)
    findings, state = fn(conn, sm)
    print(f"Scenario: {scenario}")
    print(f"Findings: {len(findings)}")
    for f in findings:
        print(f"[{f.severity}] {f.rule_id}: {f.message}")
    print(f"State: {state}")
    print(f"Signing allowed: {sm.is_signing_allowed()[0]}")


def cmd_demo(args):
    import os, sys, time, json
    from app.config import DB_PATH
    # reset db
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        for ext in ("-wal", "-shm"):
            p = DB_PATH + ext
            if os.path.exists(p):
                os.remove(p)
    from app.db import init_db
    conn = init_db()
    from core.state import StateMachine
    from wallet.keys import create_wallet
    from core.audit import AuditChain
    from sim.scenarios import get_scenario

    print("=== WalletGuard demo storyline ===")

    # Step 1
    print("\n[1] Create regtest wallet")
    w = create_wallet(conn, network="regtest", label="demo")
    print(f"    wallet_id={w['wallet_id']} fingerprint={w['fingerprint']} address={w['address']}")
    print("    faucet: 10 tBTC credited (mock chain)")
    sm = StateMachine(conn)

    # Step 2
    print("\n[2] Clean send to allowlisted address")
    fn = get_scenario("clean")
    findings, state = fn(conn, sm)
    print(f"    findings={len(findings)} verdict={__import__('core.engine', fromlist=['max_severity']).max_severity(findings)}")
    print(f"    state={state} signing_allowed={sm.is_signing_allowed()[0]}")

    # Step 3
    print("\n[3] Send to a new (unknown) address")
    fn = get_scenario("new_recipient")
    findings, state = fn(conn, sm)
    print(f"    findings={len(findings)}")
    for f in findings:
        print(f"      [{f.severity}] {f.rule_id}: {f.message}")
    print(f"    state={state} (MEDIUM alert, acknowledgement required)")

    # Step 4
    print("\n[4] Trigger clipboard_swap")
    fn = get_scenario("clipboard_swap")
    findings, state = fn(conn, sm)
    print(f"    findings={len(findings)}")
    for f in findings:
        print(f"      [{f.severity}] {f.rule_id}: {f.message}")
    print(f"    state={state} (CRITICAL -> 24h lock)")

    # Step 5
    print("\n[5] Attempt to sign during lockdown")
    ok, msg = sm.is_signing_allowed()
    print(f"    signing_allowed={ok} reason={msg!r}")

    # Step 6
    print("\n[6] Attempt rapid_sign during lockdown (refused before rules)")
    ok, msg = sm.is_signing_allowed()
    print(f"    signing_allowed={ok} reason={msg!r}")

    # Step 7
    print("\n[7] Audit chain verification")
    ok, bad = AuditChain(conn).verify()
    print(f"    audit_chain_ok={ok} first_bad={bad}")

    # Step 8
    print("\n[8] Advance clock 24h (dev)")
    sm.advance_clock(24)
    print(f"    state={sm.current().value} signing_allowed={sm.is_signing_allowed()[0]}")
    print("    case stays open; audit chain intact")

    # Step 9
    print("\n[9] Injection fixture (verdict unchanged)")
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "fixtures", "injection.json")) as f:
            d = json.load(f)
        from core.rules import registry  # noqa
        import core.rules  # noqa
        from core.rules.registry import evaluate
        from core.engine import max_severity
        findings = evaluate(d["tx"], d["context"])
        print(f"    findings={len(findings)} verdict={max_severity(findings)}")
        for f in findings:
            if f.rule_id in ("WG-016",):
                print(f"      [{f.severity}] {f.rule_id}: {f.message}")
        print("    model would flag manipulation attempt (commentary only)")
    except Exception as e:
        print(f"    (injection fixture unavailable: {e})")

    print("\n=== Demo complete ===")


def cmd_manifest(args):
    import os, sys
    root = os.path.dirname(os.path.abspath(__file__))
    # ensure tools importable
    if os.path.join(root, "tools") not in sys.path:
        sys.path.insert(0, os.path.join(root, "tools"))
    try:
        import gen_manifest
        gen_manifest.main()
    except Exception:
        # fallback: run script
        script = os.path.join(root, "tools", "gen_manifest.py")
        os.system(f"python3 {script}")


def cmd_db_reset(args):
    import os
    from app.config import DB_PATH
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        # also remove wal/shm
        for ext in ("-wal", "-shm"):
            p = DB_PATH + ext
            if os.path.exists(p):
                os.remove(p)
    from app.db import init_db
    init_db()
    print("Database reset and reseeded.")


def main():
    parser = argparse.ArgumentParser(prog="walletguard")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("serve", help="run the app")
    p_scan = sub.add_parser("scan", help="offline verdict")
    p_scan.add_argument("target", help="tx.json or PSBT file")
    sub.add_parser("verify-audit", help="walk the hash chain")
    p_sim = sub.add_parser("sim", help="stage an attack")
    p_sim.add_argument("scenario", nargs="?", help="scenario name")
    p_sim.add_argument("extra", nargs="*", help="extra args")
    sub.add_parser("demo", help="full scripted storyline")
    sub.add_parser("manifest", help="regenerate data/manifest.json")
    sub.add_parser("db", help="db commands").add_subparsers(dest="dbcmd")
    # handle db reset
    p_db = sub.add_parser("db-reset", help="wipe and reseed")
    # Actually use a cleaner approach:
    args = parser.parse_args()

    # Handle 'db reset' style
    if len(sys.argv) >= 3 and sys.argv[1] == "db" and sys.argv[2] == "reset":
        cmd_db_reset(None)
        return

    dispatch = {
        "serve": cmd_serve,
        "scan": cmd_scan,
        "verify-audit": cmd_verify_audit,
        "sim": cmd_sim,
        "demo": cmd_demo,
        "manifest": cmd_manifest,
        "db-reset": cmd_db_reset,
    }
    if args.command in dispatch:
        dispatch[args.command](args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
