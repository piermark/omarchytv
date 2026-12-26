import importlib.util
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SYNC_PATH = Path(__file__).resolve().parent / "sync-webtv.py"
spec = importlib.util.spec_from_file_location("sync_webtv", SYNC_PATH)
sync_webtv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync_webtv)


class WebTvSyncTests(unittest.TestCase):
    def test_tracked_webtv_core_matches_webos_app(self):
        out = ROOT / "mobile-companion/app/src/main/assets/webtv"
        diffs = sync_webtv.check_sync(out, root=ROOT, core_only=True)
        self.assertEqual(
            diffs,
            [],
            "mobile-companion/app/src/main/assets/webtv drifted from webos/app/ — "
            "run: python3 mobile-companion/sync-webtv.py --core-only\n" + "\n".join(diffs[:10]),
        )

    def test_full_build_payload_mirrors_vidaa_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "webtv"
            payload = sync_webtv.build_payload(root=ROOT, core_only=False)
            sync_webtv.write_payload(payload, out)
            self.assertIn("vidaa-shim.js", payload)
            self.assertIn("fonts/caskaydia_mono_regular.ttf", payload)
            self.assertNotIn("appinfo.json", payload)
            html = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn('<script src="vidaa-shim.js"></script>\n<script src="compat.js"></script>', html)
            webos_ver = re.search(r'"version"\s*:\s*"([^"]+)"', (ROOT / "webos/app/data.js").read_text(encoding="utf-8")).group(1)
            comp_ver = re.search(r'"version"\s*:\s*"([^"]+)"', (out / "data.js").read_text(encoding="utf-8")).group(1)
            self.assertEqual(comp_ver, webos_ver)

    def test_build_mobile_sh_generates_webtv_at_build_time(self):
        sh = (ROOT / "mobile-companion/build-mobile.sh").read_text(encoding="utf-8")
        self.assertIn("sync-webtv.py", sh)


if __name__ == "__main__":
    unittest.main()
