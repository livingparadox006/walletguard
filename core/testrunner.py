"""Live test runner — captures unittest results as structured data."""
from __future__ import annotations

import io
import os
import sys
import time
import unittest
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def run_all_tests() -> dict:
    """Run all tests and return structured results."""
    start = time.time()
    loader = unittest.TestLoader()
    suite = loader.discover("tests", pattern="test_*.py")
    runner = unittest.TextTestRunner(stream=io.StringIO(), verbosity=2)
    result = runner.run(suite)
    elapsed = round(time.time() - start, 3)

    # Collect test details
    tests = []
    for test in result.errors + result.failures:
        tests.append({
            "name": str(test[0]),
            "status": "ERROR" if test in result.errors else "FAIL",
            "message": test[1][:500],
        })

    passed = result.testsRun - len(result.errors) - len(result.failures)

    return {
        "total": result.testsRun,
        "passed": passed,
        "failed": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped) if hasattr(result, "skipped") else 0,
        "elapsed_seconds": elapsed,
        "success": result.wasSuccessful(),
        "failures": [{"name": str(t[0]), "message": t[1][:300]} for t in result.failures],
        "errors_list": [{"name": str(t[0]), "message": t[1][:300]} for t in result.errors],
        "all_test_names": [str(t[0]) for t in (result.failures + result.errors)] or ["All tests passed"],
    }


def run_scenario(scenario_name: str) -> dict:
    """Run a single attack scenario and return results."""
    from app.db import init_db
    from core.state import StateMachine
    from sim.scenarios import get_scenario

    fn = get_scenario(scenario_name)
    if fn is None:
        from sim.scenarios import list_scenarios
        return {"error": f"Unknown scenario: {scenario_name}", "available": list_scenarios()}

    start = time.time()
    try:
        conn = init_db()
        sm = StateMachine(conn)
        # Reset to NORMAL before running
        if sm.current().value != "NORMAL":
            from core.state import State
            sm._set(State.NORMAL, "reset before sim", actor="system")
        findings, state = fn(conn, sm)
        elapsed = round(time.time() - start, 3)
        return {
            "scenario": scenario_name,
            "findings": [f.to_dict() if hasattr(f, "to_dict") else str(f) for f in findings] if isinstance(findings, list) else findings,
            "state": state if isinstance(state, str) else str(state),
            "signing_allowed": sm.is_signing_allowed()[0],
            "elapsed_seconds": elapsed,
            "success": True,
        }
    except Exception as e:
        import traceback
        return {
            "scenario": scenario_name,
            "error": str(e),
            "traceback": traceback.format_exc()[:500],
            "elapsed_seconds": round(time.time() - start, 3),
            "success": False,
        }


def run_all_scenarios() -> dict:
    """Run all 8 attack scenarios and return results."""
    from sim.scenarios import list_scenarios
    start = time.time()
    results = {}
    for name in list_scenarios():
        results[name] = run_scenario(name)
    return {
        "scenarios": results,
        "total": len(results),
        "elapsed_seconds": round(time.time() - start, 3),
    }


def run_demo() -> dict:
    """Run the full 9-step demo storyline."""
    import io
    from contextlib import redirect_stdout
    start = time.time()
    buf = io.StringIO()
    try:
        with redirect_stdout(buf):
            import subprocess
            subprocess.run(
                [sys.executable, "walletguard.py", "demo"],
                capture_output=True, text=True, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            )
        output = buf.getvalue()
    except Exception as e:
        output = str(e)
    return {
        "output": output,
        "elapsed_seconds": round(time.time() - start, 3),
    }


def run_host_checks() -> dict:
    """Run all host integrity checks."""
    try:
        from core import hostint
        return hostint.run_all()
    except Exception as e:
        return {"error": str(e)}


def run_audit_verify() -> dict:
    """Verify the audit chain."""
    try:
        from app.db import init_db
        from core.audit import AuditChain
        conn = init_db()
        chain = AuditChain(conn)
        ok, bad = chain.verify()
        return {"ok": ok, "first_bad_id": bad, "head": chain.head()}
    except Exception as e:
        return {"error": str(e)}
