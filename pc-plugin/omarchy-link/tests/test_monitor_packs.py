import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from omarchy_link import monitor

PACKS = Path(__file__).resolve().parent.parent / "examples" / "widget-packs"
ZBX_TOKEN = "zbx-EXAMPLE-token-not-real"


class Handler(BaseHTTPRequestHandler):
    seen = []

    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        Handler.seen.append(("GET", self.path, self.headers.get("Authorization")))
        u = urllib.parse.urlparse(self.path)
        if u.path == "/api/v1/query":
            q = urllib.parse.parse_qs(u.query).get("query", [""])[0]
            if q == "boom":
                return self._send(500, {})
            if q == "bad(":
                return self._send(400, {"status": "error", "errorType": "bad_data", "error": "parse error"})
            if q.startswith("power"):   # two series that share instance and job, told apart by site and device
                return self._send(200, {"status": "success", "data": {"resultType": "vector", "result": [
                    {"metric": {"__name__": "power", "instance": "linkmon:9180", "job": "linkmon", "site": "home", "device": "ecoflow"}, "value": [1, "1"]},
                    {"metric": {"__name__": "power", "instance": "linkmon:9180", "job": "linkmon", "site": "office", "device": "ups"}, "value": [1, "0"]}]}})
            result = [{"metric": {}, "value": [1, "7"]}] if "count" in q else [
                {"metric": {"instance": "a"}, "value": [1, "1"]}, {"metric": {"instance": "b"}, "value": [1, "0"]}]
            return self._send(200, {"status": "success", "data": {"resultType": "vector", "result": result}})
        if u.path == "/down":
            return self._send(503, {})
        if u.path == "/auth":
            return self._send(401, {})
        return self._send(200, {"ok": True})

    def do_HEAD(self):
        Handler.seen.append(("HEAD", self.path, None))
        self.send_response(503 if self.path == "/down" else 200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        req = json.loads(self.rfile.read(n))
        auth = self.headers.get("Authorization")
        Handler.seen.append(("POST", req.get("method"), auth))
        if auth != "Bearer " + ZBX_TOKEN:
            return self._send(200, {"jsonrpc": "2.0", "error": {"code": -32602, "message": "Not authorized"}, "id": req["id"]})
        if req["method"] == "problem.get":
            res = [{"eventid": "1", "severity": "5"}, {"eventid": "2", "severity": "4"}, {"eventid": "3", "severity": "2"}]
        elif req["method"] == "host.get":
            res = [{"hostid": "1", "status": "0", "interfaces": [{"available": "1"}]},
                   {"hostid": "2", "status": "0", "interfaces": [{"available": "2"}]},
                   {"hostid": "3", "status": "0", "interfaces": [{"available": "0"}]},
                   {"hostid": "4", "status": "1", "interfaces": [{"available": "1"}]}]
        else:
            res = []
        return self._send(200, {"jsonrpc": "2.0", "result": res, "id": req["id"]})

    def log_message(self, *a):
        pass


def run_pack(name, args, home, extra_env=None):
    env = {"PATH": os.environ.get("PATH", ""), "HOME": str(home), "XDG_CONFIG_HOME": str(Path(home) / ".config")}
    env.update(extra_env or {})
    p = subprocess.run([sys.executable, str(PACKS / name / "source")], input=json.dumps({"args": args, "lang": "en"}),
                       capture_output=True, text=True, timeout=30, env=env)
    return p.returncode, p.stdout, p.stderr


class MonitorPackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), Handler)
        cls.url = f"http://127.0.0.1:{cls.srv.server_port}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        Handler.seen = []
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.secrets = self.home / ".config" / "omarchy-link" / "secrets.json"
        self.secrets.parent.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def write_secrets(self, data, mode=0o600):
        self.secrets.write_text(json.dumps(data))
        os.chmod(self.secrets, mode)

    def test_prometheus_instant_queries(self):
        rc, out, _ = run_pack("prometheus", {"url": self.url, "queries": "targets=count(up == 1), nodes=up"}, self.home)
        self.assertEqual(rc, 0)
        d = json.loads(out)
        self.assertEqual(d["status"], "ok")
        self.assertEqual((d["q1_label"], d["q1"]), ("targets", "7"))
        self.assertEqual(d["q2"], "a=1, b=0")

    def test_prometheus_commas_inside_a_query_and_labels_with_spaces(self):
        q = 'tunnels up=count by (site, type) (x), home=power{site="home",device="ecoflow"}'
        rc, out, _ = run_pack("prometheus", {"url": self.url, "queries": q}, self.home)
        d = json.loads(out)
        self.assertEqual(d["status"], "ok")
        self.assertEqual((d["q1_label"], d["q2_label"]), ("tunnels up", "home"))
        self.assertNotIn("q3", d)
        sent = [urllib.parse.parse_qs(urllib.parse.urlparse(path).query)["query"][0] for _, path, _ in Handler.seen]
        self.assertEqual(sent, ["count by (site, type) (x)", 'power{site="home",device="ecoflow"}'])

    def test_prometheus_comparisons_are_not_labels(self):
        rc, out, _ = run_pack("prometheus", {"url": self.url, "queries": "count(up) == 1, count(up) != 0"}, self.home)
        d = json.loads(out)
        self.assertEqual((d["q1_label"], d["q2_label"]), ("q1", "q2"))

    def test_prometheus_rejected_query_is_its_own_slot_not_unreachable(self):
        rc, out, _ = run_pack("prometheus", {"url": self.url, "queries": "ok=count(up), broken=bad("}, self.home)
        d = json.loads(out)
        self.assertEqual((d["q1"], d["q2"]), ("7", "bad query"))
        self.assertEqual(d["status"], "query error")

    def test_prometheus_server_error_and_dead_server_are_unreachable(self):
        rc, out, _ = run_pack("prometheus", {"url": self.url, "queries": "x=boom"}, self.home)
        self.assertEqual(json.loads(out)["status"], "unreachable")
        rc, out, _ = run_pack("prometheus", {"url": "http://127.0.0.1:9", "queries": "x=count(up)"}, self.home)
        self.assertEqual(json.loads(out)["status"], "unreachable")

    def test_prometheus_series_named_by_the_labels_that_differ(self):
        rc, out, _ = run_pack("prometheus", {"url": self.url, "queries": "power=power"}, self.home)
        self.assertEqual(json.loads(out)["q1"], "ecoflow/home=1, ups/office=0")

    def test_prometheus_token_from_secrets_only_and_not_printed(self):
        self.write_secrets({"prometheus": {"token": "prom-EXAMPLE"}})
        rc, out, err = run_pack("prometheus", {"url": self.url}, self.home)
        self.assertEqual(rc, 0)
        self.assertIn(("GET", "/api/v1/query?query=count%28up+%3D%3D+1%29", "Bearer prom-EXAMPLE"), Handler.seen)
        self.assertNotIn("prom-EXAMPLE", out + err)

    def test_http_checks_up_down(self):
        rc, out, _ = run_pack("http-check", {"targets": f"web={self.url}/, api={self.url}/auth, db={self.url}/down, gone=http://127.0.0.1:9/"}, self.home)
        self.assertEqual(rc, 0)
        d = json.loads(out)
        self.assertEqual((d["t1"], d["t2"], d["t3"], d["t4"]), ("up", "up", "down", "down"))
        self.assertEqual((d["up"], d["down"], d["total"], d["status"]), (2, 2, 4, "problem"))

    def test_zabbix_mocked_jsonrpc(self):
        self.write_secrets({"zabbix": {"token": ZBX_TOKEN}})
        rc, out, err = run_pack("zabbix", {"url": self.url}, self.home)
        self.assertEqual(rc, 0)
        d = json.loads(out)
        self.assertEqual(d["problems"], 3)
        self.assertEqual((d["disaster"], d["high"], d["warning"]), (1, 1, 1))
        self.assertEqual((d["hosts_up"], d["hosts_down"], d["hosts_unknown"]), (1, 1, 1))
        self.assertEqual(d["status"], "problem")
        self.assertEqual([m for _, m, _ in Handler.seen], ["problem.get", "host.get"])
        self.assertNotIn(ZBX_TOKEN, out + err)

    def test_zabbix_without_token_or_with_open_secrets_sends_nothing(self):
        rc, out, _ = run_pack("zabbix", {"url": self.url}, self.home)
        self.assertEqual(json.loads(out)["status"], "no token")
        self.write_secrets({"zabbix": {"token": ZBX_TOKEN}}, mode=0o644)
        rc, out, _ = run_pack("zabbix", {"url": self.url}, self.home)
        self.assertEqual(json.loads(out)["status"], "no token")
        self.assertEqual(Handler.seen, [])

    def test_zabbix_refused_token_is_reported_without_token(self):
        self.write_secrets({"zabbix": {"token": "wrong-EXAMPLE"}})
        rc, out, err = run_pack("zabbix", {"url": self.url}, self.home)
        self.assertEqual(json.loads(out)["status"], "unreachable")
        self.assertNotIn("wrong-EXAMPLE", out + err)

    def test_monitor_install_is_opt_in(self):
        self.assertFalse(monitor.is_enabled({}))
        self.assertEqual(monitor.install({})["skipped"], "disabled")
        old = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = str(self.home / ".config")
        try:
            import importlib
            from omarchy_link import config
            importlib.reload(config)
            importlib.reload(monitor.packs.__class__ and sys.modules["omarchy_link.maker.packs"])
            res = monitor.install(monitor.set_enabled({}, True))
            self.assertEqual(res["installed"], ["prometheus", "http-check", "zabbix"])
            self.assertTrue(all(monitor.status().values()))
        finally:
            if old is None:
                os.environ.pop("XDG_CONFIG_HOME", None)
            else:
                os.environ["XDG_CONFIG_HOME"] = old


if __name__ == "__main__":
    unittest.main()
