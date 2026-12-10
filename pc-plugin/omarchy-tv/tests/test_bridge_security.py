"""2.23.3 (audit follow-up): the LG / Samsung bridge listens on this PC and its LAN address only, and a browser page
from any other origin (a public website open on a PC of the LAN) gets 403, never "Access-Control-Allow-Origin: *"."""
import http.client
import os
import sys
import threading
import unittest
from http.server import HTTPServer
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "omarchy-link", "lib"))
from omarchy_tv import agent_inbox, webos  # noqa: E402


class OriginRules(unittest.TestCase):
    def test_who_may_call(self):
        with mock.patch.object(agent_inbox, "tailnet_on", return_value=False):
            for o in ("null", "file://", "file:///index.html", "app://OmarchyTV0.OmarchyTV", "http://localhost:3000",
                      "http://127.0.0.1:8765", "http://192.168.1.20:8765", "http://10.0.0.7", "http://[fd00::5]:8765"):
                self.assertTrue(webos.origin_ok(o), o)
            for o in ("https://evil.example", "http://8.8.8.8", "http://100.100.1.1:8765", "http://192.168.1.20.evil.example",
                      "javascript:alert(1)", "", "http://192.168.1.20/path", "ftp://192.168.1.20"):
                self.assertFalse(webos.origin_ok(o), o)
        with mock.patch.object(agent_inbox, "tailnet_on", return_value=True):
            self.assertTrue(webos.origin_ok("http://100.100.1.1:8765"))   # the tailnet, only with the switch on

    def test_default_binds_are_never_every_interface(self):
        self.assertEqual(webos.default_binds(tailnet_on=False, lan="192.168.1.5"), ["127.0.0.1", "192.168.1.5"])
        self.assertEqual(webos.default_binds(tailnet_on=True, lan="192.168.1.5", tailnet="100.101.102.103"),
                         ["127.0.0.1", "192.168.1.5", "100.101.102.103"])
        self.assertEqual(webos.default_binds(tailnet_on=False, lan=""), ["127.0.0.1"])   # no LAN: this PC only
        self.assertNotIn("0.0.0.0", webos.default_binds(tailnet_on=True))

    def test_lan_address_is_private_or_none(self):
        a = webos.lan_address()
        if a is not None:
            import ipaddress
            self.assertTrue(agent_inbox.lan_ip(ipaddress.ip_address(a), False))


class OriginGate(unittest.TestCase):
    def setUp(self):
        self.srv = HTTPServer(("127.0.0.1", 0), webos.WebOSHandler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.tn = mock.patch.object(agent_inbox, "tailnet_on", return_value=False)
        self.tn.start()

    def tearDown(self):
        self.tn.stop()
        self.srv.shutdown()
        self.srv.server_close()

    def call(self, method, path, origin=None, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=5)
        h = {"Content-Type": "application/json"}
        if origin is not None:
            h["Origin"] = origin
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        out = (r.status, r.getheader("Access-Control-Allow-Origin"), r.read())
        c.close()
        return out

    def test_a_website_is_refused_everywhere(self):
        for method, path, body in (("GET", "/v1/status", None), ("POST", "/v1/notify", b'{"text":"hi"}'),
                                   ("OPTIONS", "/v1/status", None), ("HEAD", "/v1/themes", None),
                                   ("PUT", "/v1/briefing", b"{}"), ("DELETE", "/v1/skills/x", None)):
            st, acao, _ = self.call(method, path, "https://evil.example", body)
            self.assertEqual((st, acao), (403, None), (method, path))

    def test_the_tv_app_and_tools_still_work(self):
        st, acao, _ = self.call("GET", "/v1/status", "null")             # webOS / Tizen packaged app
        self.assertEqual((st, acao), (200, "null"))
        st, acao, _ = self.call("GET", "/v1/status")                     # curl, the bar, agents: no Origin
        self.assertEqual((st, acao), (200, None))
        st, acao, _ = self.call("OPTIONS", "/v1/status", "http://192.168.1.20:8765")   # a LAN page (the companion)
        self.assertEqual((st, acao), (204, "http://192.168.1.20:8765"))


if __name__ == "__main__":
    unittest.main()
