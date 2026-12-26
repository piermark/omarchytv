import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from omarchy_link import scenes

TOML = """
description = "Movie night"
[tv]
open = "home"
launch = "org.example.player"
[hue]
lights = [1, 2]
on = true
bri = 90
"""

HUE_KEY = "huekey-EXAMPLE-not-real"


class HueMock(BaseHTTPRequestHandler):
    calls = []

    def do_PUT(self):
        n = int(self.headers.get("Content-Length", 0))
        HueMock.calls.append((self.path, json.loads(self.rfile.read(n) or b"{}")))
        body = json.dumps([{"success": {}}]).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class ScenesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / "movie-night.toml").write_text(TOML)
        (self.dir / "away.json").write_text(json.dumps({"tv": {"key": "home"}, "hue": {"group": 1, "on": False}}))
        self.on = {"scenes": {"enabled": True}}

    def tearDown(self):
        self.tmp.cleanup()

    def test_off_by_default_does_nothing(self):
        c = mock.Mock()
        put = mock.Mock()
        self.assertFalse(scenes.is_enabled({}))
        r = scenes.run_scene("movie-night", {}, c, directory=self.dir, secrets={}, put=put)
        self.assertEqual(r["skipped"], "disabled")
        c.request.assert_not_called()
        c.launch.assert_not_called()
        put.assert_not_called()

    def test_list_and_load_toml_and_json(self):
        self.assertEqual(scenes.list_scenes(self.dir), ["away", "movie-night"])
        s = scenes.load_scene("movie-night", self.dir)
        self.assertEqual(s["tv"], {"open": "home", "launch": "org.example.player"})
        self.assertEqual(s["hue"]["lights"], ["1", "2"])
        self.assertEqual(scenes.load_scene("away", self.dir)["hue"]["group"], "1")

    def test_run_sets_tv_and_hue_without_leaking_key(self):
        c = mock.Mock()
        put = mock.Mock(return_value=True)
        secrets = {"hue": {"bridge": "192.0.2.10", "username": HUE_KEY}}
        r = scenes.run_scene("movie-night", self.on, c, directory=self.dir, secrets=secrets, put=put)
        self.assertTrue(r["ok"], r)
        c.request.assert_called_once_with("POST", "/v1/open", {"target": "home"})
        c.launch.assert_called_once_with("org.example.player")
        urls = [call.args[0] for call in put.call_args_list]
        self.assertEqual(urls, [f"http://192.0.2.10/api/{HUE_KEY}/lights/1/state",
                                f"http://192.0.2.10/api/{HUE_KEY}/lights/2/state"])
        self.assertEqual(put.call_args_list[0].args[1], {"on": True, "bri": 90})
        self.assertNotIn(HUE_KEY, json.dumps(r))

    def test_real_http_against_mock_bridge(self):
        HueMock.calls = []
        srv = HTTPServer(("127.0.0.1", 0), HueMock)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            secrets = {"hue": {"bridge": f"127.0.0.1:{srv.server_port}", "username": HUE_KEY}}
            r = scenes.run_scene("away", self.on, None, directory=self.dir, secrets=secrets)
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertIn(f"/api/{HUE_KEY}/groups/1/action", [p for p, _ in HueMock.calls])
        self.assertEqual(HueMock.calls[0][1], {"on": False})
        self.assertIn("key home: TV not paired", r["failed"])

    def test_dry_run_sends_nothing(self):
        c = mock.Mock()
        put = mock.Mock()
        r = scenes.run_scene("movie-night", self.on, c, directory=self.dir,
                             secrets={"hue": {"bridge": "192.0.2.10", "username": HUE_KEY}}, put=put, dry_run=True)
        self.assertTrue(r["dryRun"])
        c.request.assert_not_called()
        put.assert_not_called()

    def test_rejects_bad_scenes_and_secrets_in_scene(self):
        (self.dir / "bad.toml").write_text('[hue]\nlights = [1]\nusername = "abc"\n')
        with self.assertRaises(scenes.SceneError):
            scenes.load_scene("bad", self.dir)
        (self.dir / "bad2.toml").write_text('[tv]\nlaunch = "rm -rf /"\n')
        with self.assertRaises(scenes.SceneError):
            scenes.load_scene("bad2", self.dir)
        with self.assertRaises(scenes.SceneError):
            scenes.load_scene("../x", self.dir)
        with self.assertRaises(scenes.SceneError):
            scenes.load_scene("missing", self.dir)

    def test_bridge_must_be_lan_and_missing_key_reported(self):
        with self.assertRaises(scenes.SceneError):
            scenes.lan_bridge("8.8.8.8")
        with self.assertRaises(scenes.SceneError):
            scenes.lan_bridge("example.com")
        self.assertEqual(scenes.lan_bridge("hue.local"), "hue.local")
        r = scenes.run_scene("movie-night", self.on, mock.Mock(), directory=self.dir, secrets={})
        self.assertIn("hue: bridge and key not set in the secrets store", r["failed"])

    def test_secrets_store_must_be_owner_only(self):
        p = self.dir / "secrets.json"
        p.write_text(json.dumps({"hue": {"bridge": "192.0.2.10", "username": HUE_KEY}}))
        os.chmod(p, 0o644)
        self.assertEqual(scenes.read_secrets(p), {})
        os.chmod(p, 0o600)
        self.assertEqual(scenes.read_secrets(p)["hue"]["bridge"], "192.0.2.10")


if __name__ == "__main__":
    unittest.main()
