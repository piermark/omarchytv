"""Every bar popup action, end to end: the session op the widget sends, against the mock TV (signed, as on a real
TV), the real omarchy-link / omarchy-tv commands, or (where only systemd / Hyprland could run it) the CLI with a
recording stand-in on PATH."""
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

import helpers
from helpers import cli
from mock_tv import MockTV
from omarchy_link import bar, config, session
from test_bar_popup import Out

TVBIN = helpers.ROOT.parent / "omarchy-tv" / "bin"
HAS_TV_CLI = (TVBIN / "omarchy-tv").exists()
STUB = helpers.TMP / "stubbin"
STUBLOG = helpers.TMP / "stub.log"


def stub(name, body="exit 0"):
    STUB.mkdir(parents=True, exist_ok=True)
    p = STUB / name
    p.write_text(f'#!/bin/sh\nprintf "%s %s\\n" "{name}" "$*" >> {STUBLOG}\n{body}\n')
    p.chmod(0o755)


def wait(cond, t=15.0):
    end = time.time() + t
    while time.time() < end:
        v = cond()
        if v:
            return v
        time.sleep(0.05)
    return cond()


class Features(unittest.TestCase):
    def setUp(self):
        helpers.reset_pc_state()
        helpers.set_theme("tokyo-night", helpers.TOKYO)
        self.tvdir = helpers.TMP / f"tvf-{self.id().rsplit('.', 1)[-1]}"
        self.tv = MockTV(self.tvdir, code="123456").start()
        cli("pair", f"127.0.0.1:{self.tv.port}", "--code", self.tv.code)
        self.old_env = dict(os.environ)
        os.environ["OMARCHY_LINK_BIN"] = helpers.CLI
        os.environ["PATH"] = f"{STUB}:{TVBIN}:{os.environ['PATH']}"
        shutil.rmtree(STUB, ignore_errors=True)
        STUBLOG.unlink(missing_ok=True)
        self.out = Out()
        self.s = session.Session(out=self.out)
        self.s.state["connected"] = True
        self.st = self.tv.studio_data

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.old_env)
        self.tv.close()

    def op(self, **req):
        self.s.handle_op(req)
        states = [e["state"] for e in self.out.events() if e["event"] == "state"]
        return states[-1] if states else {"error": ""}

    def ok(self, **req):
        n = len(self.out.events())
        st = self.op(**req)
        if req.get("op") != "run":
            self.assertEqual(st["error"], "", req)
        else:   # one-click actions report through a toast, a failure through `error`
            new = self.out.events()[n:]
            self.assertFalse([e for e in new if e["event"] == "state" and e["state"].get("error")], (req, new))
        return st

    def stublog(self):
        return STUBLOG.read_text().splitlines() if STUBLOG.exists() else []

    # ------------------------------------------------------------ Televideo
    def test_televideo_publish_read_list_remove(self):
        st = self.ok(op="tv", call="teletext.publish",
                     args={"page": 301, "title": "Build status", "color": "green", "text": "All green\n" + "x" * 50})
        page = self.st.teletext["301"]
        self.assertEqual(page["title"], "Build status")
        self.assertEqual([l["text"] for l in page["lines"]], ["All green", "x" * 40, "x" * 10])
        self.assertEqual({l["color"] for l in page["lines"]}, {"green"})
        self.assertEqual(st["teletextPage"]["page"], 301)
        self.assertIn("Page 301 is on Televideo", self.out.toasts())
        self.assertIn(301, [p["page"] for p in st["studio"]["teletext"]["pages"]])
        self.assertEqual(self.ok(op="tv", call="teletext.get", args={"page": 100})["teletextPage"]["page"], 100)
        self.ok(op="tv", call="teletext.remove", args={"page": 301})
        self.assertNotIn("301", self.st.teletext)
        self.assertIn("page 101-899", self.op(op="tv", call="teletext.publish", args={"page": 42, "title": "x", "text": "y"})["error"])
        self.assertIn("22 lines", self.op(op="tv", call="teletext.publish", args={"page": 302, "title": "x", "text": "a\n" * 23})["error"])
        self.ok(op="tv", call="open", args={"target": "teletext"})
        self.assertEqual(self.tv.opened, "teletext")

    # ------------------------------------------------------------ the Guide, AI LIVE, night shift, briefing
    def test_guide_add_update_remove(self):
        st = self.ok(op="tv", call="guide.add", args={"title": "Nightly backup", "start": "23:30"})
        prog = st["studio"]["guide"]["programmes"][0]
        self.assertEqual(prog["title"], "Nightly backup")
        self.ok(op="tv", call="guide.update", args={"id": prog["id"], "state": "done"})
        self.assertEqual(self.st.guide[0]["state"], "done")
        self.ok(op="tv", call="guide.remove", args={"id": prog["id"]})
        self.assertEqual(self.st.guide, [])
        self.assertIn("bad time", self.op(op="tv", call="guide.add", args={"title": "x", "start": "25h"})["error"])

    def test_live_shift_briefing(self):
        self.st.live = {"agents": [{"agent": "Claude Code", "text": "running the tests", "progress": 40}], "events": []}
        self.st.shift = {"state": "running", "tasks": [{"title": "dep updates"}]}
        self.st.briefing = {"state": "ready", "date": "2026-11-28", "items": [{"title": "3 PRs merged"}]}
        st = self.ok(op="studio")
        self.assertEqual(st["studio"]["via"], "link")
        self.assertEqual(st["studio"]["live"]["agents"][0]["agent"], "Claude Code")
        self.assertEqual(st["studio"]["shift"]["state"], "running")
        self.ok(op="tv", call="shift.end")
        self.assertNotEqual(self.st.shift["state"], "running")
        self.ok(op="tv", call="briefing.show")
        self.assertIn("The briefing is on AI LIVE", self.out.toasts())
        for t in ("live", "replay", "guide", "skill"):
            self.ok(op="tv", call="open", args={"target": t})
            self.assertEqual(self.tv.opened, t)

    def test_skills_install_asks_on_the_tv_and_remove(self):
        st = self.ok(op="studio", reads=["skills"])
        self.assertEqual(len(st["studio"]["skills"]["catalog"]), 3)
        self.ok(op="tv", call="skills.install", args={"id": "homelab"})
        self.assertEqual(self.st.skill_asks[-1], "homelab")          # only the TV says yes
        self.assertNotIn("homelab", self.st.skills_installed)
        self.st.skills_installed["homelab"] = {"id": "homelab"}
        self.ok(op="tv", call="skills.remove", args={"id": "homelab"})
        self.assertNotIn("homelab", self.st.skills_installed)
        self.assertIn("bad skill", self.op(op="tv", call="skills.install", args={"id": "../x"})["error"])

    def test_scenes_and_agent_pages(self):
        self.st.scenes = {"movie": {"name": "movie", "steps": [{"type": "open", "target": "cinemarchy"}]}}
        self.ok(op="tv", call="scene.run", args={"name": "movie"})
        self.assertEqual(self.st.scene_runs[-1], "movie")
        self.tv.agent_pages = [{"id": "grafana", "name": "Grafana", "url": "http://grafana.local:3000", "icon": "", "badge": 0}]
        self.assertEqual(self.ok(op="studio", reads=["pages"])["studio"]["pages"]["pages"][0]["id"], "grafana")
        self.ok(op="tv", call="pages.show", args={"id": "grafana"})
        self.assertEqual(self.tv.page, "http://grafana.local:3000")
        self.ok(op="tv", call="pages.remove", args={"id": "grafana"})
        self.assertEqual(self.tv.agent_pages, [])

    def test_debate_start_and_read(self):
        st = self.ok(op="tv", call="debate.start", args={"topic": "Tabs or spaces?"})
        d = st["debate"]
        self.assertEqual((d["topic"], d["state"]), ("Tabs or spaces?", "open"))
        self.tv.studio_data.debates[d["id"]]["entries"].append({"agent": "Claude Code", "text": "spaces"})
        self.assertEqual(len(self.ok(op="tv", call="debate.get", args={"id": d["id"]})["debate"]["entries"]), 1)
        self.assertIn("bad debate", self.op(op="tv", call="debate.get", args={"id": "../x"})["error"])

    def test_native_tv_apps_open_like_any_app(self):
        """Live TV and the TV's settings are the TV's own apps: the bar opens them with POST /v1/apps/launch."""
        self.ok(op="launch", package="com.sony.dtv.tvx")
        self.assertEqual(self.tv.state["foreground"]["package"], "com.sony.dtv.tvx")
        for k in ("up", "select", "back"):     # then the remote drives it (the accessibility service's keys)
            st = self.op(op="key", key=k)
            self.assertTrue(st["error"] == "" or "cannot send" in st["error"], st["error"])

    def test_unknown_calls_are_refused(self):
        self.assertIn("unknown call", self.op(op="tv", call="config.put")["error"])
        self.assertIn("unknown place", self.op(op="tv", call="open", args={"target": "settings"})["error"])

    # ------------------------------------------------------------ Ambilight and Home Assistant
    def test_ambilight_mode_and_brightness_keep_the_rest_of_the_config(self):
        self.tv.update_config(lambda j: j.update(agentAlert=True, ambilight_mode="off"))
        st = self.ok(op="lights")
        self.assertEqual(st["lights"]["ambilight"]["mode"], "off")
        st = self.ok(op="lights", action="set", mode="hybrid", brightness=40)
        conf = self.tv.config()
        self.assertEqual((conf["ambilight_mode"], conf["ambilight_brightness"]), ("hybrid", 40))
        self.assertTrue(conf["agentAlert"])                               # nothing else changed
        self.assertIn("pcs", conf.get("link", {}))                        # the TV kept its link
        self.assertEqual(st["lights"]["ambilight"], {"mode": "hybrid", "brightness": 40, "host": False, "philips": False})
        self.assertIn("mode must be", self.op(op="lights", action="set", mode="disco")["error"])

    def test_home_assistant_lights_and_scenes(self):
        self.assertIsNone(self.ok(op="lights")["lights"]["ha"].get("version"))
        self.st.ha = {"configured": True, "reachable": True, "version": "2026.11", "host": "homeassistant.local",
                      "entities": [{"entity_id": "light.sofa", "name": "Sofa", "state": "off"},
                                   {"entity_id": "scene.movie", "name": "Movie", "state": "scening"}]}
        st = self.ok(op="lights")
        self.assertEqual([e["entity_id"] for e in st["lights"]["lights"]], ["light.sofa"])
        self.assertEqual([e["entity_id"] for e in st["lights"]["scenes"]], ["scene.movie"])
        st = self.ok(op="lights", action="run", entity_id="light.sofa")
        self.assertEqual(self.st.ha_runs[-1], "light.sofa")
        self.assertEqual(st["lights"]["lights"][0]["state"], "on")
        self.assertIn("bad entity", self.op(op="lights", action="run", entity_id="light.sofa; rm")["error"])

    # ------------------------------------------------------------ PC tools (the real CLI)
    def test_room_prompt_office_desktop_backup_keepalive(self):
        self.ok(op="tool", tool="room.post", args={"room": "hermes", "text": "Backup done"})
        self.assertIn("hermes", [r["name"] for r in self.out.last_state()["extras"]["rooms"]])
        self.ok(op="tool", tool="room.clear", args={"room": "hermes"})
        self.assertEqual(self.out.last_state()["extras"]["rooms"], [])
        st = self.ok(op="tool", tool="prompt.set", args={"user": "marco", "host": "omarchy"})
        self.assertEqual(st["extras"]["prompt"]["user"], "marco")
        self.ok(op="tool", tool="prompt.clear")
        self.assertIsNone(self.out.last_state()["extras"]["prompt"])
        self.ok(op="tool", tool="office.push")
        self.assertIn("bots", getattr(self.tv, "office", {}))
        self.ok(op="tool", tool="providers.push")
        self.ok(op="tool", tool="keepalive", args={"mode": "on"})
        self.assertEqual(self.tv.keep_alive, "on")
        self.ok(op="tool", tool="backup")
        self.assertEqual(json.loads((helpers.HOME / "omarchytv-backup.json").read_text())["keepAlive"] if "keepAlive" in
                         self.tv.config() else json.loads((helpers.HOME / "omarchytv-backup.json").read_text()).get("version"),
                         self.tv.config().get("keepAlive", self.tv.config().get("version")))
        self.ok(op="tool", tool="desktop")
        apps = helpers.HOME / ".local/share/applications"
        self.assertTrue(any(apps.glob("*omarchy*")))
        self.ok(op="tool", tool="desktop", args={"remove": True})
        self.assertFalse(any(apps.glob("*omarchy*")))
        self.assertIn("unknown tool", self.op(op="tool", tool="forget-tv")["error"])

    def test_approvals_and_hooks_write_claude_settings(self):
        settings = helpers.HOME / ".claude/settings.json"
        self.ok(op="tool", tool="approvals", args={"mode": "speak"})
        self.assertIn("--speak", settings.read_text())
        self.ok(op="tool", tool="approvals", args={"mode": "off"})
        self.assertNotIn("--speak", settings.read_text())
        self.ok(op="tool", tool="hooks")
        self.assertIn("hooks", json.loads(settings.read_text()))
        self.ok(op="tool", tool="hooks", args={"remove": True})

    def test_remind_in_dry_run(self):
        stub("systemd-run")
        stub("systemctl", "echo '[]'")
        self.ok(op="tool", tool="remind", args={"when": "10m", "text": "Pizza in the oven"})
        run = [l for l in self.stublog() if l.startswith("systemd-run")][0]
        self.assertIn("--on-active=600", run)
        self.assertIn("notify", run)
        self.assertTrue(run.endswith("-- Pizza in the oven"))
        self.ok(op="tool", tool="remind.cancel", args={"id": "a1b2c3"})
        self.assertIn("systemctl --user stop omarchy-link-remind-a1b2c3.timer", self.stublog())
        self.assertIn("bad reminder", self.op(op="tool", tool="remind.cancel", args={"id": "x;y"})["error"])

    # ------------------------------------------------------------ type on TV
    def test_type_on_tv(self):
        self.tv.update_config(lambda j: j.update(agentAlert=True))
        self.ok(op="type", mode="notify", text="Dinner is ready")
        self.assertEqual(self.tv.notes[-1], ("Omarchy bar", "Dinner is ready"))
        self.ok(op="type", mode="text", text="Wi-Fi: omarchy-guest")
        self.assertTrue(wait(lambda: (self.out.last_state()["cast"] or {}).get("state") == "done"))
        self.assertEqual(self.tv.casts[-1]["kind"], "text")
        self.assertEqual(self.tv.casts[-1]["text"], "Wi-Fi: omarchy-guest")
        self.ok(op="type", mode="search", text="lofi beats")
        self.assertTrue(wait(lambda: len(self.tv.casts) >= 2 and self.out.last_state()["cast"]["state"] in ("done", "error")))
        self.assertIn("search_query=lofi+beats", self.tv.casts[-1].get("url", ""))

    # ------------------------------------------------------------ earlier one-click actions
    def test_radio_open_page_push_actions(self):
        self.ok(op="run", action="radio:play")
        self.assertTrue(self.tv.radio["playing"])
        self.ok(op="run", action="radio:stop")
        self.assertFalse(self.tv.radio["playing"])
        for t in ("home", "radiomarchy", "cinemarchy", "arcade", "office"):
            self.ok(op="run", action=f"open:{t}")
            self.assertEqual(self.tv.opened, t)
        self.tv.page = "https://example.org"
        self.ok(op="run", action="page:close")
        self.assertIsNone(self.tv.page)
        self.ok(op="run", action="push-widgets")
        self.ok(op="run", action="push-ai")

    @unittest.skipUnless(HAS_TV_CLI, "omarchy-tv is not in this checkout")
    def test_cinemarchy_actions(self):
        self.ok(op="run", action="media:pause")
        self.ok(op="run", action="cinemarchy:library")
        self.assertEqual(self.out.last_state()["listing"]["action"], "cinemarchy:library")
        self.ok(op="run", action="iptv:list")
        self.assertTrue(self.out.last_state()["listing"]["ok"])

    def test_theme_push_sends_the_theme_in_use_dry_run(self):
        self.assertIn("built-in theme", self.op(op="run", action="themes:push")["error"])
        user = helpers.HOME / ".config/omarchy/themes/tokyo-night"
        user.mkdir(parents=True, exist_ok=True)
        (user / "colors.toml").write_text(helpers.TOKYO)
        try:
            stub("omarchy-tv", "echo 'tokyo-night pushed'")
            self.ok(op="run", action="themes:push")
            self.assertIn("omarchy-tv themes push tokyo-night", self.stublog())
            self.ok(op="run", action="themes:push-all")
            self.assertIn("omarchy-tv themes push --all", self.stublog())
            self.assertTrue(self.op(op="watch")["themePreview"]["userTheme"])
        finally:
            shutil.rmtree(user.parent, ignore_errors=True)

    def test_screen_and_handoff_actions_dry_run(self):
        """Mirroring / extending need Hyprland and a real screen: the bar runs the same omarchy-tv commands."""
        stub("omarchy-tv", "echo done")
        for a, argv in (("screen:extend", "screen extend"), ("screen:mirror-audio", "screen start --audio"),
                        ("screen:stop", "screen stop"), ("handoff", "handoff"), ("send:pick", "send --pick")):
            self.ok(op="run", action=a)
            self.assertTrue(wait(lambda: f"omarchy-tv {argv}" in self.stublog(), 5), a)

    def test_notify_and_cast_controls(self):
        self.tv.update_config(lambda j: j.update(agentAlert=True))
        self.ok(op="notify", text="Hi TV")
        self.assertEqual(self.tv.notes[-1][1], "Hi TV")
        self.ok(op="cast", text="A card")
        self.assertTrue(wait(lambda: self.out.last_state()["cast"]["state"] == "done"))
        self.assertEqual(self.tv.casts[-1]["text"], "A card")

    def test_remote_keys_apps_and_theme_sync(self):
        for k in sorted(session.KEYS):
            st = self.op(op="key", key=k)
            if st["error"]:
                self.assertIn("cannot send", st["error"], k)   # a key this TV lacks: the TV says so
        self.assertIn("home", self.tv.keys)
        self.assertIn("unknown key", self.op(op="key", key="power_off_everything")["error"])
        st = self.ok(op="apps")
        self.assertIn("Netflix", [a["label"] for a in st["apps"]])
        self.ok(op="launch", package="com.netflix.ninja")
        self.assertEqual(self.tv.state["foreground"]["package"], "com.netflix.ninja")
        self.ok(op="sync")
        self.assertIn("Theme and wallpaper sent", self.out.toasts())
        self.assertEqual(self.tv.config().get("theme", {}).get("accent") or self.tv.config().get("accent"), "#7aa2f7")

    def test_extend_dry_run(self):
        """A headless Hyprland output needs Hyprland: omarchy-tv and hyprctl are recording stand-ins here."""
        out = helpers.HOME / ".cache/omarchy-tv/extend-output"
        stub("omarchy-tv", f'mkdir -p {out.parent}; [ "$2" = stop ] && rm -f {out} || echo HEADLESS-2 > {out}')
        stub("hyprctl", "echo ok")
        try:
            st = self.ok(op="extend", action="start", mode="1920x1080@30", side="left")
            self.assertEqual(st["extend"]["output"], "HEADLESS-2")
            self.assertIn("hyprctl keyword monitor HEADLESS-2,1920x1080@30,auto-left,1", self.stublog())
            self.ok(op="extend", action="move")
            self.assertIn("hyprctl dispatch movewindow mon:HEADLESS-2", self.stublog())
            self.assertFalse(self.ok(op="extend", action="stop")["extend"]["active"])
        finally:
            out.unlink(missing_ok=True)

    def test_the_ai_list_knows_what_is_set_up_here(self):
        """Every AI the popup lists comes from the real detectors: a signed-in CLI on PATH and the assistant's types."""
        stub("claude")
        (helpers.HOME / ".claude.json").write_text("{}")
        from omarchy_link import clis
        clis.clear_cache()
        st = self.op(op="watch")
        self.assertTrue(st["extras"]["clis"]["claude"])
        self.assertFalse(st["extras"]["clis"]["hermes"])
        self.assertIn("claude_code", [p["type"] for p in st["assistant"]["providers"]])
        (helpers.HOME / ".claude.json").unlink()
        clis.clear_cache()

    def test_deepseek_and_openrouter_are_ask_entries_of_their_own(self):
        """v2.23 thin wrappers over openai_compatible: their own name on the ask list, only with a key set."""
        from unittest import mock
        from omarchy_link import assistant
        from omarchy_link.assistant.providers import deepseek_api, openai_compatible, openrouter_api
        for mod, env, base in ((deepseek_api, "DEEPSEEK_API_KEY", "https://api.deepseek.com"),
                               (openrouter_api, "OPENROUTER_API_KEY", "https://openrouter.ai/api/v1")):
            with mock.patch.dict(os.environ, {env: ""}):
                self.assertIsNone(mod.available({}))
            with mock.patch.dict(os.environ, {env: "sk-test"}):
                self.assertEqual(mod.available({})["model"], mod.DEFAULTS["model"])
            seen = {}
            with mock.patch.object(openai_compatible, "ask", lambda c, r: seen.update(c) or "ok"):
                self.assertEqual(mod.ask({"model": "m1"}, None), "ok")
            self.assertEqual((seen["baseUrl"], seen["model"], seen["key"]), (base, "m1", "env:" + env))
        self.assertEqual([assistant.family(t) for t in ("deepseek_api", "openrouter_api")], ["deepseek", "openrouter"])

    # ------------------------------------------------------------ Grok Bot companion
    def test_grokbot_ask_and_sync(self):
        import test_grokbot as g
        b = g.Base("run")
        b.setUp = b.setUp
        for d in (g.CHECKOUT, g.OMA):
            shutil.rmtree(d, ignore_errors=True)
        try:
            b.checkout()
            g.write(g.CHECKOUT / "bin/grokbot-sync", "#!/usr/bin/python3\nprint('synced 3 bots')\n", 0o755)
            st = self.ok(op="grokbot")
            self.assertTrue(st["grokInfo"]["installed"])
            self.assertEqual([r["name"] for r in st["grokInfo"]["roster"]], ["Bob", "OmaBot", "Inbox Admin"])
            st = self.ok(op="grokbot", action="ask", text="hello")
            self.assertEqual(st["grokReply"]["text"], "Bob says: olleh")
            self.assertFalse(st["grokReply"]["busy"])
            st = self.ok(op="grokbot", action="ask", text="fail")
            self.assertIn("webhook", st["grokReply"]["error"])
            self.ok(op="grokbot", action="sync")
            self.assertIn("Roster synced: 3 bots", self.out.toasts())
        finally:
            for d in (g.CHECKOUT, g.OMA):
                shutil.rmtree(d, ignore_errors=True)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@unittest.skipUnless(HAS_TV_CLI, "omarchy-tv is not in this checkout")
class LgBridge(unittest.TestCase):
    """LG / Samsung: no pairing; the bar starts `omarchy-tv webos-serve` and talks to it with the agents' key."""

    def setUp(self):
        helpers.reset_pc_state()
        shutil.rmtree(helpers.HOME / ".config/omarchy-tv", ignore_errors=True)
        self.old_env = dict(os.environ)
        os.environ["PATH"] = f"{TVBIN}:{os.environ['PATH']}"
        self.port = free_port()
        self.patch = mock.patch.object(bar, "BRIDGE_PORT", self.port)
        self.patch.start()
        bar.bridge_pid_clear()
        self.out = Out()
        self.s = session.Session(out=self.out)
        self.procs = []

    def tearDown(self):
        pid = bar.bridge_pid()
        if pid:
            os.kill(pid, 15)
        bar.bridge_pid_clear()
        for p in self.procs:
            p.kill()
            p.wait()
        if self.s.bridge_proc:
            self.s.bridge_proc.kill()
            self.s.bridge_proc.wait()
        self.patch.stop()
        os.environ.clear()
        os.environ.update(self.old_env)

    def serve(self):
        """What the session starts (same argv), but on a free port and loopback only for the test."""
        exe = shutil.which("omarchy-tv")
        p = subprocess.Popen([exe, "webos-serve", "--port", str(self.port), "--bind", "127.0.0.1"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.procs.append(p)
        self.assertTrue(wait(lambda: bar.bridge_running(), 15), "the bridge did not start")
        return p

    def test_studio_calls_go_to_the_bridge_with_the_agents_key(self):
        self.serve()
        self.assertIsNone(bar.bridge_agent_token())          # a fresh bridge: no agents' key until the first call
        self.s.handle_op({"op": "tv", "call": "teletext.publish", "args": {"page": 400, "title": "From the bar", "text": "hello"}})
        st = self.out.last_state()
        self.assertEqual(st["error"], "")
        self.assertEqual(st["studio"]["via"], "bridge")
        self.assertIn(400, [p["page"] for p in st["studio"]["teletext"]["pages"]])
        self.s.handle_op({"op": "tv", "call": "guide.add", "args": {"title": "Deploy"}})
        self.assertEqual(self.out.last_state()["studio"]["guide"]["programmes"][0]["title"], "Deploy")
        self.s.handle_op({"op": "tv", "call": "scene.run", "args": {"name": "x"}})
        self.assertIn("Android TV only", self.out.last_state()["error"])

    def test_a_bridge_started_earlier_is_found_and_stopped_by_its_pid_file(self):
        p = self.serve()
        bar.bridge_pid_save(p.pid)
        self.assertEqual(bar.bridge_pid(), p.pid)
        s2 = session.Session(out=Out())                     # the bar restarted: a new session
        s2.handle_op({"op": "bridge", "action": "status"})
        self.assertTrue(s2.out.last_state()["bridge"]["owned"])
        s2.handle_op({"op": "bridge", "action": "stop"})
        self.assertTrue(wait(lambda: p.poll() is not None, 10))
        self.assertIsNone(bar.bridge_pid())
        self.assertFalse(s2.out.last_state()["bridge"]["owned"])

    def test_a_pid_file_of_another_process_is_ignored(self):
        other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        self.procs.append(other)
        bar.bridge_pid_save(other.pid)
        self.assertIsNone(bar.bridge_pid())                 # not webos-serve: never killed
        self.s.handle_op({"op": "bridge", "action": "stop"})
        self.assertIsNone(other.poll())


if __name__ == "__main__":
    unittest.main()
