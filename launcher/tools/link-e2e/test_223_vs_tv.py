#!/usr/bin/env python3
"""v2.23 end to end: the omarchy-link PC side in this repo (CLI, bar session, MCP tools, the camera relay) against
the launcher's real LinkServer on the JVM (LinkHarness + FakeHost switched to a 2.23 TV). Not part of the APK.

    ./gradlew compileDebugUnitTestJavaWithJavac && python3 tools/link-e2e/test_223_vs_tv.py
"""
import json
import os
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
LINK = Path(os.environ.get("OMARCHY_LINK") or (HERE.parents[2] / "pc-plugin/omarchy-link"))
sys.path[:0] = [str(HERE), str(LINK / "tests"), str(LINK / "lib")]
os.chdir(LINK / "tests")
import javatv  # noqa: E402  (first: it finds the Gradle jars under the real HOME)
import helpers  # noqa: E402  (isolated HOME)
from helpers import cli  # noqa: E402
from omarchy_link import actions, camera, config, mcp_bridge, session  # noqa: E402
from omarchy_link import client as link  # noqa: E402
from test_bar_popup import Out  # noqa: E402

OFFER = "v=0\r\no=- 1 2 IN IP4 127.0.0.1\r\ns=-\r\n"


class Tv223(unittest.TestCase):
    def setUp(self):
        helpers.reset_pc_state()
        self.tv = javatv.JavaTV(helpers.TMP / f"j223-{self.id().rsplit('.', 1)[-1]}", code="123456").start()
        cli("pair", f"127.0.0.1:{self.tv.port}", "--code", self.tv.code)
        p = config.Pairing.load()
        self.c = link.Client(p.tv, p.pc_id, False)

    def tearDown(self):
        self.tv.close()

    def keys(self):
        r = self.tv._cmd("keys")
        return r.split(",") if r else []

    def test_an_older_tv_refuses_cleanly(self):
        """A TV without the 2.23 features: the plugin gets a 409 it can explain, nothing reaches the TV."""
        out = Out()
        s = session.Session(out=out)
        s.state["connected"] = True
        for req in ({"op": "channels"}, {"op": "channel", "step": 1}, {"op": "inputs"}, {"op": "key", "key": "up"}):
            s.handle_op(req)
            st = [e["state"] for e in out.events() if e["event"] == "state"][-1]
            self.assertTrue(st["error"], req)
        r = cli("camera", check=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("no camera screen", r.stderr)

    def test_keys_microphone_channels_inputs_lights(self):
        self.tv._cmd("v223 on")
        caps = self.c.status()["capabilities"]
        for c in ("key:up", "key:settings", "key:sleep_lock", "tv:channels", "tv:inputs", "lights", "media:camera-in"):
            self.assertIn(c, caps)
        for k in ("up", "select", "settings", "notifications", "sleep_lock"):
            cli("key", k)
        self.assertEqual(self.keys()[-5:], ["up", "select", "settings", "notifications", "sleep_lock"])
        out = Out()
        s = session.Session(out=out)
        s.state["connected"] = True
        s.state["capabilities"] = caps

        def op(**req):
            s.handle_op(req)
            return [e["state"] for e in out.events() if e["event"] == "state"][-1]
        self.assertEqual(op(op="listen")["error"], "")
        self.assertEqual(self.tv._cmd("listened"), "true")
        self.assertEqual(op(op="channels")["channels"][0]["name"], "Demo One")
        self.assertEqual(op(op="channel", number="5-1")["error"], "")
        self.assertEqual(op(op="channel", step=1)["error"], "")
        self.assertIn('"number":"5-1"', self.tv._cmd("tuned"))
        self.assertEqual(len(op(op="inputs")["inputs"]), 2)
        self.assertEqual(op(op="input", id="hdmi1")["error"], "")
        self.assertTrue(op(op="input", id="tuner")["error"])   # not a passthrough input
        st = op(op="lights", action="refresh")
        self.assertEqual(st["lights"]["hub"]["hub"], "hue")
        op(op="lights", action="push")
        self.assertEqual(self.tv._cmd("pushed"), "true")

    def test_camera_offer_answer_hangup(self):
        self.tv._cmd("v223 on")
        b = camera.Bridge(self.c)
        st, out = b.offer({"sdp": OFFER})
        self.assertEqual(st, 200)
        self.assertEqual(b.answer()[1]["state"], "consent")
        self.assertEqual(self.tv._cmd("rtcanswer"), "true")
        a = b.answer()[1]
        self.assertEqual((a["state"], a["id"]), ("answered", out["id"]))
        self.assertIn("harness-answer", a["answer"])
        b.hangup()
        self.assertEqual(b.answer()[1]["state"], "ended")
        b.offer({"sdp": OFFER})
        self.tv._cmd("rtcdecline")
        self.assertEqual(b.answer()[1]["reason"], "declined on the TV")
        self.assertEqual(b.offer({"sdp": "not sdp"})[0], 400)   # checked on the PC first

    def test_the_tv_rejects_a_bad_offer_itself(self):
        self.tv._cmd("v223 on")
        with self.assertRaises(link.LinkError) as e:
            self.c.request("POST", "/v1/rtc", {"sdp": "hello"}, timeout=8)
        self.assertEqual(e.exception.status, 400)

    def test_tell_macros_and_agents(self):
        self.tv._cmd("v223 on")
        r = cli("do", "volume up 3, mute", "--yes")
        self.assertIn("✓ press volume up ×3", r.stdout)
        self.assertEqual(self.keys()[-4:], ["volume_up", "volume_up", "volume_up", "mute"])
        r = cli("macro", "run", "Cinema")
        self.assertIn("✓ Ambilight cinema at 25%", r.stdout)
        self.assertEqual(self.tv.config().get("ambilight_mode"), "cinema")

        def call(name, args, scope="control"):
            return mcp_bridge.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                      "params": {"name": name, "arguments": args}}, self.c, scope)
        r = call("tv_remote_steps", {"steps": [{"key": "home"}, {"key": "up", "repeat": 2}, {"channel": "+1"}]})
        done = json.loads(r["result"]["content"][0]["text"])["done"]
        self.assertTrue(all(d["ok"] for d in done), done)
        self.assertEqual(self.keys()[-3:], ["home", "up", "up"])
        self.assertTrue(call("tv_remote_steps", {"steps": [{"key": "power"}]})["result"]["isError"])
        self.assertIn("error", call("tv_macro_run", {"name": "Night"}, scope="notify"))   # notify cannot drive

    def test_bar_tell_runs_on_do_it(self):
        self.tv._cmd("v223 on")
        out = Out()
        s = session.Session(out=out)
        s.state["connected"] = True
        s.handle_op({"op": "tell", "text": "canale su e muto"})
        st = [e["state"] for e in out.events() if e["event"] == "state"][-1]
        self.assertEqual(st["tell"]["plan"], ["channel up", "press mute"])
        self.assertNotIn("mute", self.keys())
        s.handle_op({"op": "tell_run"})
        for _ in range(50):
            if "mute" in self.keys():
                break
            time.sleep(0.1)
        self.assertIn("mute", self.keys())


if __name__ == "__main__":
    unittest.main(verbosity=2)
