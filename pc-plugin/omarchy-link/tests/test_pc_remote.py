import json
import os
import socket
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from omarchy_link import pc_remote


class PcRemoteTests(unittest.TestCase):
    def test_off_by_default(self):
        mpv, hypr = mock.Mock(), mock.Mock()
        self.assertFalse(pc_remote.is_enabled({}))
        r = pc_remote.handle_key("play_pause", {}, mpv=mpv, hypr=hypr)
        self.assertEqual(r["skipped"], "disabled")
        mpv.assert_not_called()
        hypr.assert_not_called()

    def test_allowlist_and_fixed_actions(self):
        cfg = pc_remote.set_enabled({}, True)
        mpv, hypr = mock.Mock(return_value=True), mock.Mock(return_value=True)
        r = pc_remote.handle_key("play_pause", cfg, mpv=mpv, hypr=hypr)
        self.assertTrue(r["ok"])
        self.assertEqual(mpv.call_args.args[1], ["cycle", "pause"])
        r = pc_remote.handle_key("right", cfg, mpv=mpv, hypr=hypr)
        self.assertEqual(hypr.call_args.args[0], ["movefocus", "r"])
        r = pc_remote.handle_key("stop", cfg, mpv=mpv, hypr=hypr)   # known key, not in default allowlist
        self.assertEqual(r["skipped"], "not_allowed")
        r = pc_remote.handle_key("exec rm", cfg, mpv=mpv, hypr=hypr)
        self.assertEqual(r["skipped"], "unknown_key")

    def test_custom_map_cannot_run_arbitrary_commands(self):
        cfg = pc_remote.set_enabled({"pc_remote": {"allow": ["select"], "map": {"select": {"mpv": "exec touch /tmp/x"}}}}, True)
        mpv = mock.Mock(return_value=True)
        r = pc_remote.handle_key("select", cfg, mpv=mpv, hypr=mock.Mock())
        self.assertEqual(r["skipped"], "unknown_action")
        mpv.assert_not_called()
        cfg = pc_remote.set_enabled({"pc_remote": {"map": {"up": {"hypr": "exec kitty"}}}}, True)
        hypr = mock.Mock()
        self.assertEqual(pc_remote.handle_key("up", cfg, mpv=mock.Mock(), hypr=hypr)["skipped"], "unknown_action")
        hypr.assert_not_called()

    def test_mpv_ipc_socket(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "mpv.sock")
            srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            srv.bind(path)
            srv.listen(1)
            got = []

            def serve():
                c, _ = srv.accept()
                got.append(c.recv(4096))
                c.sendall(b'{"error":"success"}\n')
                c.close()

            t = threading.Thread(target=serve)
            t.start()
            cfg = pc_remote.set_enabled({"pc_remote": {"mpv_socket": path}}, True)
            r = pc_remote.handle_key("next", cfg, hypr=mock.Mock())
            t.join(5)
            srv.close()
        self.assertTrue(r["ok"])
        self.assertEqual(json.loads(got[0].decode()), {"command": ["playlist-next"]})

    def test_missing_mpv_socket_fails_quietly(self):
        cfg = pc_remote.set_enabled({"pc_remote": {"mpv_socket": "/nonexistent/mpv.sock"}}, True)
        self.assertFalse(pc_remote.handle_key("play_pause", cfg)["ok"])


if __name__ == "__main__":
    unittest.main()
