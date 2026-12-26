import contextlib
import io
import os
import stat
import unittest
from pathlib import Path
from unittest import mock

import helpers  # noqa: F401  (isolated HOME)
from omarchy_link import cli, doctor, hyprkeys


def run(*args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cli.main(list(args))
    return rc, buf.getvalue()


class Doctor(unittest.TestCase):
    def setUp(self):
        self.h = helpers.TMP / "hypr-doctor"
        self.h.mkdir(exist_ok=True)
        for p in self.h.iterdir():
            p.unlink()
        self.state = Path(os.environ["XDG_STATE_HOME"]) / "omarchy-link"
        self.pairing = self.state / "pairing.json"
        if self.pairing.exists():
            self.pairing.unlink()

    def patches(self):
        return [mock.patch.object(hyprkeys, "HYPR", self.h), mock.patch.object(hyprkeys, "FILE", self.h / "omarchy-tv-keys.conf"),
                mock.patch.object(hyprkeys, "MAIN", self.h / "hyprland.conf"), mock.patch.object(hyprkeys, "LUA_FILE", self.h / "omarchy-tv-keys.lua"),
                mock.patch.object(hyprkeys, "LUA_MAIN", self.h / "hyprland.lua")]

    def doctor(self):
        ps = self.patches()
        for p in ps:
            p.start()
        try:
            return run("doctor")
        finally:
            for p in ps:
                p.stop()

    def test_fresh_pc_reports_without_creating_anything(self):
        rc, out = self.doctor()
        self.assertEqual(rc, 0)
        self.assertIn("not paired yet", out)
        self.assertIn("no hyprland.lua or hyprland.conf", out)
        self.assertFalse(self.pairing.exists())
        self.assertEqual(list(self.h.iterdir()), [])

    def test_lua_tv_keys_written_but_not_loaded_is_a_warning(self):
        (self.h / "hyprland.lua").write_text("-- lua\n")
        (self.h / "omarchy-tv-keys.lua").write_text("-- keys\n")
        rc, out = self.doctor()
        self.assertEqual(rc, 1)
        self.assertIn("Lua config", out)
        self.assertIn("does not load it", out)

    def test_lua_tv_keys_loaded_is_ok_and_never_prints_secrets(self):
        (self.h / "hyprland.lua").write_text('require("hypr.omarchy-tv-keys")\n')
        (self.h / "omarchy-tv-keys.lua").write_text("-- keys\n")
        self.state.mkdir(parents=True, exist_ok=True)
        self.pairing.write_text('{"pcId": "abc", "tv": {"token": "SECRETTOKEN123", "host": "10.9.8.7"}}')
        self.pairing.chmod(0o600)
        before = self.pairing.read_bytes()
        rc, out = self.doctor()
        self.assertEqual(rc, 0)
        self.assertIn("paired with a TV", out)
        self.assertIn("installed and loaded", out)
        self.assertNotIn("SECRETTOKEN123", out)
        self.assertNotIn("10.9.8.7", out)
        self.assertEqual(self.pairing.read_bytes(), before)
        self.assertEqual(stat.S_IMODE(self.pairing.stat().st_mode), 0o600)

    def test_conf_style_still_detected(self):
        (self.h / "hyprland.conf").write_text("source = ~/.config/hypr/omarchy-tv-keys.conf\n")
        (self.h / "omarchy-tv-keys.conf").write_text("# keys\n")
        rc, out = self.doctor()
        self.assertEqual(rc, 0)
        self.assertIn("classic config", out)
        self.assertIn("installed and loaded", out)
