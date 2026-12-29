import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from omarchy_link import photos  # noqa: E402

FAKE_JPG = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01"
FAKE_MP4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00"


class PhotosSlideshowTests(unittest.TestCase):
    def test_detect_media_kind(self):
        self.assertEqual(("photo", "jpg"), photos.detect_media_kind(FAKE_JPG))
        self.assertEqual(("video", "mp4"), photos.detect_media_kind(FAKE_MP4))
        self.assertIsNone(photos.detect_media_kind(b"<html>not media</html>"))

    def test_sync_folder_and_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "src"
            cache = Path(d) / "cache"
            src.mkdir()
            (src / "a.jpg").write_bytes(FAKE_JPG)
            (src / "b.mp4").write_bytes(FAKE_MP4)
            (src / "evil.jpg").write_bytes(b"#!/bin/sh\nrm -rf /")
            n = photos.sync_folder(src, cache)
            self.assertEqual(2, n)
            man = photos.build_manifest(cache, "http://192.168.1.5:8767")
            self.assertEqual(2, len(man["items"]))
            kinds = sorted(i["kind"] for i in man["items"])
            self.assertEqual(["photo", "video"], kinds)

    def test_shared_album_and_picker_parsing(self):
        html = "x https://lh3.googleusercontent.com/pw/AP1GczTestPhoto1234567890abcdef y"
        urls = photos.extract_shared_album_urls(html, max_dim=1280)
        self.assertEqual(1, len(urls))
        self.assertTrue(urls[0].endswith("=w1280-h1280"))

        picker = {
            "mediaItems": [
                {"mediaFile": {"baseUrl": "https://lh3.googleusercontent.com/p/abc", "mimeType": "image/jpeg"}},
                {"mediaFile": {"baseUrl": "https://lh3.googleusercontent.com/p/vid", "mimeType": "video/mp4"}},
            ]
        }
        parsed = photos.parse_picker_media_items(picker, max_dim=1920)
        self.assertEqual(2, len(parsed))
        self.assertEqual("photo", parsed[0][1])
        self.assertEqual("video", parsed[1][1])
        self.assertTrue(parsed[1][0].endswith("=dv"))

    def test_secrets_require_owner_only_permissions(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "secrets.json"
            p.write_text(json.dumps({"google_photos": {"client_id": "abc"}}))
            os.chmod(p, 0o644)
            self.assertEqual({}, photos.read_google_secrets(p))
            os.chmod(p, 0o600)
            self.assertEqual({"client_id": "abc"}, photos.read_google_secrets(p))

    def test_lan_server_blocks_traversal_and_serves_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            cache = Path(d) / "cache"
            cache.mkdir()
            (cache / "ok.jpg").write_bytes(FAKE_JPG)
            srv = photos.make_lan_server(cache, "127.0.0.1", 0)
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/manifest.json", timeout=5) as r:
                    man = json.loads(r.read().decode("utf-8"))
                self.assertEqual(1, len(man["items"]))
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/media/..%2Fetc%2Fpasswd", timeout=5)
                self.assertEqual(400, ctx.exception.code)
            finally:
                srv.shutdown()
                srv.server_close()


if __name__ == "__main__":
    unittest.main()
