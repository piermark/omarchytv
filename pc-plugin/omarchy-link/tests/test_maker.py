"""v2.24 the AI maker: recipes are data, hosts are approved on the TV, themes are checked and drawn here."""
import json
import time
import unittest

import helpers  # noqa: F401  (hermetic env + sys.path)
from omarchy_link import config, maker
from omarchy_link.maker import recipe as rc
from omarchy_link.maker import themegen as tg

WEATHER = {"current": {"temperature_2m": 7.4, "weather_code": 61, "wind_speed_10m": 12, "relative_humidity_2m": 80},
           "daily": {"temperature_2m_max": [9.1, 11], "temperature_2m_min": [2.2, 3], "precipitation_probability_max": [70, 10],
                     "weather_code": [61, 0]}}
GEO = {"results": [{"latitude": 44.96, "longitude": 8.43, "name": "Fubine Monferrato"}]}
RSS = b"""<?xml version="1.0"?><rss><channel><title>x</title><item><title>Juve wins</title></item>
<item><title>Derby on Sunday</title></item><item><title>Third</title></item></channel></rss>"""


def fake_get(url, *a, **k):
    if "geocoding" in url:
        return json.dumps(GEO).encode()
    if "open-meteo" in url:
        return json.dumps(WEATHER).encode()
    if url.endswith(".rss"):
        return RSS
    if "api.example.org" in url:
        return json.dumps({"next": [{"time": "18:42", "to": "Alessandria"}]}).encode()
    raise OSError("offline test")


RECIPE = {"title": "Fubine", "icon": "☀", "size": [4, 2], "refreshMin": 15,
          "sources": {"wx": {"type": "weather", "place": "Fubine Monferrato"},
                      "news": {"type": "rss", "url": "https://news.example.org/juve.rss", "items": 2},
                      "ny": {"type": "countdown", "date": "2027-01-01T00:00"}},
          "view": {"type": "lines", "rows": [{"label": "Meteo", "value": "{wx.temp}° {wx.text}, max {wx.max}°"},
                                             {"label": "Juve", "value": "{news.item1}"},
                                             {"label": "Capodanno", "value": "tra {ny.days} giorni"}]}}


class FakeTV:
    def __init__(self, answer="Consenti"):
        self.calls, self.widgets, self.answer = [], {}, answer

    def request(self, method, path, payload=None, timeout=8.0):
        self.calls.append((method, path, payload))
        if method == "POST" and path == "/v1/widgets/item":
            self.widgets[payload["id"]] = dict(payload)
            return {"ok": True, "page": payload.get("page", 1)}
        if method == "PATCH" and path.startswith("/v1/widgets/item/"):
            wid = path.rsplit("/", 1)[1]
            if wid not in self.widgets:
                e = Exception("not found")
                e.status = 404
                raise e
            self.widgets[wid].update(payload)
            return {"ok": True}
        if method == "DELETE" and path.startswith("/v1/widgets/item/"):
            self.widgets.pop(path.rsplit("/", 1)[1], None)
            return {"ok": True}
        if method == "POST" and path == "/v1/ask":
            return {"id": "q1", "state": "pending"}
        if method == "GET" and path.startswith("/v1/ask/q1"):
            return {"id": "q1", "state": "answered", "answer": self.answer}
        return {"ok": True}


class RecipeTest(unittest.TestCase):
    def test_extract_and_check(self):
        raw = "Sure! Here it is:\n```json\n" + json.dumps(RECIPE) + "\n```\nEnjoy {not json}"
        rec = rc.check(rc.extract_json(raw))
        self.assertEqual(rec["size"], [4, 2])
        self.assertEqual(rc.hosts(rec), ["news.example.org"])
        with self.assertRaises(rc.RecipeError):
            rc.extract_json("no json here")

    def test_bad_recipes_are_refused(self):
        bad = [
            {**RECIPE, "sources": {"x": {"type": "shell", "cmd": "rm -rf ~"}}},
            {**RECIPE, "sources": {"x": {"type": "json", "url": "http://evil.example/x", "pick": {"a": "a"}}}},
            {**RECIPE, "sources": {"x": {"type": "json", "url": "file:///etc/passwd", "pick": {"a": "a"}}}},
            {**RECIPE, "view": {"type": "html", "html": "<script>"}},
            {**RECIPE, "view": {"type": "lines", "rows": [{"label": "a", "value": "{nope.x}"}]}},
        ]
        for r in bad:
            with self.assertRaises(rc.RecipeError):
                rc.check(r)
        ok = rc.check({**RECIPE, "sources": {"x": {"type": "json", "url": "http://192.168.1.20:8123/api", "pick": {"a": "a"}}},
                       "view": {"type": "stat", "value": "{x.a}"}})
        self.assertEqual(rc.hosts(ok), ["192.168.1.20"])

    def test_fetch_and_render_plain_text(self):
        rec = rc.check(RECIPE)
        got = rc.fetch(rec, "it", now=time.mktime((2026, 12, 10, 12, 0, 0, 0, 0, -1)), get=fake_get)
        self.assertEqual(got["errors"], {})
        wtype, data = rc.render(rec, got)
        self.assertEqual(wtype, "lines")
        self.assertEqual(data["lines"][0]["value"], "7° pioggia, max 9°")
        self.assertEqual(data["lines"][1]["value"], "Juve wins")
        self.assertEqual(data["lines"][2]["value"], "tra 21 giorni")
        self.assertEqual(rec["sources"]["wx"]["lat"], 44.96)   # geocoded once, kept in the recipe

    def test_a_failing_source_is_shown_not_raised(self):
        rec = rc.check({**RECIPE, "sources": {**RECIPE["sources"], "news": {"type": "rss", "url": "https://down.example/x.xml"}}})
        got = rc.fetch(rec, "en", get=fake_get)
        self.assertIn("news", got["errors"])
        _, data = rc.render(rec, got)
        self.assertEqual(data["lines"][1]["value"], "–")
        self.assertIn("no data: news", data["lines"][-1]["value"])

    def test_json_pick(self):
        self.assertEqual(rc.pick({"next": [{"time": "18:42"}]}, "$.next[0].time"), "18:42")
        self.assertIsNone(rc.pick({"a": 1}, "b.c"))


class ThemeTest(unittest.TestCase):
    def test_palette_is_completed_and_readable(self):
        c = tg.check_palette({"background": "#0a0a12", "foreground": "#1b1b2a", "accent": "#101020"})
        self.assertGreaterEqual(tg.contrast(c["foreground"], c["background"]), 4.5)
        self.assertGreaterEqual(tg.contrast(c["accent"], c["background"]), 3.0)
        self.assertEqual(sorted(c), sorted(["accent", "cursor", "foreground", "background", "selection_foreground",
                                            "selection_background"] + [f"color{i}" for i in range(16)]))
        self.assertIn('color15 = "', tg.colors_toml(c))
        with self.assertRaises(tg.ThemeError):
            tg.check_palette({"background": "red"})

    def test_wallpapers_are_pngs_and_quick(self):
        c = tg.check_palette({"background": "#0b1a2e", "foreground": "#e6dcc8", "accent": "#f5822a"})
        for style in tg.STYLES:
            t = time.time()
            data = tg.wallpaper(style, c, 640, 360, seed=1)
            self.assertTrue(data.startswith(b"\x89PNG"), style)
            self.assertLess(time.time() - t, 10, style)

    def test_photo_palette(self):
        px = [(250, 120, 30)] * 200 + [(10, 20, 40)] * 900 + [(240, 230, 210)] * 150 + [(40, 90, 200)] * 100
        p = tg.palette_from_pixels(px)
        self.assertEqual(p["mode"], "dark")
        c = tg.check_palette(p)
        self.assertLess(tg.luminance(c["background"]), 0.05)
        self.assertGreaterEqual(tg.contrast(c["foreground"], c["background"]), 4.5)

    def test_theme_folder_never_overwrites_a_users_theme(self):
        root = helpers.TMP / "themes-test"
        (root / "ai-neon-rain").mkdir(parents=True)
        (root / "ai-neon-rain" / "colors.toml").write_text("mine")
        c = tg.check_palette({"background": "#05010a", "foreground": "#e0e0ff", "accent": "#ff2bd6"})
        d = tg.write_theme("Neon Rain", c, wallpaper_png=tg.wallpaper("rain", c, 64, 36), root=root)
        self.assertEqual(d.name, "ai-neon-rain-2")
        self.assertEqual((root / "ai-neon-rain" / "colors.toml").read_text(), "mine")
        self.assertTrue((d / "backgrounds" / "1-ai.png").is_file())
        d2 = tg.write_theme("Neon Rain", c, root=root)   # its own folder may be rewritten
        self.assertEqual(d2, d)


class MakerFlowTest(unittest.TestCase):
    def setUp(self):
        self.store = helpers.TMP / f"maker-{self._testMethodName}.json"
        self.tv = FakeTV()
        self.asked = []
        self.answers = [json.dumps(RECIPE)]
        orig = rc._get
        rc._get = fake_get
        self.addCleanup(setattr, rc, "_get", orig)

    def ai(self, system, text, conv):
        self.asked.append((system[:20], text, conv))
        return self.answers.pop(0)

    def mk(self, **kw):
        return maker.Maker(lambda: self.tv, self.ai, log=lambda m: None, store=self.store, **kw)

    def test_intents(self):
        m = self.mk()
        self.assertEqual(m.intent("Fammi un widget con il meteo di Fubine"), "widget")
        self.assertEqual(m.intent("make a widget with the weather"), "widget")
        self.assertEqual(m.intent("un tema cyberpunk sotto la pioggia"), "theme")
        self.assertEqual(m.intent("fammi un tema da questa foto"), "photo_theme")
        self.assertEqual(m.intent("annulla"), "undo")
        self.assertIsNone(m.intent("che tempo fa domani?"))
        self.assertIsNone(m.intent("più grande", "s1"))   # nothing made in this session yet
        m.recent["s1"] = {"widget": "ai-x", "at": time.time()}
        self.assertEqual(m.intent("più grande", "s1"), "edit")

    def test_create_approve_edit_undo(self):
        m = self.mk()
        title = m.make_widget("fammi un widget meteo Fubine e news Juve", "s1", "it")
        self.assertEqual(title, "Fubine")
        w = self.tv.widgets["ai-fubine"]
        self.assertEqual(w["type"], "lines")
        self.assertEqual(w["data"]["lines"][1]["value"], "Juve wins")
        self.assertTrue(any(p == "/v1/ask" for _, p, _ in self.tv.calls))   # the new host was asked on the TV
        self.assertEqual(m.load()["hosts"], ["news.example.org"])
        self.assertTrue(any(p == "/v1/widget-pages/1/show" for _, p, _ in self.tv.calls))
        # edit: bigger
        bigger = {**RECIPE, "size": [6, 3]}
        self.answers.append(json.dumps(bigger))
        self.assertEqual(m.intent("più grande", "s1"), "edit")
        m.make_widget("più grande", "s1", "it", edit=True)
        self.assertEqual(self.tv.widgets["ai-fubine"]["w"], 6)
        self.assertIn("Current recipe", self.asked[-1][1])
        # undo the edit, then the creation
        self.assertIn("Annullato", m.undo("s1", "it"))
        self.assertEqual(self.tv.widgets["ai-fubine"]["w"], 4)
        m.undo("s1", "it")
        self.assertNotIn("ai-fubine", self.tv.widgets)
        self.assertIn("niente", m.undo("s1", "it"))

    def test_a_denied_host_makes_nothing(self):
        self.tv.answer = "No"
        m = self.mk()
        msg = m._run("fammi un widget", "s2", "it", "widget", None)
        self.assertIn("Non ci sono riuscito", msg)
        self.assertEqual(self.tv.widgets, {})

    def test_refresh_and_forget_removed_widgets(self):
        m = self.mk()
        m.make_widget("widget", "s3", "it")
        s = m.load()
        s["widgets"]["ai-fubine"]["at"] = 0
        m.save(s)
        self.assertEqual(m.refresh_due(), 1)
        self.tv.widgets.clear()   # removed on the TV
        s = m.load()
        s["widgets"]["ai-fubine"]["at"] = 0
        m.save(s)
        m.refresh_due()
        self.assertEqual(m.load()["widgets"], {})

    def test_theme_from_words_and_undo(self):
        applied = []
        self.answers = [json.dumps({"name": "Neon Rain", "mode": "dark",
                                    "colors": {"background": "#05010a", "foreground": "#e0e0ff", "accent": "#ff2bd6"},
                                    "wallpaper": "rain", "pulse": "noir"})]
        m = self.mk(set_theme=applied.append)
        from omarchy_link import theme as th
        orig = th.theme_name
        th.theme_name = lambda: "tokyo-night"
        try:
            self.assertEqual(m.make_theme("un tema cyberpunk sotto la pioggia", "s4", "it"), "Neon Rain")
        finally:
            th.theme_name = orig
        self.assertEqual(applied, ["ai-neon-rain"])
        d = tg.themes_dir() / "ai-neon-rain"
        self.assertIn('background = "#05010a"', (d / "colors.toml").read_text())
        self.assertTrue((d / "backgrounds" / "1-ai.png").is_file())
        self.assertIn(("PATCH", "/v1/settings", {"screensaver.pulseScene": "noir"}), self.tv.calls)
        m.undo("s4", "it")
        self.assertEqual(applied[-1], "tokyo-night")

    def test_named_installed_theme_is_used_as_is(self):
        applied = []
        m = self.mk(set_theme=applied.append)
        from omarchy_link import theme as th
        orig = th.installed_themes
        th.installed_themes = lambda: ["catppuccin", "tokyo-night"]
        try:
            self.assertEqual(m.make_theme("metti il tema Tokyo Night", "s5", "it"), "tokyo-night")
        finally:
            th.installed_themes = orig
        self.assertEqual(applied, ["tokyo-night"])
        self.assertEqual(self.asked, [])   # no AI needed

    def test_off_by_default(self):
        self.assertNotEqual(config.load_config().get("maker"), True)


if __name__ == "__main__":
    unittest.main()


class PacksTest(unittest.TestCase):
    def make_pack(self, name, body, widget=None):
        from pathlib import Path
        d = helpers.TMP / "src-packs" / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "manifest.json").write_text(json.dumps({"name": name, "description": "Test pack.", "version": "1.0",
                                                     "fields": {"score": "the score"}, "args": {"team": "id"}}))
        src = d / "source"
        src.write_text("#!/usr/bin/env python3\nimport json,sys\nreq=json.load(sys.stdin)\n" + body)
        src.chmod(0o755)
        if widget:
            (d / "widget.json").write_text(json.dumps(widget))
        return d

    def tearDown(self):
        from omarchy_link.maker import packs
        for p in packs.installed():
            packs.remove(p["name"])

    def test_install_run_and_use_in_a_recipe(self):
        from omarchy_link.maker import packs
        d = self.make_pack("juve", 'print(json.dumps({"score": "2-1", "team": req["args"].get("team"), "lang": req["lang"], "bad key": 1}))')
        p = packs.install(str(d))
        self.assertEqual(p["name"], "juve")
        self.assertTrue(p["has_source"])
        self.assertIn('pack "juve"', packs.for_ai())
        self.assertEqual(packs.run("juve", {"team": "496"}, "it"), {"score": "2-1", "team": "496", "lang": "it"})
        rec = rc.check({"title": "Juve", "sources": {"j": {"type": "pack", "name": "juve", "args": {"team": "496"}}},
                        "view": {"type": "stat", "value": "{j.score}", "label": "Juve"}})
        self.assertEqual(rc.hosts(rec), [])   # a pack is code the person installed: no host to approve
        wtype, data = rc.render(rec, rc.fetch(rec, "it"))
        self.assertEqual((wtype, data["value"]), ("stat", "2-1"))

    def test_bad_packs_fail_softly(self):
        from omarchy_link.maker import packs
        packs.install(str(self.make_pack("slow", "import time; time.sleep(5)")))
        packs.install(str(self.make_pack("notjson", 'print("hello")')))
        with self.assertRaises(packs.PackError):
            packs.run("slow", timeout=0.5)
        with self.assertRaises(packs.PackError):
            packs.run("notjson")
        with self.assertRaises(packs.PackError):
            packs.run("missing")
        with self.assertRaises(packs.PackError):
            packs.run("../etc")
        rec = rc.check({"title": "x", "sources": {"n": {"type": "pack", "name": "notjson"}},
                        "view": {"type": "lines", "rows": [{"label": "a", "value": "{n.x}"}]}})
        self.assertIn("n", rc.fetch(rec)["errors"])

    def test_ready_widget_export_import(self):
        from omarchy_link.maker import packs
        widget = {"title": "Score", "sources": {"j": {"type": "pack", "name": "score"}},
                  "view": {"type": "lines", "rows": [{"label": "Score", "value": "{j.score}"}]}}
        packs.install(str(self.make_pack("score", 'print(json.dumps({"score": "3-0"}))', widget)))
        tv = FakeTV()
        m = maker.Maker(lambda: tv, None, log=lambda x: None, store=helpers.TMP / "maker-packs.json")
        wid = m.place(packs.ready_widget("score"))
        self.assertEqual(tv.widgets[wid]["data"]["lines"][0]["value"], "3-0")
        shared = m.export(wid)
        self.assertEqual(shared["omarchytvWidget"], 1)
        wid2 = m.place(shared)
        self.assertNotEqual(wid, wid2)
        self.assertTrue(m.remove(wid2))
        self.assertNotIn(wid2, tv.widgets)

    def test_the_example_pack_is_valid(self):
        from pathlib import Path
        from omarchy_link.maker import packs
        ex = Path(helpers.ROOT) / "examples/widget-packs/github-repo"
        p = packs.install(str(ex))
        self.assertTrue(p["has_source"] and p["has_widget"])
        rc.check(packs.ready_widget("github-repo"))


class SessionHookTest(unittest.TestCase):
    def test_voice_ask_goes_to_the_maker_only_when_on(self):
        import io
        from omarchy_link import session
        s = session.Session(out=io.StringIO())
        sent = []
        stream = type("S", (), {"send": lambda self, k, d: sent.append((k, d))})()
        started = []

        class FakeMaker:
            def intent(self, text, sess):
                return "widget" if "widget" in text else None

            def start(self, text, sess, lang, kind, done=None):
                started.append((text, kind))
                return "On it"
        s._maker_obj = FakeMaker()
        s.cfg["assistant"] = True
        s.cfg["maker"] = True
        s.handle_ask(stream, {"id": "a1", "text": "make a widget with the weather", "session": "tv-1", "lang": "en"})
        self.assertEqual(started, [("make a widget with the weather", "widget")])
        self.assertEqual(sent[-1][1]["final"], "On it")
        self.assertTrue(sent[-1][1]["done"])
        s.cfg["maker"] = False   # off (the default): the ask goes to the assistant as before
        started.clear()
        s.handle_ask(stream, {"id": "a2", "text": "make a widget with the weather"})
        self.assertEqual(started, [])
        self.assertEqual(sent[-1][0], "answer_error")   # no AI signed in in the tests
