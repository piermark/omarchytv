import json, os, sys, tempfile, threading, unittest, urllib.error, urllib.request
from unittest import mock
from http.server import HTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "omarchy-link", "lib"))
from omarchy_tv import webos


class WebOSBridgeTest(unittest.TestCase):
    def test_status_and_themes_endpoints(self):
        srv = HTTPServer(("127.0.0.1", 0), webos.WebOSHandler)
        port = srv.server_port
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/status", headers={"Origin": "null"})   # the TV app
            with urllib.request.urlopen(req, timeout=5) as r:
                self.assertEqual(r.status, 200)
                self.assertEqual(r.headers.get("Access-Control-Allow-Origin"), "null")   # 2.23.3: never "*"
                st = json.loads(r.read().decode("utf-8"))
                self.assertIn("cpu", st)
                self.assertIn("ram", st)
                self.assertIn("host", st)
                self.assertEqual(st.get("version"), webos.VERSION)   # the bridge reports the package it ships in
                self.assertIsInstance(st.get("ai"), list)

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/themes", timeout=5) as r:
                self.assertEqual(r.status, 200)
                th = json.loads(r.read().decode("utf-8"))
                self.assertIn("themes", th)
        finally:
            srv.shutdown()
            srv.server_close()


class WebOSPlainMediaTest(unittest.TestCase):
    """The bridge serves PC media as plain HTTP (an LG/Samsung TV cannot do Link's encryption): only if the PC user allowed it."""

    def get(self, path, token="TESTCODE"):
        srv = HTTPServer(("127.0.0.1", 0), webos.WebOSHandler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}{path}", headers={"X-Omarchy-Token": token})
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    return r.status, json.loads(r.read().decode("utf-8")) if r.headers.get("Content-Type", "").startswith("application/json") else r.read()
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read().decode("utf-8"))
        finally:
            srv.shutdown()
            srv.server_close()

    def test_config_switch_fails_closed(self):
        from omarchy_link import config
        for cfg, want in (({}, False), ({"castServe": False}, False), ({"castServe": "yes"}, False), ({"castServe": 1}, False),
                          ({"castServe": True}, True)):
            with mock.patch.object(config, "load_config", lambda c=cfg: c):
                self.assertIs(webos._plain_media_allowed(), want, cfg)
        with mock.patch.object(config, "load_config", side_effect=OSError("boom")):
            self.assertFalse(webos._plain_media_allowed())

    def test_media_routes_refuse_by_default(self):
        with mock.patch.object(webos, "bridge_token", lambda: "TESTCODE"), mock.patch.object(webos, "_plain_media_allowed", lambda: False):
            code, body = self.get("/v1/media/list?path=")
            self.assertEqual((code, body["error"]), (403, "plaintext_off"))
            self.assertIn("unencrypted", body["message"])
            code, body = self.get("/v1/media/f/sig/Videos/film.mkv")
            self.assertEqual((code, body["error"]), (403, "plaintext_off"))

    def test_media_list_works_when_the_pc_user_allowed_it(self):
        with tempfile.TemporaryDirectory() as d:
            (__import__("pathlib").Path(d) / "clip.mp4").write_bytes(b"0" * 10)
            env = {"OMARCHY_MEDIA_DIRS": d}
            with mock.patch.dict(os.environ, env), mock.patch.object(webos, "bridge_token", lambda: "TESTCODE"), \
                 mock.patch.object(webos, "_plain_media_allowed", lambda: True):
                code, body = self.get("/v1/media/list?path=")
                self.assertEqual(code, 200)
                self.assertNotIn("error", body)


class FakeGrokbot:
    UPSTREAM, UPSTREAM_REF = "https://github.com/tcballard/omarchy-plugin-grokbot-desktop", "v0.3.3"
    PALETTE = {"orange": "#FF6700"}

    class GrokbotError(Exception):
        def __init__(self, code, msg):
            super().__init__(msg)
            self.code = code

    asked = []

    def plain(self, v, n):
        return str(v or "")[:n]

    def color_name(self, v):
        return "orange"

    def avatar_shape(self, v):
        return "teardrop"

    def current(self, cfg):
        return {"id": "b1", "name": "Bob", "shortName": "Bob", "avatarShape": "teardrop", "fill": "#FF6700",
                "dispatch": "webhook", "version": "0.2.0"}

    def roster(self, cfg):
        return [{"id": "b1", "name": "Bob", "avatarShape": "drop", "avatarColor": "orange"}]

    def ask(self, cfg, text, bot=None):
        if not text:
            raise self.GrokbotError("empty", "empty question")
        self.asked.append((text, bot))
        return {"bot": "Bob", "text": "hi " + text, "mode": "relay", "links": []}


class GrokbotBridgeTest(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.tmp = tempfile.mkdtemp()
        self.old_tok, self.old_g = webos.TOKEN_FILE, webos._grokbot
        webos.TOKEN_FILE = webos.Path(self.tmp) / "tok"
        self.fake = FakeGrokbot()
        webos._grokbot = lambda: self.fake
        webos._last_ask = 0.0
        self.srv = HTTPServer(("127.0.0.1", 0), webos.WebOSHandler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.srv.server_port}"

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        webos.TOKEN_FILE, webos._grokbot = self.old_tok, self.old_g

    def post(self, path, body, token=None):
        req = urllib.request.Request(self.base + path, data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", **({"X-Omarchy-Token": token} if token else {})})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_state_is_public_and_has_no_secrets(self):
        with urllib.request.urlopen(self.base + "/v1/grokbot", timeout=5) as r:
            d = json.loads(r.read())
        self.assertTrue(d["available"])
        self.assertEqual(d["bot"]["name"], "Bob")
        self.assertEqual(d["roster"][0]["avatarShape"], "teardrop")
        self.assertNotIn("token", json.dumps(d).lower())

    def test_ask_needs_the_code(self):
        self.assertEqual(self.post("/v1/grokbot/ask", {"text": "x"})[0], 401)
        self.assertEqual(self.post("/v1/grokbot/ask", {"text": "x"}, "WRONG123")[0], 401)
        self.assertEqual(self.fake.asked, [])
        tok = webos.bridge_token()
        self.assertEqual(oct(os.stat(webos.TOKEN_FILE).st_mode & 0o777), "0o600")
        st, d = self.post("/v1/grokbot/ask", {"text": "ciao", "bot": "Bob"}, tok.lower())
        self.assertEqual((st, d["text"]), (200, "hi ciao"))
        self.assertEqual(self.fake.asked, [("ciao", "Bob")])

    def test_rate_limit_and_errors(self):
        tok = webos.bridge_token()
        self.assertEqual(self.post("/v1/grokbot/ask", {"text": ""}, tok)[0], 400)
        self.assertEqual(self.post("/v1/grokbot/ask", {"text": "again"}, tok)[0], 429)
        webos._last_ask = 0.0
        self.assertEqual(self.post("/v1/nope", {}, tok)[0], 404)



class FakeTheme:
    def __init__(self):
        self.asked = []

    def set_theme(self, name):
        self.asked.append(name)
        return {"gruvbox": "ok", "nord": "same", "busy": "busy"}.get(name, "unknown")


class ThemeSetBridgeTest(unittest.TestCase):
    post = GrokbotBridgeTest.post   # reuse the server and helper, not the grokbot tests

    def setUp(self):
        GrokbotBridgeTest.setUp(self)
        self.old_t, self.old_cfg = webos._link_theme, webos.link_cfg
        self.th = FakeTheme()
        self.cfg = {}
        webos._link_theme = lambda: self.th
        webos.link_cfg = lambda: self.cfg

    def tearDown(self):
        webos._link_theme, webos.link_cfg = self.old_t, self.old_cfg
        GrokbotBridgeTest.tearDown(self)

    def test_needs_the_code(self):
        self.assertEqual(self.post("/v1/theme/set", {"name": "gruvbox"})[0], 401)
        self.assertEqual(self.th.asked, [])

    def test_results_map_to_status_codes(self):
        tok = webos.bridge_token()
        self.assertEqual(self.post("/v1/theme/set", {"name": "gruvbox"}, tok), (200, {"result": "ok"}))
        self.assertEqual(self.post("/v1/theme/set", {"name": "nord"}, tok), (200, {"result": "same"}))
        self.assertEqual(self.post("/v1/theme/set", {"name": "x"}, tok), (404, {"result": "unknown"}))
        self.assertEqual(self.post("/v1/theme/set", {"name": "busy"}, tok)[0], 429)

    def test_disabled_on_the_pc_and_not_installed(self):
        tok = webos.bridge_token()
        self.cfg["themeFromTv"] = False
        self.assertEqual(self.post("/v1/theme/set", {"name": "gruvbox"}, tok)[0], 403)
        self.assertEqual(self.th.asked, [])
        webos._link_theme = lambda: None
        self.assertEqual(self.post("/v1/theme/set", {"name": "gruvbox"}, tok)[0], 503)


class UpdatePowerBridgeTest(unittest.TestCase):
    post = GrokbotBridgeTest.post

    def setUp(self):
        GrokbotBridgeTest.setUp(self)
        self.old_cfg, self.old_mod = webos.link_cfg, webos._link_mod
        self.cfg = {}
        webos.link_cfg = lambda: self.cfg
        self.power_calls = []
        outer = self

        class P:
            @staticmethod
            def tv_power(state, cfg, log):
                outer.power_calls.append(state)
                return "scheduled"
        webos._link_mod = lambda n: P if n == "power" else None

    def tearDown(self):
        webos.link_cfg, webos._link_mod = self.old_cfg, self.old_mod
        GrokbotBridgeTest.tearDown(self)

    def test_power_needs_the_code_and_reaches_omarchy_link(self):
        self.assertEqual(self.post("/v1/power", {"state": "standby"})[0], 401)
        tok = webos.bridge_token()
        self.assertEqual(self.post("/v1/power", {"state": "standby"}, tok), (200, {"result": "scheduled"}))
        self.assertEqual(self.power_calls, ["standby"])
        webos._link_mod = lambda n: None
        self.assertEqual(self.post("/v1/power", {"state": "on"}, tok)[0], 503)

    def test_update_check_install_and_off(self):
        from omarchy_tv import tvupdate
        tok = webos.bridge_token()
        self.assertEqual(self.post("/v1/update/tv", {"action": "check", "platform": "webos"})[0], 401)
        with mock.patch.object(tvupdate, "check", return_value={"current": "2.13.11", "latest": "2.13.12", "name": "x"}):
            st, d = self.post("/v1/update/tv", {"action": "check", "platform": "webos", "version": "2.13.11"}, tok)
        self.assertEqual((st, d["latest"]), (200, "2.13.12"))
        with mock.patch.object(tvupdate, "start", return_value="started") as stt:
            st, d = self.post("/v1/update/tv", {"action": "install", "platform": "tizen", "version": "2.13.11",
                                                "want": "2.13.12"}, tok)
        self.assertEqual((st, d), (200, {"result": "started"}))
        self.assertEqual(stt.call_args[0][:4], ("tizen", "2.13.11", "2.13.12", "127.0.0.1"))
        with mock.patch.object(tvupdate, "check", side_effect=tvupdate.UpdateError("bad_platform")):
            self.assertEqual(self.post("/v1/update/tv", {"platform": "x"}, tok)[0], 400)
        self.cfg["updateFromTv"] = False
        self.assertEqual(self.post("/v1/update/tv", {"action": "install"}, tok)[0], 403)

    def test_living_needs_the_code_and_returns_the_feed(self):
        class FakeLiving:
            def __init__(self, *a):
                self.prefs = None
                self.touched = False

            def set_prefs(self, p):
                self.prefs = p

            def touch(self):
                self.touched = True

            def payload(self):
                return {"github": [], "notes": [{"app": "Slack", "title": "Ola", "body": "ciao"}], "x": [], "xMode": "off"}

        class Mod:
            Living = FakeLiving
        webos._living_obj = None
        webos._link_mod = lambda n: Mod if n == "living" else None
        self.assertEqual(self.post("/v1/living", {"notes": True})[0], 401)
        tok = webos.bridge_token()
        st, d = self.post("/v1/living", {"notes": True, "x": "notify"}, tok)
        self.assertEqual((st, d["notes"][0]["title"]), (200, "Ola"))
        self.assertEqual(webos._living_obj.prefs, {"notes": True, "x": "notify"})
        self.assertTrue(webos._living_obj.touched)
        self.cfg["livingToTv"] = False
        self.assertEqual(self.post("/v1/living", {}, tok)[0], 403)
        webos._living_obj = None

    def test_pulse_state_for_the_tv(self):   # 2.15 Pulse on the TV
        class PS:
            st = {"v": "1.6.0", "agents": [{"name": "codex"}]}

            @staticmethod
            def read():
                return PS.st
        webos._link_mod = lambda n: PS if n == "pulse_state" else None
        self.assertEqual(self.post("/v1/pulse", {})[0], 401)
        tok = webos.bridge_token()
        st, d = self.post("/v1/pulse", {}, tok)
        self.assertEqual((st, d["agents"][0]["name"]), (200, "codex"))
        PS.st = None
        self.assertEqual(self.post("/v1/pulse", {}, tok)[0], 404)   # Pulse not running on the PC

    def test_status_has_liftoff(self):
        with urllib.request.urlopen(self.base + "/v1/status", timeout=5) as r:
            self.assertIn("liftoff", json.loads(r.read()))

class FakeAssistantMod:
    class NoProvider(Exception): pass
    class RateLimited(Exception): pass


class FakeAssistant:
    def __init__(self):
        self.asked = []

    def listing(self):
        return {"providers": [{"id": i, "name": n} for i, n in (("claude-code", "Claude"), ("codex", "ChatGPT (Codex)"),
                ("grok-cli", "Grok"), ("hermes-cli", "Hermes"))], "default": "claude-code"}

    def ask(self, text, provider=None, conversation=None, lang=None):
        if not text:
            raise ValueError("empty text")
        if provider == "nope":
            raise FakeAssistantMod.NoProvider("provider 'nope' is not available on the PC")
        self.asked.append((text, provider, lang))
        return {"text": provider + " says hi", "provider": provider, "model": None, "conversationId": conversation or "abcd1234"}


class AiAgentsBridgeTest(unittest.TestCase):
    post = GrokbotBridgeTest.post

    def setUp(self):
        GrokbotBridgeTest.setUp(self)
        self.old_a = webos._assistant
        self.asst = FakeAssistant()
        webos._assistant = lambda: (FakeAssistantMod, self.asst)

    def tearDown(self):
        webos._assistant = self.old_a
        GrokbotBridgeTest.tearDown(self)

    def test_agents_list_and_ask(self):
        self.assertEqual(self.post("/v1/ai/providers", {})[0], 401)
        tok = webos.bridge_token()
        st, d = self.post("/v1/ai/providers", {}, tok)
        self.assertEqual(st, 200)
        self.assertEqual([p["id"] for p in d["providers"]], ["claude-code", "codex", "grok-cli", "hermes-cli"])
        st, d = self.post("/v1/ai/ask", {"text": "ciao", "provider": "hermes-cli", "lang": "it-IT"}, tok)
        self.assertEqual((st, d["text"], d["session"]), (200, "hermes-cli says hi", "abcd1234"))
        self.assertEqual(self.asst.asked, [("ciao", "hermes-cli", "it-IT")])
        self.assertEqual(self.post("/v1/ai/ask", {"text": "x", "provider": "nope"}, tok)[0], 404)
        self.assertEqual(self.post("/v1/ai/ask", {"text": ""}, tok)[0], 400)


class SharedThemeBridgeTest(unittest.TestCase):
    """v2.21 GET /v1/theme on the PC bridge: same schema as the TV, no token, ETag/304, CORS."""

    def setUp(self):
        import tempfile, http.client
        self.td = tempfile.TemporaryDirectory()
        home = webos.Path(self.td.name)
        th = home / ".local/state/omarchy/current/theme"
        th.mkdir(parents=True)
        (th / "colors.toml").write_text('accent = "#E0A030"\nbackground = "#101010"\nforeground = "#eeeeee"\ncolor5 = "#aa55ff"\n')
        (home / ".local/state/omarchy/current/theme.name").write_text("ember\n")
        self.wall = home / ".local/state/omarchy/current/wall.png"
        self.wall.write_bytes(b"\x89PNG\r\n\x1a\nfake")
        (home / ".local/state/omarchy/current/background").symlink_to(self.wall.name)
        self.p = mock.patch.object(webos.Path, "home", return_value=home)
        self.p.start()
        webos._wp_cache.clear()
        self.srv = HTTPServer(("127.0.0.1", 0), webos.WebOSHandler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.http = http.client

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.p.stop()
        self.td.cleanup()

    def req(self, method, path, headers=None):
        c = self.http.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=5)
        c.request(method, path, headers=headers or {})
        r = c.getresponse()
        body = r.read()
        c.close()
        return r.status, {k.lower(): v for k, v in r.getheaders()}, body

    def test_theme_payload_etag_and_cors(self):
        st, h, body = self.req("GET", "/v1/theme", {"Origin": "null"})   # the TV app
        self.assertEqual(st, 200)
        o = json.loads(body)
        self.assertEqual(o["schema"], "omarchytv-theme/1")
        self.assertEqual(o["name"], "ember")
        self.assertEqual(o["source"], "omarchy-pc")
        self.assertEqual((o["background"], o["foreground"], o["accent"], o["accent2"]), ("#101010", "#eeeeee", "#e0a030", "#aa55ff"))
        self.assertEqual(o["mode"], "dark")
        self.assertEqual(o["wallpaper"]["type"], "image/png")
        self.assertEqual(o["wallpaper"]["url"], "/v1/theme/wallpaper")
        self.assertEqual(h["access-control-allow-origin"], "null")   # 2.23.3: the caller's origin, never "*"
        self.assertEqual(h["cache-control"], "no-cache")
        st, _, body = self.req("GET", "/v1/theme", {"If-None-Match": h["etag"]})
        self.assertEqual((st, body), (304, b""))
        st, _, _ = self.req("OPTIONS", "/v1/theme")
        self.assertEqual(st, 204)

    def test_wallpaper_bytes_head_and_missing(self):
        st, h, body = self.req("GET", "/v1/theme/wallpaper")
        self.assertEqual((st, h["content-type"]), (200, "image/png"))
        self.assertEqual(body, self.wall.read_bytes())
        st, h2, body = self.req("HEAD", "/v1/theme")
        self.assertEqual((st, body), (200, b""))
        self.assertTrue(int(h2["content-length"]) > 0)
        self.wall.unlink()
        webos._wp_cache.clear()
        self.assertEqual(self.req("GET", "/v1/theme/wallpaper")[0], 404)
        self.assertIsNone(json.loads(self.req("GET", "/v1/theme")[2])["wallpaper"])


class LiveThemePathTest(unittest.TestCase):
    def test_theme_name_and_wallpaper_prefer_the_state_dir(self):
        with tempfile.TemporaryDirectory() as td:
            home = webos.Path(td)
            state = home / ".local/state/omarchy/current"
            legacy = home / ".config/omarchy/current"
            state.mkdir(parents=True)
            legacy.mkdir(parents=True)
            (state / "theme.name").write_text("nord\n")
            (legacy / "theme.name").write_text("tokyo-night\n")
            live = state / "wall.png"
            live.write_bytes(b"png")
            (state / "background").symlink_to(live.name)
            old = legacy / "old.png"
            old.write_bytes(b"old")
            (legacy / "background").symlink_to(old.name)
            with mock.patch.object(webos.Path, "home", return_value=home):
                self.assertEqual(webos.current_theme_name(), "nord")
                self.assertEqual(webos.current_wallpaper_path(), live.resolve())

    def test_theme_name_falls_back_to_the_config_dir(self):
        with tempfile.TemporaryDirectory() as td:
            home = webos.Path(td)
            legacy = home / ".config/omarchy/current"
            legacy.mkdir(parents=True)
            (legacy / "theme.name").write_text("gruvbox\n")
            with mock.patch.object(webos.Path, "home", return_value=home):
                self.assertEqual(webos.current_theme_name(), "gruvbox")


if __name__ == "__main__":
    unittest.main()
