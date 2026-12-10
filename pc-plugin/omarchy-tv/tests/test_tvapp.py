"""v2.24 the TV web app from the PC (--tv-app, Hisense VIDAA): off by default, the package's own files only."""
import json
import sys
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from omarchy_tv import tvapp  # noqa: E402

PKG = {"index.html": b"<html><script src=\"vidaa-shim.js\"></script></html>", "vidaa-shim.js": b"window.OMARCHY_PLATFORM='vidaa'",
       "fonts/a.ttf": b"\x00\x01"}


class TvAppTest(unittest.TestCase):
    def tearDown(self):
        tvapp.reset()

    def test_off_by_default(self):
        self.assertFalse(tvapp.enabled())
        self.assertEqual(tvapp.get("/tv/")[0], 404)

    def test_serves_the_package_only(self):
        tvapp.from_bytes(tvapp.make_tar(PKG))
        st, ctype, body = tvapp.get("/tv/")
        self.assertEqual((st, ctype), (200, "text/html; charset=utf-8"))
        self.assertIn(b"vidaa-shim.js", body)
        self.assertEqual(tvapp.get("/tv/fonts/a.ttf")[1], "font/ttf")
        for bad in ("/tv/../../etc/passwd", "/tv/%2e%2e/x", "/tv/missing.js", "/tv/../webos.py"):
            self.assertEqual(tvapp.get(bad)[0], 404, bad)
        self.assertIn("script-src 'self'", tvapp.headers()["Content-Security-Policy"])

    def test_bad_packages(self):
        with self.assertRaises(tvapp.TvAppError):
            tvapp.from_bytes(tvapp.make_tar({"app.js": b"x"}))   # no index.html
        with self.assertRaises(tvapp.TvAppError):
            tvapp.load("/nonexistent/x.tar.gz")

    def test_the_bridge_serves_it(self):
        from omarchy_tv import webos
        import threading
        from http.server import ThreadingHTTPServer
        tvapp.from_bytes(tvapp.make_tar(PKG))
        srv = ThreadingHTTPServer(("127.0.0.1", 0), webos.WebOSHandler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            base = f"http://127.0.0.1:{srv.server_address[1]}"
            with urllib.request.urlopen(base + "/tv/vidaa-shim.js") as r:
                self.assertEqual(r.read(), PKG["vidaa-shim.js"])
                self.assertIn("default-src 'self'", r.headers["Content-Security-Policy"])
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen(base + "/tv/nope")
        finally:
            srv.shutdown()


if __name__ == "__main__":
    unittest.main()
