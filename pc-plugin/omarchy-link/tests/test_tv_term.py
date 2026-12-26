import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from omarchy_link import tv_term


class TvTermTests(unittest.TestCase):
    def test_mirrors_command_output_sets_and_clears_indicator_and_stops_on_exit(self):
        c = mock.Mock()
        c.status.return_value = {"ok": True}
        events = []
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            rc = tv_term.run_mirrored(
                c,
                [sys.executable, "-c", "print('hello from pc'); print('step 2')"],
                tv_name="Living Room TV",
                state_dir=td,
                notify_fn=lambda active, tv, cmd: events.append((active, tv, cmd)),
                min_interval=0.0,
            )
            self.assertEqual(rc, 0)
            # Indicator cleared after exit
            self.assertFalse(tv_term.indicator_path(td).exists())
            self.assertEqual(tv_term.waybar_status(td)["class"], "inactive")
        # Indicator shown on start and cleared on exit
        self.assertEqual(events[0][0], True)
        self.assertEqual(events[-1][0], False)
        # Checked TV connected via status(), pushed PUT /v1/term, then stopped via DELETE /v1/term
        c.status.assert_called_once()
        methods = [(call.args[0], call.args[1]) for call in c.request.call_args_list]
        self.assertIn(("PUT", "/v1/term"), methods)
        self.assertEqual(methods[-1], ("DELETE", "/v1/term"))

    def test_waybar_status_when_active(self):
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            tv_term._set_indicator("Sony TV", "make test", state_dir=td, notify_fn=lambda *a: None)
            wb = tv_term.waybar_status(td)
            self.assertEqual(wb["class"], "active")
            self.assertIn("TV TERM", wb["text"])
            self.assertIn("Sony TV", wb["tooltip"])

    def test_refuses_empty_command(self):
        c = mock.Mock()
        with self.assertRaises(ValueError):
            tv_term.run_mirrored(c, [])


if __name__ == "__main__":
    unittest.main()
