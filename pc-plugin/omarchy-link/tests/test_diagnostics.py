import json
import tempfile
import unittest
from pathlib import Path

from omarchy_link import diagnostics


class DiagnosticsTest(unittest.TestCase):
    def test_redacts_ips_macs_emails_hosts_and_users(self):
        raw = {
            "launcherVersion": "2.24.0",
            "network": {"lan": "192.0.2.15", "tailnet": "100.64.1.2"},
            "log": [
                "paired bob@example.org at 192.0.2.15:47800 mac aa:bb:cc:dd:ee:ff",
                "path /home/bob/config host mypc.local",
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            saved = diagnostics.save_diagnostics(raw, out_dir=Path(td), now=1766700000)
            self.assertTrue(saved.exists())
            text = saved.read_text(encoding="utf-8")
            for forbidden in ("bob@example.org", "192.0.2.15", "100.64.1.2", "aa:bb:cc:dd:ee:ff", "/home/bob", "mypc.local"):
                self.assertNotIn(forbidden, text)
            parsed = json.loads(text)
            self.assertEqual(parsed["launcherVersion"], "2.24.0")

    def test_rejects_oversized_payload(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                diagnostics.save_diagnostics({"big": "x" * (diagnostics.MAX_BYTES + 10)}, out_dir=Path(td))


if __name__ == "__main__":
    unittest.main()
