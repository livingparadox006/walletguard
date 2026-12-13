"""Helpers to inject fake host check results for simulator scenarios."""
from __future__ import annotations


def clean_host_checks() -> dict:
    return {
        "debugger": {"tracer_pid": 0},
        "env_injection": {"env": {}},
        "suspicious_maps": {"writable_so": []},
        "app_tamper": {"tampered": False},
        "config_tamper": {"tampered": False},
    }


def debugger_host_checks() -> dict:
    hc = clean_host_checks()
    hc["debugger"] = {"tracer_pid": 1234}
    return hc


def injection_host_checks() -> dict:
    hc = clean_host_checks()
    hc["env_injection"] = {"env": {"LD_PRELOAD": "/tmp/evil.so"}}
    hc["suspicious_maps"] = {"writable_so": ["/tmp/evil.so"]}
    return hc


def app_tamper_host_checks() -> dict:
    hc = clean_host_checks()
    hc["app_tamper"] = {"tampered": True}
    return hc


def config_tamper_host_checks() -> dict:
    hc = clean_host_checks()
    hc["config_tamper"] = {"tampered": True}
    return hc
