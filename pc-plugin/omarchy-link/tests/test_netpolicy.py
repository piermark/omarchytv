"""v2.24 offline mode and WireGuard (both off by default; online nothing changes)."""
import json
import types
import unittest
import urllib.error
import urllib.request

import helpers  # noqa: F401  (hermetic env + sys.path)
from omarchy_link import assistant, config, netcheck, netpolicy

IP_ADDR = [
    {"ifname": "wlan0", "flags": ["UP"], "addr_info": [{"local": "172.20.10.4", "prefixlen": 28}]},
    {"ifname": "wg0", "flags": ["UP", "LOWER_UP"], "linkinfo": {"info_kind": "wireguard"},
     "addr_info": [{"local": "10.6.0.2", "prefixlen": 24}, {"local": "fd42::2", "prefixlen": 64}]},
]


def fake_run(data):
    return lambda *a, **k: types.SimpleNamespace(stdout=json.dumps(data), returncode=0)


class NetPolicyTest(unittest.TestCase):
    def tearDown(self):
        netpolicy.offline = False
        netpolicy.wireguard = False

    def test_house_hosts(self):
        for h in ("192.168.1.50", "10.0.0.7", "127.0.0.1", "100.101.2.3", "localhost", "tv.local", "[fd00::5]", "fe80::1"):
            self.assertTrue(netpolicy.local_host(h), h)
        for h in ("api.open-meteo.com", "8.8.8.8", "2001:db8::1", "", None, "192.168.1.50.evil.example"):
            self.assertFalse(netpolicy.local_host(h), h)

    def test_online_changes_nothing(self):
        self.assertTrue(netpolicy.url_allowed("https://api.github.com/"))
        cfg = config.load_config()
        self.assertNotEqual(cfg.get("offline"), True)
        self.assertFalse(netpolicy.offline)

    def test_offline_guard_stops_internet_before_dns(self):
        netpolicy.offline = True
        opener = urllib.request.build_opener(netpolicy.guard_handler())
        with self.assertRaises(urllib.error.URLError) as e:
            opener.open("https://name-that-must-never-resolve.invalid/x", timeout=1)
        self.assertIn("offline mode", str(e.exception))
        self.assertTrue(netpolicy.url_allowed("http://192.168.1.20:11434/api/tags"))
        self.assertFalse(netpolicy.url_allowed("https://api.anthropic.com/v1/messages"))

    def test_offline_keeps_only_local_ai(self):
        local = types.SimpleNamespace(KIND="local")
        cli = types.SimpleNamespace(KIND="cli")
        api = types.SimpleNamespace(KIND="api", DEFAULTS={"baseUrl": "https://api.x.ai/v1"})
        self.assertTrue(assistant.offline_ok(cli, {}))   # online: everything as before
        netpolicy.offline = True
        self.assertTrue(assistant.offline_ok(local, {}))
        self.assertFalse(assistant.offline_ok(cli, {}))
        self.assertFalse(assistant.offline_ok(api, {}))
        self.assertTrue(assistant.offline_ok(api, {"baseUrl": "http://192.168.1.30:8000/v1"}))

    def test_wireguard_networks(self):
        self.assertEqual(str(netpolicy.parse_net("10.6.0.9/24")), "10.6.0.0/24")
        for bad in ("8.8.8.0/24", "10.0.0.0/8", "100.64.0.0/16", "fd7a:115c:a1e0::/48", "fd00::/32", "10.6.0.1", "x/24"):
            self.assertIsNone(netpolicy.parse_net(bad), bad)
        ifs = netpolicy.wg_interfaces(fake_run(IP_ADDR)) if netpolicy.shutil.which("ip") else []
        if ifs:
            self.assertEqual(ifs[0]["name"], "wg0")
            self.assertEqual([str(n) for n in ifs[0]["nets"]], ["10.6.0.0/24", "fd42::/64"])

    def test_tunnel_skips_the_subnet_rule_only_with_the_switch_and_a_tunnel(self):
        run = fake_run(IP_ADDR)
        orig = netpolicy.wireguard_up
        try:
            netpolicy.wireguard_up = lambda r=None: True
            self.assertFalse(netpolicy.tunnel_ok("192.168.1.50", run))   # switch off
            netpolicy.wireguard = True
            self.assertTrue(netpolicy.tunnel_ok("192.168.1.50", run))
            self.assertFalse(netpolicy.tunnel_ok("100.101.2.3", run))    # the tailnet has its own switch
            self.assertFalse(netpolicy.tunnel_ok("8.8.8.8", run))
            netpolicy.wireguard_up = lambda r=None: False
            self.assertFalse(netpolicy.tunnel_ok("192.168.1.50", run))   # no tunnel up
        finally:
            netpolicy.wireguard_up = orig

    def test_netcheck_uses_the_tunnel(self):
        orig_sub, orig_tun = netcheck.on_local_subnet, netpolicy.tunnel_ok
        try:
            netcheck.on_local_subnet = lambda h: False
            netpolicy.tunnel_ok = lambda h, run=None: False
            with self.assertRaises(ValueError):
                netcheck.check_host("192.168.1.50")
            netpolicy.tunnel_ok = lambda h, run=None: True
            netcheck.check_host("192.168.1.50")   # no error
            with self.assertRaises(ValueError):
                netcheck.check_host("8.8.8.8")       # never the internet
        finally:
            netcheck.on_local_subnet, netpolicy.tunnel_ok = orig_sub, orig_tun


if __name__ == "__main__":
    unittest.main()
