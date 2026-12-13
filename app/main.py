"""HTTP server entry point with full API."""
from __future__ import annotations

import http.server
import json
import os
import secrets
import sys
import threading
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import PORT, validate_network, NETWORK, DEV_MODE
from app.db import init_db

validate_network()


def _new_db():
    # ThreadingHTTPServer handles requests in worker threads; the connection is
    # shared under DB_LOCK, so cross-thread use is intentional and serialized.
    return init_db(check_same_thread=False)


DB = _new_db()
DB_LOCK = threading.RLock()

from core.testrunner import run_all_tests, run_all_scenarios, run_audit_verify, run_host_checks

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.realpath(os.path.join(PROJECT_ROOT, "static"))
ALLOWED_STATIC_EXTENSIONS = {".html", ".css", ".js", ".png", ".jpg", ".jpeg", ".ico", ".svg"}
ALLOWED_HOSTNAMES = {"127.0.0.1", "localhost", "::1"}
# Extra hostnames for deployments (comma separated), e.g. walletguard.onrender.com
for _h in (os.environ.get("WALLETGUARD_ALLOWED_HOSTS") or "").split(","):
    if _h.strip():
        ALLOWED_HOSTNAMES.add(_h.strip())
MAX_BODY_BYTES = 64 * 1024

# Per-session CSRF token: generated at server start and shared with same-origin
# UI pages via /session.js -> GET /api/session/token.
SESSION_TOKEN = secrets.token_hex(16)


def _write_session_token() -> str | None:
    """Persist the session token to data/server.token (0600) for local tooling."""
    from app.config import DB_PATH
    directory = os.path.dirname(os.path.abspath(DB_PATH)) or "."
    path = os.path.join(directory, "server.token")
    try:
        os.makedirs(directory, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(SESSION_TOKEN + "\n")
        os.chmod(path, 0o600)
        return path
    except OSError:
        return None


TOKEN_PATH = _write_session_token()

# Same-origin bootstrap script injected into served HTML pages. It fetches the
# session token and transparently adds the token/JSON content type to mutating
# fetch() calls, so the existing static UI works unchanged.
SESSION_JS = r"""
(function () {
  var originalFetch = window.fetch.bind(window);
  var tokenPromise = originalFetch("/api/session/token", { cache: "no-store" })
    .then(function (r) { return r.ok ? r.json() : {}; })
    .then(function (j) { return j.token || null; })
    .catch(function () { return null; });
  window.fetch = function (input, init) {
    init = Object.assign({}, init || {});
    var method = (init.method || (input && input.method) || "GET").toUpperCase();
    if (method === "GET" || method === "HEAD" || method === "OPTIONS") {
      return originalFetch(input, init);
    }
    return tokenPromise.then(function (token) {
      var headers = new Headers(init.headers || (input && input.headers) || {});
      if (token && !headers.has("X-WalletGuard-Token")) {
        headers.set("X-WalletGuard-Token", token);
      }
      if (!headers.has("Content-Type")) {
        headers.set("Content-Type", "application/json");
      }
      init.headers = headers;
      return originalFetch(input, init);
    });
  };
  // CSP (script-src 'self') blocks inline onclick handlers; rebind the simple
  // zero-argument ones used by wallet.html to addEventListener.
  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[onclick]").forEach(function (el) {
      var code = el.getAttribute("onclick") || "";
      var m = /^\s*([A-Za-z_$][\w$]*)\s*\(\s*\)\s*;?\s*$/.exec(code);
      if (!m || typeof window[m[1]] !== "function") return;
      var fn = window[m[1]];
      el.removeAttribute("onclick");
      el.addEventListener("click", function (ev) { fn.call(el, ev); });
    });
  });
})();
"""

DEV_ONLY_ERROR = {"error": "dev mode required (set WALLETGUARD_DEV=1)"}


class Handler(http.server.BaseHTTPRequestHandler):
    timeout = 30
    server_version = "WalletGuard"
    sys_version = ""

    # ------------------------------------------------------------------ helpers
    def _host_ok(self) -> bool:
        """Only accept requests addressed to the local WalletGuard server."""
        host = self.headers.get("Host")
        if not host:
            return False
        try:
            parts = urllib.parse.urlsplit("//" + host)
            hostname = parts.hostname
            port = parts.port
        except ValueError:
            return False
        if hostname not in ALLOWED_HOSTNAMES:
            return False
        return port is None or port == PORT

    def _origin_ok(self) -> bool:
        """Origin must be absent (non-browser) or same-origin as the Host header."""
        origin = self.headers.get("Origin")
        if origin is None:
            return True
        try:
            o = urllib.parse.urlsplit(origin)
            h = urllib.parse.urlsplit("//" + (self.headers.get("Host") or ""))
        except ValueError:
            return False
        if o.scheme not in ("http", "https"):
            return False
        if o.hostname not in ALLOWED_HOSTNAMES:
            return False
        # same-origin: compare hostnames (ports differ behind proxies)
        return o.hostname == h.hostname

    def _security_headers(self, no_store: bool = False) -> None:
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        if no_store:
            self.send_header("Cache-Control", "no-store")

    def _static_path(self, path: str) -> str | None:
        """Resolve /static/<rel> safely, or return None.

        Rejects dot segments (decoded), disallowed extensions and anything whose
        real path escapes the static directory.
        """
        rel = path[len("/static/"):]
        if not rel:
            return None
        decoded = urllib.parse.unquote(rel)
        if "\x00" in decoded or "\\" in decoded:
            return None
        if any(seg in ("", ".", "..") for seg in decoded.split("/")):
            return None
        if os.path.splitext(decoded)[1].lower() not in ALLOWED_STATIC_EXTENSIONS:
            return None
        candidate = os.path.realpath(os.path.join(STATIC_DIR, decoded))
        try:
            if os.path.commonpath([STATIC_DIR, candidate]) != STATIC_DIR:
                return None
        except ValueError:
            return None
        return candidate if os.path.isfile(candidate) else None

    # -------------------------------------------------------------------- verbs
    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if not self._host_ok():
            self._json({"error": "invalid Host header"}, 400)
            return
        # SQLite connection is shared across worker threads: serialize API work.
        if path.startswith("/api/"):
            with DB_LOCK:
                self._handle_get(path)
        else:
            self._handle_get(path)

    def _handle_get(self, path):
        if path == "/api/health":
            from core import hostint
            checks = hostint.run_all() if hasattr(hostint, "run_all") else {}
            self._json({"status": "ok", "network": NETWORK, "host_checks": checks})

        elif path == "/":
            self._file(os.path.join(STATIC_DIR, "index.html"), "text/html; charset=utf-8")

        elif path == "/sim":
            self._file(os.path.join(STATIC_DIR, "sim.html"), "text/html; charset=utf-8")

        elif path == "/wallet":
            self._file(os.path.join(STATIC_DIR, "wallet.html"), "text/html; charset=utf-8")

        elif path == "/session.js":
            body = SESSION_JS.encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript")
            self.send_header("Content-Length", str(len(body)))
            self._security_headers(no_store=True)
            self.end_headers()
            self.wfile.write(body)

        elif path == "/api/session/token":
            if not self._origin_ok():
                self._json({"error": "cross-origin request rejected"}, 403)
            else:
                self._json({"token": SESSION_TOKEN})

        elif path.startswith("/static/"):
            fpath = self._static_path(path)
            if fpath is None:
                self._json({"error": "not found"}, 404)
            else:
                self._file(fpath)

        elif path == "/api/state":
            from core.state import StateMachine
            sm = StateMachine(DB)
            self._json({"state": sm.current().value, "expires_at": sm.expires_at(),
                        "signing_allowed": sm.is_signing_allowed()[0]})

        elif path == "/api/alerts":
            from alerts.dashboard import list_alerts
            self._json(list_alerts(DB))

        elif path == "/api/audit":
            rows = DB.execute("SELECT * FROM state_transitions ORDER BY id").fetchall()
            self._json([dict(r) for r in rows])

        elif path == "/api/audit/verify":
            from core.audit import AuditChain
            chain = AuditChain(DB)
            ok, bad = chain.verify()
            self._json({"ok": ok, "first_bad_id": bad, "head": chain.head()})

        elif path == "/api/wallet/info":
            from wallet.keys import get_wallet, list_addresses
            from chain.mock import get_chain
            w = get_wallet(DB)
            if w is None:
                self._json({"error": "no wallet", "wallet": None})
                return
            addrs = list_addresses(DB, w["id"])
            chain = get_chain()
            total_balance = 0
            addr_details = []
            for a in addrs:
                bal = chain.get_balance(a["address"])
                total_balance += bal
                addr_details.append({
                    "address": a["address"],
                    "type": a["script_type"],
                    "is_change": bool(a["is_change"]),
                    "balance_sats": bal,
                    "balance_btc": f"{bal/1e8:.8f}",
                })
            # Recent transactions
            txs = DB.execute("SELECT id, recipient, amount_sats, fee_sats, verdict, severity, created_at FROM txs ORDER BY id DESC LIMIT 20").fetchall()
            self._json({
                "wallet": w,
                "addresses": addr_details,
                "total_balance_sats": total_balance,
                "total_balance_btc": f"{total_balance/1e8:.8f}",
                "transactions": [dict(t) for t in txs],
            })

        elif path == "/api/wallet/create":
            self._json({"error": "use POST"}, 405)

        elif path == "/api/wallet/faucet":
            self._json({"error": "use POST"}, 405)

        elif path == "/api/tx" and False:
            pass

        elif path.startswith("/api/tx/") and path.endswith("/findings"):
            tx_id = path.split("/")[3]
            rows = DB.execute("SELECT * FROM findings WHERE tx_id=?", (tx_id,)).fetchall()
            self._json([dict(r) for r in rows])

        elif path == "/api/sim/scenarios":
            if not DEV_MODE:
                self._json(DEV_ONLY_ERROR, 403)
                return
            from sim.scenarios import list_scenarios
            self._json({"scenarios": list_scenarios()})

        elif path == "/api/test/run":
            if not DEV_MODE:
                self._json(DEV_ONLY_ERROR, 403)
                return
            result = run_all_tests()
            self._json(result)

        elif path == "/api/test/scenarios":
            if not DEV_MODE:
                self._json(DEV_ONLY_ERROR, 403)
                return
            result = run_all_scenarios()
            self._json(result)

        elif path == "/api/test/audit":
            if not DEV_MODE:
                self._json(DEV_ONLY_ERROR, 403)
                return
            result = run_audit_verify()
            self._json(result)

        elif path == "/api/test/host":
            if not DEV_MODE:
                self._json(DEV_ONLY_ERROR, 403)
                return
            result = run_host_checks()
            self._json(result)

        elif path == "/api/test/all":
            if not DEV_MODE:
                self._json(DEV_ONLY_ERROR, 403)
                return
            tests = run_all_tests()
            scenarios = run_all_scenarios()
            audit = run_audit_verify()
            host = run_host_checks()
            self._json({
                "tests": tests,
                "scenarios": scenarios,
                "audit": audit,
                "host": host,
                "timestamp": __import__("datetime").datetime.now().isoformat(),
            })

        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path

        # --- CSRF / cross-origin hardening for every mutating request ---------
        if not self._host_ok():
            self._json({"error": "invalid Host header"}, 400)
            return
        if not self._origin_ok():
            self._json({"error": "cross-origin request rejected"}, 403)
            return
        ctype = self.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if ctype != "application/json":
            self._json({"error": "Content-Type must be application/json"}, 415)
            return
        token = self.headers.get("X-WalletGuard-Token", "")
        if not token or not secrets.compare_digest(token, SESSION_TOKEN):
            self._json({"error": "missing or invalid session token"}, 403)
            return

        # --- bounded body parsing --------------------------------------------
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except (TypeError, ValueError):
            self._json({"error": "invalid Content-Length"}, 400)
            return
        if length < 0:
            self._json({"error": "invalid Content-Length"}, 400)
            return
        if length > MAX_BODY_BYTES:
            self._json({"error": "request body too large"}, 413)
            return
        raw = self.rfile.read(length) if length else b""
        if len(raw) != length:
            self._json({"error": "incomplete request body"}, 400)
            return
        if raw:
            try:
                data = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._json({"error": "invalid JSON body"}, 400)
                return
        else:
            data = {}
        if not isinstance(data, dict):
            self._json({"error": "JSON body must be an object"}, 400)
            return

        with DB_LOCK:
            self._handle_post(path, data)

    def _handle_post(self, path, data):
        global DB
        if path == "/api/alerts" and False:
            pass

        elif path.startswith("/api/alerts/") and path.endswith("/ack"):
            alert_id = path.split("/")[3]
            DB.execute("UPDATE alerts SET status='acknowledged', ack_at=datetime('now') WHERE id=?", (alert_id,))
            DB.commit()
            self._json({"ok": True})

        elif path.startswith("/api/sim/"):
            if not DEV_MODE:
                self._json(DEV_ONLY_ERROR, 403)
                return
            scenario = path.split("/api/sim/")[1]
            if scenario == "advance-clock":
                hours = data.get("hours", 24)
                if isinstance(hours, bool) or not isinstance(hours, int) or not (0 <= hours <= 24):
                    self._json({"error": "hours must be an integer between 0 and 24"}, 400)
                    return
                from core.audit import AuditChain
                from core.state import StateMachine
                sm = StateMachine(DB)
                before = sm.current().value
                sm.advance_clock(hours)
                after = sm.current().value
                AuditChain(DB).append(before, after, f"advance clock by {hours}h (dev)",
                                      None, "dev", sm.expires_at())
                self._json({"ok": True, "state": after,
                            "signing_allowed": sm.is_signing_allowed()[0],
                            "expires_at": sm.expires_at()})
            else:
                from core.testrunner import run_scenario
                result = run_scenario(scenario)
                self._json(result)

        elif path == "/api/db/reset":
            if not DEV_MODE:
                self._json(DEV_ONLY_ERROR, 403)
                return
            from app.config import DB_PATH
            if os.path.exists(DB_PATH):
                os.remove(DB_PATH)
                for ext in ("-wal", "-shm"):
                    p = DB_PATH + ext
                    if os.path.exists(p):
                        os.remove(p)
            DB = _new_db()
            self._json({"ok": True, "message": "Database reset"})

        elif path == "/api/state/clearance":
            from core.state import StateMachine
            sm = StateMachine(DB)
            code = data.get("code", "")
            reason = data.get("reason", "")
            ok, msg = sm.request_clearance(code, reason)
            self._json({"ok": ok, "message": msg})

        elif path == "/api/wallet/create":
            from wallet.keys import create_wallet
            w = create_wallet(DB, network=NETWORK)
            self._json(w)

        elif path == "/api/wallet/faucet":
            from wallet.keys import get_wallet, list_addresses
            from chain.mock import get_chain
            w = get_wallet(DB)
            if w is None:
                self._json({"error": "no wallet"}, 400)
                return
            addrs = list_addresses(DB, w["id"])
            addr = addrs[0]["address"] if addrs else None
            if addr:
                get_chain().faucet(addr, 1_000_000_000)
                self._json({"ok": True, "address": addr, "amount": "10 tBTC"})
            else:
                self._json({"error": "no address"}, 400)

        elif path.startswith("/api/tx/") and path.endswith("/evaluate"):
            tx_id = path.split("/")[3]
            row = DB.execute("SELECT * FROM txs WHERE id=?", (tx_id,)).fetchone()
            if row:
                import json as _j
                from core.rules.registry import evaluate
                from core.engine import max_severity

                raw = row["raw_hex"] or ""
                tx = None
                # raw_hex may hold legacy JSON or the hex of a PSBT / raw tx.
                try:
                    parsed = _j.loads(raw)
                    if isinstance(parsed, dict):
                        tx = parsed
                except Exception:
                    tx = None
                if tx is None and raw:
                    try:
                        from core.psbt import decode_psbt
                        from core.tx import decode_tx
                        blob = bytes.fromhex(raw)
                        if blob[:5] == b"psbt\xff":
                            tx = decode_psbt(blob).get("unsigned_tx")
                        else:
                            tx = decode_tx(raw)
                    except Exception as e:
                        self._json({"error": f"cannot decode stored transaction: {e}"}, 400)
                        return
                if not isinstance(tx, dict):
                    self._json({"error": "stored transaction is empty or undecodable"}, 400)
                    return
                ctx = data.get("context", {})
                findings = evaluate(tx, ctx)
                self._json({"tx_id": tx_id, "findings": [f.to_dict() for f in findings],
                            "verdict": max_severity(findings)})
            else:
                self._json({"error": "tx not found"}, 404)

        else:
            self._json({"error": "not found"}, 404)

    # ----------------------------------------------------------------- outputs
    def _json(self, data, code=200):
        body = json.dumps(data, default=str).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self._security_headers(no_store=True)
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path, ctype=None):
        if not os.path.isfile(path):
            self._json({"error": "not found"}, 404)
            return
        with open(path, "rb") as f:
            content = f.read()
        if ctype is None:
            ext = os.path.splitext(path)[1].lower()
            ctype = {
                ".html": "text/html; charset=utf-8",
                ".css": "text/css",
                ".js": "application/javascript",
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".ico": "image/x-icon",
                ".svg": "image/svg+xml",
            }.get(ext, "application/octet-stream")
        if ctype.startswith("text/html"):
            text = content.decode("utf-8", "replace")
            if "<head>" in text and "/session.js" not in text:
                text = text.replace("<head>", '<head>\n<script src="/session.js"></script>', 1)
            content = text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(content)))
        self._security_headers(no_store=False)
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, fmt, *args):
        pass


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def serve():
    host = os.environ.get("WALLETGUARD_HOST", "127.0.0.1")
    with Server((host, PORT), Handler) as httpd:
        print(f"WalletGuard listening on http://{host}:{PORT}")
        print(f"Live simulator: http://{host}:{PORT}/sim")
        if TOKEN_PATH:
            print(f"Session token: {TOKEN_PATH}")
        httpd.serve_forever()


if __name__ == "__main__":
    serve()
