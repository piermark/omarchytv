import json
import unittest

from omarchy_link import on_air


class OnAirTest(unittest.TestCase):
    def test_detects_running_mic_and_camera_in_pw_dump(self):
        dump = json.dumps([
            {
                "type": "PipeWire:Interface:Node",
                "info": {
                    "state": "running",
                    "props": {"media.class": "Stream/Input/Audio", "application.name": "Chromium"},
                },
            },
            {
                "type": "PipeWire:Interface:Node",
                "info": {
                    "state": "running",
                    "props": {"media.class": "Stream/Input/Video", "application.name": "Chromium"},
                },
            },
            {
                "type": "PipeWire:Interface:Node",
                "info": {
                    "state": "idle",
                    "props": {"media.class": "Stream/Input/Audio", "application.name": "IdleApp"},
                },
            },
        ])
        res = on_air.parse_pw_dump(dump)
        self.assertTrue(res["active"])
        self.assertTrue(res["mic"])
        self.assertTrue(res["camera"])
        self.assertEqual(res["app"], "Chromium")

    def test_idle_nodes_report_inactive(self):
        dump = json.dumps([
            {
                "type": "PipeWire:Interface:Node",
                "info": {"state": "suspended", "props": {"media.class": "Stream/Input/Audio"}},
            }
        ])
        res = on_air.parse_pw_dump(dump)
        self.assertFalse(res["active"])
        self.assertFalse(res["mic"])
        self.assertFalse(res["camera"])

    def test_pactl_fallback_skips_corked_and_detects_active(self):
        corked = 'Source Output #1\n\tCorked: yes\n\tProperties:\n\t\tapplication.name = "Muted"\n'
        self.assertFalse(on_air.parse_pactl_source_outputs(corked)["active"])
        live = 'Source Output #2\n\tCorked: no\n\tProperties:\n\t\tapplication.name = "Meet"\n'
        res = on_air.parse_pactl_source_outputs(live)
        self.assertTrue(res["active"])
        self.assertTrue(res["mic"])
        self.assertEqual(res["app"], "Meet")


if __name__ == "__main__":
    unittest.main()
