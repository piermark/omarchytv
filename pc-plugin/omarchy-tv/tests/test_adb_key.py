import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from omarchy_tv import adb_key


class Fake:
    def __init__(self, state="device", rc=0):
        self.calls, self.state, self.rc = [], state, rc

    def __call__(self, cmd, **kw):
        self.calls.append(cmd)
        out = self.state if cmd[-1] == "get-state" else ""
        return type("P", (), {"returncode": self.rc if "keyevent" in cmd else 0, "stdout": out})()


class TestAdbKey(unittest.TestCase):
    def test_keys(self):
        self.assertEqual(adb_key.keycode("up"), "KEYCODE_DPAD_UP")
        self.assertEqual(adb_key.keycode("input"), "KEYCODE_TV_INPUT")
        self.assertEqual(adb_key.keycode("7"), "KEYCODE_7")
        self.assertEqual(adb_key.keycode("KEYCODE_MEDIA_STOP"), "KEYCODE_MEDIA_STOP")
        self.assertEqual(adb_key.keycode("187"), "187")
        for bad in ("KEYCODE_X; reboot", "rm -rf", "999", ""):
            with self.assertRaises(ValueError):
                adb_key.keycode(bad)

    def test_usage(self):
        self.assertEqual(adb_key.run(["up"], runner=None, say=lambda s: None), 2)
        self.assertEqual(adb_key.run(["--tv", "tv.local:5555"], runner=None, say=lambda s: None), 2)
        self.assertEqual(adb_key.run(["up", "down", "--tv", "tv.local:5555"], runner=None, say=lambda s: None), 2)
        self.assertEqual(adb_key.run(["up", "--tv", "tv.local:5555;id"], runner=None, say=lambda s: None), 2)

    def test_one_key_then_disconnect(self):
        f = Fake()
        self.assertEqual(adb_key.run(["input", "--tv", "tv.local:5555"], runner=f, say=lambda s: None), 0)
        self.assertEqual(f.calls[0], ["adb", "connect", "tv.local:5555"])
        self.assertIn(["adb", "-s", "tv.local:5555", "shell", "input", "keyevent", "KEYCODE_TV_INPUT"], f.calls)
        self.assertEqual(f.calls[-1], ["adb", "disconnect", "tv.local:5555"])

    def test_lock_closes_network_adb(self):
        f = Fake()
        self.assertEqual(adb_key.run(["home", "--tv", "tv.local:5555", "--lock"], runner=f, say=lambda s: None), 0)
        self.assertEqual(f.calls[-1], ["adb", "-s", "tv.local:5555", "usb"])

    def test_not_authorised_sends_nothing(self):
        f = Fake(state="unauthorized")
        said = []
        self.assertEqual(adb_key.run(["up", "--tv", "tv.local:5555"], runner=f, say=said.append), 1)
        self.assertFalse([c for c in f.calls if "keyevent" in c])
        self.assertIn("Wireless debugging", said[0])
        self.assertEqual(f.calls[-1], ["adb", "disconnect", "tv.local:5555"])


if __name__ == "__main__":
    unittest.main()
