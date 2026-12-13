"""HTTP API hardening: CSRF gates, Host/Origin checks, traversal, body cap.

app.main opens the DB at import time, so the temp DB path and DEV mode are
installed before it is imported. The server runs in-process on port 0; the
session token is read from data/server.token (written next to the temp DB).
"""
import http.client
import json
import os
import stat
import tempfile
import threading
import unittest
from unittest import mock

_TMPDIR = tempfile.mkdtemp(prefix="walletguard-api-")
os.environ["WALLETGUARD_DEV"] = "1"

import app.config as app_config  # noqa: E402

app_config.DB_PATH = os.path.join(_TMPDIR, "api.db")
app_config.DEV_MODE = True

import app.db as app_db  # noqa: E402

app_db.DB_PATH = app_config.DB_PATH

import app.main as main  # noqa: E402


class TestAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = main.Server(("127.0.0.1", 0), main.Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        with open(main.TOKEN_PATH, encoding="utf-8") as fh:
            cls.token = fh.read().strip()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    # -- helpers ------------------------------------------------------
    def _request(self, method, path, body=None, headers=None, host=None,
                 token=False, origin=False, content_type="application/json"):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        h = {"Host": host if host is not None else f"127.0.0.1:{main.PORT}"}
        if token:
            h["X-WalletGuard-Token"] = self.token
        if origin:
            h["Origin"] = f"http://127.0.0.1:{main.PORT}"
        if content_type and body is not None:
            h["Content-Type"] = content_type
        if headers:
            h.update(headers)
        payload = body.encode() if isinstance(body, str) else body
        try:
            conn.request(method, path, body=payload, headers=h)
            resp = conn.getresponse()
            return resp.status, dict(resp.getheaders()), resp.read()
        finally:
            conn.close()

    def _post_headers(self):
        return {"Host": f"127.0.0.1:{main.PORT}",
                "Origin": f"http://127.0.0.1:{main.PORT}",
                "Content-Type": "application/json",
                "X-WalletGuard-Token": self.token}

    # -- token file ---------------------------------------------------
    def test_token_file_exists_and_is_private(self):
        self.assertTrue(os.path.exists(main.TOKEN_PATH))
        mode = stat.S_IMODE(os.stat(main.TOKEN_PATH).st_mode)
        self.assertEqual(mode, 0o600)
        self.assertEqual(self.token, main.SESSION_TOKEN)

    # -- GET basics ---------------------------------------------------
    def test_get_state_200(self):
        status, headers, raw = self._request("GET", "/api/state")
        self.assertEqual(status, 200)
        data = json.loads(raw)
        self.assertIn(data["state"], ("NORMAL", "SUSPICIOUS", "LOCKDOWN"))
        self.assertIsInstance(data["signing_allowed"], bool)

    def test_get_alerts_200(self):
        status, _, raw = self._request("GET", "/api/alerts")
        self.assertEqual(status, 200)
        self.assertIsInstance(json.loads(raw), list)

    def test_get_health_200(self):
        status, _, raw = self._request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["status"], "ok")

    def test_static_file_served(self):
        status, headers, raw = self._request("GET", "/static/style.css")
        self.assertEqual(status, 200)
        self.assertIn("text/css", headers["Content-Type"])
        self.assertGreater(len(raw), 0)

    def test_static_traversal_404(self):
        paths = [
            "/static/../app/main.py",
            "/static/%2e%2e/app/main.py",
            "/static/..%2fapp/main.py",
            "/static/%2e%2e%2fapp%2fmain.py",
            "/static/../../etc/passwd",
            "/static/..%2f..%2fapp%2fmain.py",
        ]
        for path in paths:
            with self.subTest(path=path):
                status, _, _ = self._request("GET", path)
                self.assertEqual(status, 404)

    def test_no_access_control_allow_origin_header(self):
        for path in ("/api/state", "/static/style.css"):
            with self.subTest(path=path):
                _, headers, _ = self._request("GET", path)
                self.assertNotIn("Access-Control-Allow-Origin", headers)

    def test_security_headers_present(self):
        _, headers, _ = self._request("GET", "/api/state")
        self.assertIn("default-src 'self'", headers["Content-Security-Policy"])
        self.assertEqual(headers["X-Frame-Options"], "DENY")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")

    # -- Host / Origin checks -----------------------------------------
    def test_host_check_400(self):
        status, _, raw = self._request("GET", "/api/state", host="evil.example")
        self.assertEqual(status, 400)
        self.assertIn("Host", json.loads(raw)["error"])

    def test_host_wrong_port_400(self):
        status, _, _ = self._request(
            "GET", "/api/state", host=f"127.0.0.1:{main.PORT + 1}")
        self.assertEqual(status, 400)

    def test_session_token_cross_origin_403(self):
        status, _, _ = self._request("GET", "/api/session/token",
                                    headers={"Origin": "http://evil.example"})
        self.assertEqual(status, 403)

    # -- POST gates ----------------------------------------------------
    def test_post_wrong_content_type_415(self):
        headers = self._post_headers()
        headers["Content-Type"] = "text/plain"
        status, _, _ = self._request("POST", "/api/db/reset", body="{}",
                                    headers=headers)
        self.assertEqual(status, 415)

    def test_post_missing_token_403(self):
        headers = self._post_headers()
        del headers["X-WalletGuard-Token"]
        status, _, _ = self._request("POST", "/api/db/reset", body="{}",
                                    headers=headers)
        self.assertEqual(status, 403)

    def test_post_bad_token_403(self):
        headers = self._post_headers()
        headers["X-WalletGuard-Token"] = "deadbeef"
        status, _, _ = self._request("POST", "/api/db/reset", body="{}",
                                    headers=headers)
        self.assertEqual(status, 403)

    def test_post_cross_origin_403(self):
        headers = self._post_headers()
        headers["Origin"] = "http://evil.example"
        status, _, _ = self._request("POST", "/api/db/reset", body="{}",
                                    headers=headers)
        self.assertEqual(status, 403)

    def test_post_bad_host_400(self):
        headers = self._post_headers()
        headers["Host"] = "evil.example"
        status, _, _ = self._request("POST", "/api/db/reset", body="{}",
                                    headers=headers)
        self.assertEqual(status, 400)

    def test_post_invalid_json_400(self):
        status, _, raw = self._request("POST", "/api/db/reset",
                                      body="{not json",
                                      headers=self._post_headers())
        self.assertEqual(status, 400)
        self.assertIn("JSON", json.loads(raw)["error"])

    def test_post_non_object_json_400(self):
        status, _, _ = self._request("POST", "/api/db/reset", body="[1, 2]",
                                    headers=self._post_headers())
        self.assertEqual(status, 400)

    def test_post_body_too_large_413(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            conn.putrequest("POST", "/api/db/reset", skip_host=True)
            for key, value in self._post_headers().items():
                conn.putheader(key, value)
            conn.putheader("Content-Length", str(64 * 1024 + 1))
            conn.endheaders()
            resp = conn.getresponse()
            self.assertEqual(resp.status, 413)
            resp.read()
        finally:
            conn.close()

    # -- DEV_MODE gating ----------------------------------------------
    def test_sim_scenarios_403_without_dev_mode(self):
        with mock.patch.object(main, "DEV_MODE", False):
            status, _, _ = self._request("GET", "/api/sim/scenarios")
        self.assertEqual(status, 403)

    def test_sim_scenarios_200_with_dev_mode(self):
        status, _, raw = self._request("GET", "/api/sim/scenarios")
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(raw)["scenarios"]), 8)

    def test_post_sim_403_without_dev_mode(self):
        with mock.patch.object(main, "DEV_MODE", False):
            status, _, _ = self._request("POST", "/api/sim/clean", body="{}",
                                        headers=self._post_headers())
        self.assertEqual(status, 403)

    def test_test_audit_403_without_dev_mode(self):
        # /api/test/audit is DEV_MODE-gated like /api/test/scenarios and
        # /api/test/all (also run/host).
        with mock.patch.object(main, "DEV_MODE", False):
            status, _, _ = self._request("GET", "/api/test/audit")
        self.assertEqual(status, 403)

    def test_tx_evaluate_returns_json(self):
        # raw_hex holds the hex of a serialized tx/PSBT; the endpoint decodes
        # it before evaluating (previously it fed it to json.loads and crashed).
        cur = main.DB.execute(
            "INSERT INTO txs (wallet_id, psbt_sha256, raw_hex, direction, amount_sats, "
            "fee_sats, recipient, created_at) VALUES (NULL,?,?,?,?,?,?,?)",
            ("ab" * 32, "01000000000000000000", "out", 1000, 10, "tb1qtest",
             "2026-01-01T00:00:00+00:00"),
        )
        main.DB.commit()
        tx_id = cur.lastrowid
        with mock.patch.object(main.Server, "handle_error", lambda *args: None):
            status, _, raw = self._request(
                "POST", f"/api/tx/{tx_id}/evaluate", body="{}",
                headers=self._post_headers())
        self.assertEqual(status, 200)
        self.assertIn("findings", json.loads(raw))

    def test_reset_403_without_dev_mode(self):
        with mock.patch.object(main, "DEV_MODE", False):
            status, _, _ = self._request("POST", "/api/db/reset", body="{}",
                                        headers=self._post_headers())
        self.assertEqual(status, 403)

    # -- full-stack reset (runs last: it replaces the DB) ---------------
    def test_z_reset_200_with_all_gates_passed(self):
        status, _, raw = self._request("POST", "/api/db/reset", body="{}",
                                      headers=self._post_headers())
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw), {"ok": True, "message": "Database reset"})
        status, _, raw = self._request("GET", "/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["state"], "NORMAL")


if __name__ == "__main__":
    unittest.main()
