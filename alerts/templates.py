"""Email body templates for WalletGuard alerts."""
from __future__ import annotations

import html


def _e(v):
    return html.escape(str(v) if v is not None else "")


def alert_subject(alert) -> str:
    sev = getattr(alert, "severity", None) or (alert.get("severity") if isinstance(alert, dict) else "")
    title = getattr(alert, "title", None) or (alert.get("title") if isinstance(alert, dict) else "")
    return f"[WalletGuard][{sev}] {title}"


def alert_text(alert) -> str:
    a = alert if isinstance(alert, dict) else (alert.__dict__ if hasattr(alert, "__dict__") else {})
    lines = []
    lines.append(f"WalletGuard Alert")
    lines.append(f"Severity: {a.get('severity')}")
    lines.append(f"Title: {a.get('title')}")
    lines.append(f"Rule: {a.get('rule') or a.get('rule_id')}")
    lines.append(f"Transaction: {a.get('tx_id')}")
    lines.append(f"Audit head: {a.get('audit_head')}")
    lines.append(f"Created: {a.get('created_at')}")
    lines.append("")
    lines.append(str(a.get("body") or ""))
    lines.append("")
    lines.append("Evidence:")
    ev = a.get("evidence") or {}
    if isinstance(ev, dict):
        for k, v in ev.items():
            lines.append(f"  {k}: {v}")
    else:
        lines.append(f"  {ev}")
    return "\n".join(lines)


def alert_html(alert) -> str:
    a = alert if isinstance(alert, dict) else (alert.__dict__ if hasattr(alert, "__dict__") else {})
    ev = a.get("evidence") or {}
    ev_html = "".join(f"<li><code>{_e(k)}</code>: {_e(v)}</li>" for k, v in (ev.items() if isinstance(ev, dict) else [(None, ev)]))
    return (
        "<html><body>"
        f"<h2>WalletGuard Alert</h2>"
        f"<p><strong>Severity:</strong> {_e(a.get('severity'))}</p>"
        f"<p><strong>Title:</strong> {_e(a.get('title'))}</p>"
        f"<p><strong>Rule:</strong> {_e(a.get('rule') or a.get('rule_id'))}</p>"
        f"<p><strong>Transaction:</strong> {_e(a.get('tx_id'))}</p>"
        f"<p><strong>Audit head:</strong> <code>{_e(a.get('audit_head'))}</code></p>"
        f"<p><strong>Created:</strong> {_e(a.get('created_at'))}</p>"
        f"<p>{_e(a.get('body'))}</p>"
        f"<h3>Evidence</h3><ul>{ev_html}</ul>"
        "</body></html>"
    )


def render_email(alert):
    return alert_subject(alert), alert_text(alert), alert_html(alert)
