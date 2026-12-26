import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from omarchy_link import tv_screenshot


class TvScreenshotTests(unittest.TestCase):
    def test_capture_full_uses_grim(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "shot.png"
            calls = []
            def fake_run(cmd, **kw):
                calls.append(cmd)
                out.write_bytes(b"\x89PNG\r\n\x1a\nFAKE")
                return mock.Mock(returncode=0, stdout="", stderr="")
            p = tv_screenshot.capture_screenshot(
                region=False, out_path=out,
                which_fn=lambda n: "/usr/bin/grim" if n == "grim" else None,
                run_fn=fake_run,
            )
            self.assertEqual(p, out)
            self.assertEqual(calls, [["grim", str(out)]])

    def test_capture_region_uses_slurp_and_grim(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "region.png"
            calls = []
            def fake_run(cmd, **kw):
                calls.append(cmd)
                if cmd[0] == "slurp":
                    return mock.Mock(returncode=0, stdout="10,20 300x200\n", stderr="")
                out.write_bytes(b"\x89PNG\r\n\x1a\nFAKE")
                return mock.Mock(returncode=0, stdout="", stderr="")
            p = tv_screenshot.capture_screenshot(
                region=True, out_path=out,
                which_fn=lambda n: f"/usr/bin/{n}" if n in ("grim", "slurp") else None,
                run_fn=fake_run,
            )
            self.assertEqual(p, out)
            self.assertEqual(calls[0], ["slurp"])
            self.assertEqual(calls[1], ["grim", "-g", "10,20 300x200", str(out)])

    def test_send_screenshot_cleans_up_temp_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_png = Path(tmp) / "temp.png"
            tmp_png.write_bytes(b"\x89PNG\r\n\x1a\nDATA")
            fake_client = mock.Mock()
            with mock.patch.object(tv_screenshot.cast, "via_link", return_value={"ok": True}) as via:
                res = tv_screenshot.send_screenshot(fake_client, region=False, capture_fn=lambda region: tmp_png)
            self.assertTrue(res["ok"])
            self.assertFalse(tmp_png.exists(), "temporary screenshot file must be deleted after send")
            via.assert_called_once()
            self.assertFalse(via.call_args.kwargs["serve_ok"])


if __name__ == "__main__":
    unittest.main()
