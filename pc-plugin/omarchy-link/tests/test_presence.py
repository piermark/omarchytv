import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from omarchy_link import presence

NEIGH = """192.0.2.30 dev wlan0 lladdr 02:00:00:00:00:30 REACHABLE
192.0.2.31 dev wlan0 lladdr 02:00:00:00:00:31 STALE
192.0.2.32 dev wlan0  FAILED
"""
ARP = """IP address       HW type     Flags       HW address            Mask     Device
192.0.2.30       0x1         0x2         02:00:00:00:00:30     *        wlan0
192.0.2.40       0x1         0x0         00:00:00:00:00:00     *        wlan0
"""


class PresenceTests(unittest.TestCase):
    def test_off_by_default(self):
        self.assertFalse(presence.is_enabled({}))
        runner = mock.Mock()
        r = presence.check({}, tracker=presence.Tracker(), present=True, runner=runner)
        self.assertEqual(r["skipped"], "disabled")
        runner.assert_not_called()

    def test_neighbour_tables(self):
        self.assertTrue(presence.in_neigh(NEIGH, "192.0.2.30"))
        self.assertTrue(presence.in_neigh(NEIGH, "", "02:00:00:00:00:31"))
        self.assertFalse(presence.in_neigh(NEIGH, "192.0.2.32"))
        self.assertFalse(presence.in_neigh(NEIGH, "192.0.2.99"))
        self.assertTrue(presence.in_neigh(ARP, "192.0.2.30"))
        self.assertFalse(presence.in_neigh(ARP, "192.0.2.40"))

    def test_only_lan_targets(self):
        self.assertTrue(presence.lan_target("192.0.2.30"))
        self.assertFalse(presence.lan_target("8.8.8.8"))
        self.assertFalse(presence.lan_target("phone.example.com"))
        cfg = {"presence": {"enabled": True, "phone": "8.8.8.8"}}
        ping = mock.Mock(return_value=True)
        self.assertFalse(presence.probe(cfg, neigh=lambda: "", ping_fn=ping))
        ping.assert_not_called()

    def test_probe_falls_back_to_ping(self):
        cfg = {"presence": {"enabled": True, "phone": "192.0.2.30"}}
        self.assertTrue(presence.probe(cfg, neigh=lambda: NEIGH, ping_fn=mock.Mock(return_value=False)))
        self.assertTrue(presence.probe(cfg, neigh=lambda: "", ping_fn=mock.Mock(return_value=True)))
        self.assertFalse(presence.probe(cfg, neigh=lambda: "", ping_fn=mock.Mock(return_value=False)))

    def test_arrive_and_leave_trigger_scenes(self):
        cfg = presence.set_enabled({"presence": {"arrive": "welcome-home", "leave": "away", "awayAfter": 2}}, True)
        tr = presence.Tracker(2)
        runner = mock.Mock(return_value={"ok": True})
        self.assertIsNone(presence.check(cfg, tracker=tr, present=False, runner=runner)["event"])
        r = presence.check(cfg, tracker=tr, present=True, runner=runner)
        self.assertEqual(r["event"], "arrive")
        runner.assert_called_with("welcome-home", cfg, None)
        self.assertIsNone(presence.check(cfg, tracker=tr, present=False, runner=runner)["event"])
        self.assertIsNone(presence.check(cfg, tracker=tr, present=True, runner=runner)["event"])
        self.assertIsNone(presence.check(cfg, tracker=tr, present=False, runner=runner)["event"])
        r = presence.check(cfg, tracker=tr, present=False, runner=runner)
        self.assertEqual(r["event"], "leave")
        runner.assert_called_with("away", cfg, None)
        self.assertIsNone(presence.check(cfg, tracker=tr, present=False, runner=runner)["event"])


if __name__ == "__main__":
    unittest.main()
