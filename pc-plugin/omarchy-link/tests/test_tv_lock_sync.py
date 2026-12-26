import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from omarchy_link import lock_sync


class LockSyncTests(unittest.TestCase):
    def test_disabled_by_default_is_noop(self):
        c = mock.Mock()
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(lock_sync.is_enabled({}))
            r1 = lock_sync.on_lock(c, {}, state_dir=Path(tmp))
            r2 = lock_sync.on_unlock(c, {}, state_dir=Path(tmp))
        self.assertEqual(r1["skipped"], "disabled")
        self.assertEqual(r2["skipped"], "disabled")
        c.status.assert_not_called()
        c.request.assert_not_called()

    def test_lock_then_unlock_restores_home(self):
        c = mock.Mock()
        c.status.return_value = {"screensaver": False, "homeVisible": True, "foreground": {"package": "com.omarchytv.home"}}
        cfg = lock_sync.set_enabled({}, True)
        with tempfile.TemporaryDirectory() as tmp:
            r1 = lock_sync.on_lock(c, cfg, state_dir=Path(tmp))
            self.assertEqual(r1["action"], "screensaver")
            c.request.assert_called_with("POST", "/v1/open", {"target": "screensaver"})
            r2 = lock_sync.on_unlock(c, cfg, state_dir=Path(tmp))
            self.assertEqual(r2["restored"], "home")
            c.request.assert_called_with("POST", "/v1/open", {"target": "home"})

    def test_lock_then_unlock_restores_previous_app(self):
        c = mock.Mock()
        c.status.return_value = {"screensaver": False, "homeVisible": False, "foreground": {"package": "org.demo.player"}}
        cfg = lock_sync.set_enabled({}, True)
        with tempfile.TemporaryDirectory() as tmp:
            lock_sync.on_lock(c, cfg, state_dir=Path(tmp))
            r2 = lock_sync.on_unlock(c, cfg, state_dir=Path(tmp))
            self.assertEqual(r2["restored"], "org.demo.player")
            c.launch.assert_called_once_with("org.demo.player")


if __name__ == "__main__":
    unittest.main()
