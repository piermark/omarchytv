import datetime as dt
import unittest

from omarchy_link import briefing


class _FakeClient:
    def __init__(self):
        self.calls = []

    def request(self, method, path, body):
        self.calls.append((method, path, body))
        return {"ok": True}


class BriefingTest(unittest.TestCase):
    def test_builds_v222_studio_payload_with_sections_and_speak(self):
        p = briefing.build_payload(
            wake="07:45",
            notes=["Dentist 10:00", "Deploy release"],
            pc_stats={"cpu": 12, "ram": 41, "deploys": [{"name": "api", "status": "ok"}]},
            ai_summary="All overnight jobs green.\nLight rain expected.",
            today=dt.date(2026, 12, 26),
        )
        self.assertEqual(p["wake"], "07:45")
        self.assertEqual(len(p["sections"]), 3)
        self.assertIn("Good morning", p["speak"])
        self.assertIn("All overnight jobs green.", p["speak"])

    def test_cmd_briefing_pushes_to_existing_tv_endpoints(self):
        fc = _FakeClient()
        rc = briefing.cmd_briefing(
            ["--wake", "08:00", "--note", "Test TV", "--show"],
            client_fn=lambda: fc,
            stats_fn=lambda: {"cpu": 5, "ram": 30},
        )
        self.assertEqual(rc, 0)
        self.assertEqual(fc.calls[0][0], "PUT")
        self.assertEqual(fc.calls[0][1], "/v1/briefing")
        self.assertEqual(fc.calls[1][0], "POST")
        self.assertEqual(fc.calls[1][1], "/v1/briefing/show")


if __name__ == "__main__":
    unittest.main()
