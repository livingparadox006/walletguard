import os
import tempfile
import unittest

from app.db import init_db
from alerts.router import AlertRouter, channels_for
from alerts import smtp, desktop


class TestAlerts(unittest.TestCase):
    def setUp(self):
        self.conn = init_db(":memory:")
        self.tmp = tempfile.mkdtemp()
        os.environ["WALLETGUARD_OUTBOX"] = os.path.join(self.tmp, "outbox")
        os.environ["WALLETGUARD_DESKTOP_LOG"] = os.path.join(self.tmp, "desktop.log")
        desktop.clear_toasts()

    def tearDown(self):
        self.conn.close()
        for k in ("WALLETGUARD_OUTBOX", "WALLETGUARD_DESKTOP_LOG"):
            os.environ.pop(k, None)

    def test_routing_sets(self):
        self.assertEqual(channels_for("CRITICAL"), {"dashboard", "desktop", "email"})
        self.assertEqual(channels_for("HIGH"), {"dashboard", "desktop", "email"})
        self.assertEqual(channels_for("MEDIUM"), {"dashboard", "desktop"})
        self.assertEqual(channels_for("LOW"), {"dashboard"})
        self.assertEqual(channels_for("INFO"), {"dashboard"})

    def test_critical_creates_alert(self):
        r = AlertRouter(self.conn).route_alert("CRITICAL", "t", "b", rule_id="WG-001", tx_id=1, evidence={}, audit_head="abc")
        self.assertIsNotNone(r)
        self.assertEqual(r["severity"], "CRITICAL")
        # desktop fallback + email file
        outbox = os.environ["WALLETGUARD_OUTBOX"]
        self.assertTrue(any(f.endswith(".eml") for f in os.listdir(outbox)))
        self.assertTrue(os.path.exists(os.environ["WALLETGUARD_DESKTOP_LOG"]))

    def test_dedupe_suppresses(self):
        r1 = AlertRouter(self.conn).route_alert("HIGH", "t", "b", rule_id="WG-002", tx_id=2)
        self.assertIsNotNone(r1)
        r2 = AlertRouter(self.conn).route_alert("HIGH", "t", "b", rule_id="WG-002", tx_id=2)
        self.assertEqual(r2.get("status"), "suppressed")

    def test_smtp_file_mode(self):
        res = smtp.send_email("subj", "text body", "<p>html</p>")
        self.assertEqual(res["status"], "file")
        self.assertTrue(os.path.exists(res["path"]))
        content = open(res["path"]).read()
        self.assertIn("subj", content)

    def test_desktop_fallback(self):
        res = desktop.notify("title", "body")
        self.assertEqual(res["method"], "fallback")
        self.assertTrue(os.path.exists(os.environ["WALLETGUARD_DESKTOP_LOG"]))
        self.assertGreaterEqual(len(desktop.get_toasts()), 1)


if __name__ == "__main__":
    unittest.main()
