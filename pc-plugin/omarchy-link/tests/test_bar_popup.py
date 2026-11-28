"""The bar popup's ops (ui/Widget.qml): what the session publishes for it and what each button really runs."""
import io
import json
import time
import unittest
from unittest import mock

import helpers
from omarchy_link import bar, config, mdns, session


class Out(io.StringIO):
    def events(self):
        return [json.loads(x) for x in self.getvalue().splitlines() if x.strip()]

    def last_state(self):
        return [e["state"] for e in self.events() if e["event"] == "state"][-1]

    def toasts(self):
        return [e["message"] for e in self.events() if e["event"] == "toast"]


class BarPopup(unittest.TestCase):
    def setUp(self):
        helpers.reset_pc_state()
        helpers.set_theme("tokyo-night", helpers.TOKYO)
        self.out = Out()
        self.s = session.Session(out=self.out)

    def test_watch_publishes_the_popup_views(self):
        self.s.handle_op({"op": "watch"})
        st = self.out.last_state()
        self.assertEqual(st["themePreview"]["name"], "tokyo-night")
        self.assertEqual(st["themePreview"]["accent"], "#7aa2f7")
        self.assertTrue(st["themePreview"]["wallpaper"].endswith("tokyo-night.png"))
        self.assertFalse(st["themePreview"]["synced"])
        self.assertFalse(st["aiSettings"]["monitor"])          # off by default, as the CLI says
        self.assertFalse(st["aiSettings"]["controlFromTv"])
        self.assertEqual(st["aiSettings"]["tvApprovals"], "off")
        self.assertTrue(st["assistant"]["enabled"])
        self.assertEqual(st["assistant"]["history"], [])
        self.assertTrue(self.s._watching())

    def test_agent_monitor_toggle_writes_the_same_config_as_the_cli(self):
        self.s.handle_op({"op": "agents_monitor", "on": True})
        self.assertTrue(config.load_config()["agentMonitor"]["enabled"])
        self.assertTrue(self.out.last_state()["aiSettings"]["monitor"])
        self.s.handle_op({"op": "agents_monitor", "on": False})
        self.assertFalse(config.load_config()["agentMonitor"]["enabled"])
        self.assertIn("Agent monitor off", self.out.toasts())

    def test_preview_runs_once_without_turning_the_monitor_on(self):
        self.s.handle_op({"op": "agents_preview"})
        st = self.out.last_state()
        self.assertTrue(st["agents"]["preview"])
        self.assertEqual(st["agents"]["agents"], [])
        self.assertFalse(config.load_config().get("agentMonitor", {}).get("enabled", False))

    def test_pending_approvals_are_listed_and_approved_like_the_notification(self):
        from omarchy_link.agents import ask
        tok = "abcDEF123_-x"
        config.write_json_private(ask.pending_dir() / f"{tok}.json",
                                  {"agentId": "claude-code:1", "text": "run the tests", "expires": time.time() + 60})
        config.write_json_private(ask.pending_dir() / "old.json",
                                  {"agentId": "codex:1", "text": "stale", "expires": time.time() - 1})
        self.s._publish_approvals()
        lst = self.out.last_state()["approvals"]
        self.assertEqual([a["token"] for a in lst], [tok])
        self.assertEqual(lst[0]["text"], "run the tests")
        self.s.handle_op({"op": "agent_approve", "token": "not-listed"})
        self.assertIn("nothing to approve", self.out.last_state()["error"])
        self.s.handle_op({"op": "agent_approve", "token": tok})
        self.assertTrue(config.read_json(ask.pending_dir() / f"{tok}.json", {})["approved"])
        self.assertEqual(self.out.last_state()["approvals"], [])

    def test_cast_ops_run_the_cast_command(self):
        with mock.patch.object(session.subprocess, "Popen") as popen:
            self.s.handle_op({"op": "cast", "text": "  Dinner\nis ready "})
            self.s.handle_op({"op": "cast", "target": "file:///home/u/My%20Film.mkv"})
            self.s.handle_op({"op": "cast_control", "action": "pause"})
            self.s.handle_op({"op": "cast_control", "action": "rm -rf"})
        argvs = [c.args[0][1:] for c in popen.call_args_list]
        self.assertEqual(argvs[0], ["cast", "--notify", "--text", "Dinner is ready"])
        self.assertEqual(argvs[1], ["cast", "--notify", "/home/u/My Film.mkv"])
        self.assertEqual(argvs[2], ["cast", "--notify", "--control", "pause"])
        self.assertEqual(len(argvs), 3)
        self.assertIn("unknown cast control", self.out.last_state()["error"])

    def test_scan_says_when_nothing_answered(self):
        with mock.patch.object(mdns, "browse", return_value=[]):
            self.s.handle_op({"op": "discover"})
        st = self.out.last_state()
        self.assertFalse(st["discovering"])
        self.assertIn("No OmarchyTV found", st["error"])
        self.assertTrue(st["devicesAt"])

    def test_scan_errors_are_shown(self):
        with mock.patch.object(mdns, "browse", side_effect=OSError("Network is unreachable")):
            self.s.handle_op({"op": "discover"})
        st = self.out.last_state()
        self.assertFalse(st["discovering"])
        self.assertIn("scan failed: Network is unreachable", st["error"])

    def test_credits_off_says_so(self):
        config.save_config({"aiCredits": False})
        self.s.cfg = config.load_config()
        self.s.handle_op({"op": "ai_refresh"})
        self.assertTrue(self.out.last_state()["credits"]["off"])

    def test_notify_needs_a_tv(self):
        self.s.handle_op({"op": "notify", "text": "hello"})
        self.assertIn("not paired", self.out.last_state()["error"])

    def test_assistant_history_is_kept_short_and_local(self):
        for i in range(8):
            self.s._ask_record(f"question {i}", "claude", None)
        hist = self.s._assistant_view()["history"]
        self.assertEqual(len(hist), 6)
        self.assertEqual(hist[0]["question"], "question 7")


class ThemePreview(unittest.TestCase):
    def test_no_theme_no_preview(self):
        helpers.reset_pc_state()
        with mock.patch.object(bar.theme, "has_theme", return_value=False):
            self.assertIsNone(bar.theme_preview({}, None))



class Bridge(unittest.TestCase):
    def test_view_never_carries_the_whole_ask_code(self):
        bar.ASK_CODE_FILE.parent.mkdir(parents=True, exist_ok=True)
        bar.ASK_CODE_FILE.write_text("ABCD2345\n")
        with mock.patch.object(bar, "bridge_running", return_value=False):
            v = bar.bridge_view(False)
        self.assertEqual(v["askCode"], "AB••••••")
        self.assertNotIn("ABCD2345", json.dumps(v))
        self.assertEqual(v["port"], 8765)

    def test_stop_leaves_a_bridge_it_did_not_start(self):
        out = Out()
        s = session.Session(out=out)
        with mock.patch.object(bar, "bridge_running", return_value=True), \
                mock.patch.object(session.subprocess, "Popen") as popen:
            s.handle_op({"op": "bridge", "action": "start"})   # already running elsewhere: nothing started
            s.handle_op({"op": "bridge", "action": "stop"})
        popen.assert_not_called()
        st = out.last_state()["bridge"]
        self.assertTrue(st["running"])
        self.assertFalse(st["owned"])


class Actions(unittest.TestCase):
    def test_only_listed_actions_run(self):
        out = Out()
        s = session.Session(out=out)
        s.handle_op({"op": "run", "action": "rm -rf ~"})
        self.assertIn("unknown action", out.last_state()["error"])
        with mock.patch.object(session.subprocess, "run") as run:
            run.return_value = mock.Mock(returncode=0, stdout="▶ Lofi · Radio\n", stderr="")
            s.handle_op({"op": "run", "action": "radio:now"})
        self.assertEqual(run.call_args.args[0][1:], ["radio", "now"])
        self.assertEqual(out.last_state()["radio"]["text"], "▶ Lofi · Radio")

    def test_long_running_ones_are_detached(self):
        out = Out()
        s = session.Session(out=out)
        with mock.patch.object(bar.shutil, "which", return_value="/usr/bin/omarchy-tv"), \
                mock.patch.object(session.subprocess, "Popen") as popen:
            s.handle_op({"op": "run", "action": "screen:extend"})
        self.assertEqual(popen.call_args.args[0], ["/usr/bin/omarchy-tv", "screen", "extend"])
        self.assertTrue(popen.call_args.kwargs["start_new_session"])


class Slides(unittest.TestCase):
    def test_slideshow_casts_each_photo_in_order(self):
        pics = helpers.HOME / "Pictures"
        pics.mkdir(parents=True, exist_ok=True)
        for n in ("b.jpg", "a.png", "notes.txt"):
            (pics / n).write_bytes(b"x")
        out = Out()
        s = session.Session(out=out)
        with mock.patch.object(s, "_cast_run") as cast_run:
            s.handle_op({"op": "slides", "action": "start", "folder": str(pics)})
            s.handle_op({"op": "slides", "action": "next"})
            s.handle_op({"op": "slides", "action": "next"})   # wraps around
        names = [c.args[0][-1].rsplit("/", 1)[-1] for c in cast_run.call_args_list]
        self.assertEqual(names, ["a.png", "b.jpg", "a.png"])
        self.assertEqual(out.last_state()["slides"]["count"], 2)
        s.handle_op({"op": "slides", "action": "stop"})
        self.assertIsNone(out.last_state()["slides"])

    def test_empty_folder_says_so(self):
        d = helpers.HOME / "Empty"
        d.mkdir(parents=True, exist_ok=True)
        out = Out()
        session.Session(out=out).handle_op({"op": "slides", "action": "start", "folder": str(d)})
        self.assertIn("no photos", out.last_state()["error"])


class Music(unittest.TestCase):
    def test_music_plays_tracks_one_after_the_other(self):
        music = helpers.HOME / "Music"
        (music / "Album").mkdir(parents=True, exist_ok=True)
        (music / "01 intro.mp3").write_bytes(b"x")
        (music / "Album" / "02 song.flac").write_bytes(b"x")
        out = Out()
        s = session.Session(out=out)
        calls = []
        with mock.patch.object(s, "_cast_run", side_effect=lambda argv, label, on_done=None: calls.append((argv, on_done))):
            s.handle_op({"op": "music", "action": "start", "folder": str(music)})
            self.assertEqual(calls[0][0][-3:], ["--via", "link", "--wait"])
            calls[0][1](0)      # the first track ended on the TV
        self.assertTrue(calls[1][0][2].endswith("02 song.flac"))
        self.assertEqual(out.last_state()["music"]["album"], "Album")



class QmlIdentifiers(unittest.TestCase):
    """v2.23: `function native(...)` made Qt 6.4 refuse LinkSession.qml whole. No QML function, property or id may
    use a JavaScript reserved word (ES3's future reserved words included: some Qt parsers still know them)."""
    RESERVED = {"abstract", "boolean", "break", "byte", "case", "catch", "char", "class", "const", "continue", "debugger",
                "default", "delete", "do", "double", "else", "enum", "export", "extends", "final", "finally", "float", "for",
                "goto", "if", "implements", "import", "in", "instanceof", "int", "interface", "let", "long", "native", "new",
                "package", "private", "protected", "public", "return", "short", "static", "super", "switch", "synchronized",
                "this", "throw", "throws", "transient", "try", "typeof", "var", "void", "volatile", "while", "with", "yield"}

    def test_no_reserved_word_names(self):
        import re
        from pathlib import Path
        bad = []
        for f in sorted((Path(__file__).resolve().parents[1] / "ui").glob("*.qml")):
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                for m in re.finditer(r"\bfunction\s+([A-Za-z_]\w*)\s*\(|\bproperty\s+\w+(?:<\w+>)?\s+([A-Za-z_]\w*)|\bid:\s*([A-Za-z_]\w*)", line):
                    name = next(g for g in m.groups() if g)
                    if name in self.RESERVED:
                        bad.append(f"{f.name}:{n} {name}")
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
