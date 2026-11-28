"""v2.23 the TV's own controls from the bar: arrows and OK, its settings, its microphone, channels, inputs and the
lights hub, end to end against the mock TV (signed, as on a real TV). A TV without them answers 409 and the widget
hides those controls; a TV with them (Android 13, a tuner, a lights hub) does what the button says."""
import unittest

import helpers
from helpers import cli
from mock_tv import MockTV, TV_223
from omarchy_link import bar, session
from test_bar_popup import Out


class TvOwnControls(unittest.TestCase):
    def setUp(self):
        helpers.reset_pc_state()
        helpers.set_theme("tokyo-night", helpers.TOKYO)
        self.tv = MockTV(helpers.TMP / f"tv223-{self.id().rsplit('.', 1)[-1]}", code="123456").start()
        cli("pair", f"127.0.0.1:{self.tv.port}", "--code", self.tv.code)
        self.out = Out()
        self.s = session.Session(out=self.out)
        self.s.state["connected"] = True

    def tearDown(self):
        self.tv.close()

    def op(self, **req):
        self.s.handle_op(req)
        states = [e["state"] for e in self.out.events() if e["event"] == "state"]
        return states[-1] if states else {"error": ""}

    def test_an_older_tv_says_it_cannot(self):
        for req in ({"op": "listen"}, {"op": "channels"}, {"op": "channel", "step": 1}, {"op": "inputs"},
                    {"op": "input", "id": "hdmi1"}, {"op": "key", "key": "up"}, {"op": "key", "key": "settings"}):
            self.assertTrue(self.op(**req)["error"], req)
        self.assertEqual(self.tv.listened, 0)

    def test_arrows_ok_settings_and_quick_settings(self):
        self.tv.extra_caps = list(TV_223)
        for k in ("up", "down", "left", "right", "select", "settings", "notifications", "sleep_lock"):
            self.assertEqual(self.op(op="key", key=k)["error"], "", k)
        self.assertEqual(self.tv.keys[-8:], ["up", "down", "left", "right", "select", "settings", "notifications", "sleep_lock"])
        self.assertIn("unknown key", self.op(op="key", key="power")["error"])   # still never

    def test_listen_on_the_tv(self):
        self.tv.extra_caps = ["assistant:listen"]
        self.assertEqual(self.op(op="listen")["error"], "")
        self.assertEqual(self.tv.listened, 1)
        self.assertIn("Listening on the TV: speak to it", self.out.toasts())

    def test_channels_by_number_and_step(self):
        self.tv.extra_caps = ["tv:channels"]
        st = self.op(op="channels")
        self.assertEqual([c["name"] for c in st["channels"]], ["Demo One", "Demo Five", "Demo Twenty"])
        self.assertIn("no current channel", self.op(op="channel", step=1)["error"])   # nothing tuned yet
        self.assertEqual(self.op(op="channel", number="5")["error"], "")
        self.assertEqual(self.tv.channel, 12)
        self.assertEqual(self.op(op="channel", step=1)["error"], "")
        self.assertEqual(self.tv.channel, 13)
        self.assertEqual(self.op(op="channel", step=1)["error"], "")
        self.assertEqual(self.tv.channel, 11)   # wraps around
        self.assertTrue(self.op(op="channel", number="99")["error"])
        self.assertIn("one of", self.op(op="channel", step=1, number="5")["error"])
        self.assertIn("step", self.op(op="channel", step=2)["error"])
        self.assertIn("number", self.op(op="channel", number="5; reboot")["error"])

    def test_inputs_switch_to_hdmi_only(self):
        self.tv.extra_caps = ["tv:inputs"]
        st = self.op(op="inputs")
        self.assertEqual([i["label"] for i in st["inputs"] if i["passthrough"]], ["HDMI 1", "HDMI 2"])
        self.assertEqual(self.op(op="input", id="hdmi2")["error"], "")
        self.assertEqual(self.tv.input, "hdmi2")
        self.assertIn("passthrough", self.op(op="input", id="tuner.local")["error"])
        self.assertTrue(self.op(op="input", id="hdmi9")["error"])

    def test_lights_hub_status_and_paint_now(self):
        self.tv.extra_caps = ["lights"]
        self.s.state["capabilities"] = ["lights"]
        st = self.op(op="lights", action="refresh")
        self.assertEqual(st["lights"]["hub"]["status"], "ok · 3 lights")
        self.assertNotIn("token", str(st["lights"]["hub"]).lower())   # no secrets come back
        self.op(op="lights", action="push")
        self.assertEqual(self.tv.lights_pushed, 1)
        self.assertIn("Lights painted with the theme", self.out.toasts())

    def test_channel_body(self):
        self.assertEqual(bar.channel_body({"id": 11}), {"id": 11})
        self.assertEqual(bar.channel_body({"number": " 5.1 "}), {"number": "5.1"})
        self.assertEqual(bar.channel_body({"step": -1}), {"step": -1})
        for bad in ({}, {"id": True}, {"id": -3}, {"id": "11"}, {"step": 0}, {"step": True}, {"number": "abc"}, {"id": 1, "step": 1}):
            with self.assertRaises(ValueError, msg=bad):
                bar.channel_body(bad)


if __name__ == "__main__":
    unittest.main()
