"""v2.23 the PC's camera on the TV: the local page's three calls go signed to the TV, the page is only on
127.0.0.1 behind a random path with the Host checked, and the TV's owner decides (mock: allow, deny)."""
import http.client
import json
import threading
import time
import unittest

import helpers
from helpers import cli
from mock_tv import MockTV, TV_223
from omarchy_link import camera, config
from omarchy_link import client as link

OFFER = "v=0\r\no=- 1 2 IN IP4 127.0.0.1\r\ns=-\r\n"


class Camera(unittest.TestCase):
    def setUp(self):
        helpers.reset_pc_state()
        self.tv = MockTV(helpers.TMP / f"cam-{self.id().rsplit('.', 1)[-1]}", code="123456").start()
        cli("pair", f"127.0.0.1:{self.tv.port}", "--code", self.tv.code)
        p = config.Pairing.load()
        self.c = link.Client(p.tv, p.pc_id, False)

    def tearDown(self):
        self.tv.close()

    def test_an_older_tv_says_so(self):
        st, out = camera.Bridge(self.c).offer({"sdp": OFFER})
        self.assertIn("update OmarchyTV to 2.23", out["message"])
        r = cli("camera", check=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("no camera screen", r.stderr)

    def test_offer_answer_hangup(self):
        self.tv.extra_caps = list(TV_223)
        b = camera.Bridge(self.c)
        self.assertEqual(b.offer({"sdp": "nope"})[0], 400)
        st, out = b.offer({"sdp": OFFER})
        self.assertEqual(out["id"], "c1")
        self.assertEqual(self.tv.rtc["offer"], OFFER)
        a = b.answer()[1]
        self.assertEqual((a["state"], a["id"]), ("answered", "c1"))
        self.assertIn("mock-answer", a["answer"])
        b.hangup()
        self.assertEqual(b.answer()[1]["state"], "ended")
        self.tv.rtc_consent = "deny"
        b.offer({"sdp": OFFER})
        self.assertEqual(b.answer()[1]["reason"], "declined on the TV")

    def test_the_local_page_is_private_and_drives_the_call(self):
        self.tv.extra_caps = list(TV_223)
        said, urls = [], []
        orig = camera._open
        camera._open = urls.append
        try:
            t = threading.Thread(target=camera.serve, args=(self.c,), kwargs={"say": said.append, "idle_s": 5}, daemon=True)
            t.start()
            for _ in range(50):
                if urls:
                    break
                time.sleep(0.1)
        finally:
            camera._open = orig
        url = urls[0]
        port, path = int(url.split(":")[2].split("/")[0]), "/" + url.split("/", 3)[3].rstrip("/")
        self.assertGreaterEqual(len(path), 20)   # a random path

        def req(method, p, body=None, host=f"127.0.0.1:{port}"):
            h = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            h.putrequest(method, p, skip_host=True)
            h.putheader("Host", host)
            data = json.dumps(body).encode() if body is not None else b""
            h.putheader("Content-Length", str(len(data)))
            h.endheaders(data)
            r = h.getresponse()
            out = r.status, r.read()
            h.close()
            return out

        self.assertEqual(req("GET", "/")[0], 404)                                  # no path, no page
        self.assertEqual(req("GET", path + "/", host="evil.example:80")[0], 404)   # DNS rebinding
        st, page = req("GET", path + "/")
        self.assertEqual(st, 200)
        self.assertIn(b"getUserMedia", page)
        st, out = req("POST", path + "/offer", {"sdp": OFFER})
        self.assertEqual(json.loads(out)["id"], "c1")
        self.assertEqual(json.loads(req("GET", path + "/answer")[1])["state"], "answered")
        req("POST", path + "/hangup", {})
        t.join(10)
        self.assertFalse(t.is_alive())
        self.assertGreaterEqual(self.tv.hangups, 1)
        self.assertEqual(said[-1], "Camera call ended")


if __name__ == "__main__":
    unittest.main()
