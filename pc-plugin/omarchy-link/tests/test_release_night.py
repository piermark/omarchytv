import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from omarchy_link import netpolicy, release_night


class ReleaseNightTests(unittest.TestCase):
    def setUp(self):
        self._prev_offline = netpolicy.offline
        netpolicy.offline = False

    def tearDown(self):
        netpolicy.offline = self._prev_offline

    def test_disabled_by_default_makes_no_network_calls(self):
        fetch = mock.Mock()
        c = mock.Mock()
        with tempfile.TemporaryDirectory() as tmp:
            res = release_night.check_release(c, {}, state_dir=Path(tmp), fetch_fn=fetch)
        self.assertEqual(res["skipped"], "disabled")
        fetch.assert_not_called()

    def test_offline_mode_blocks_all_release_checks(self):
        fetch = mock.Mock()
        c = mock.Mock()
        cfg = release_night.set_enabled({"offline": True}, True)
        with tempfile.TemporaryDirectory() as tmp:
            r1 = release_night.check_release(c, cfg, force=True, state_dir=Path(tmp), fetch_fn=fetch)
            self.assertEqual(r1["skipped"], "offline")
            netpolicy.offline = True
            r2 = release_night.check_release(c, release_night.set_enabled({}, True), force=True, state_dir=Path(tmp), fetch_fn=fetch)
            self.assertEqual(r2["skipped"], "offline")
        fetch.assert_not_called()

    def test_new_release_shows_tv_card_and_caches_politely(self):
        fetch = mock.Mock(return_value=(200, {"tag_name": "v4.7.0", "body": "- Fast boot\n- New themes"}, '"etag-1"'))
        c = mock.Mock()
        cfg = release_night.set_enabled({}, True)
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            with mock.patch.object(release_night.cast, "via_link", return_value={"ok": True}) as via:
                r1 = release_night.check_release(c, cfg, state_dir=td, fetch_fn=fetch, now_fn=lambda: 10000)
                self.assertTrue(r1["new_release"])
                self.assertEqual(r1["tag"], "v4.7.0")
                self.assertEqual(r1["offer"], "omarchy-update")
                self.assertFalse(r1["cached"])
                via.assert_called_once()
                # Second check within TTL uses cache and makes zero API calls
                r2 = release_night.check_release(c, cfg, state_dir=td, fetch_fn=fetch, now_fn=lambda: 10500)
                self.assertFalse(r2["new_release"])
                self.assertTrue(r2["cached"])
        self.assertEqual(fetch.call_count, 1)

    def test_update_never_runs_without_confirmation_and_celebrates_or_alarms(self):
        c = mock.Mock()
        run_mock = mock.Mock()
        r0 = release_night.run_update(c, confirm=False, run_fn=run_mock)
        self.assertEqual(r0["skipped"], "confirmation_required")
        run_mock.assert_not_called()

        with mock.patch.object(release_night.cast, "via_link", return_value={"ok": True}):
            run_mock.return_value = mock.Mock(returncode=0)
            ok = release_night.run_update(c, confirm=True, run_fn=run_mock)
            self.assertTrue(ok["ok"])
            self.assertEqual(ok["tv_state"], "celebrate")

            run_mock.return_value = mock.Mock(returncode=1)
            fail = release_night.run_update(c, confirm=True, run_fn=run_mock)
            self.assertFalse(fail["ok"])
            self.assertEqual(fail["tv_state"], "alarm")


if __name__ == "__main__":
    unittest.main()
