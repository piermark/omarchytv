import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from omarchy_link import tv_config


class TvConfigEditTests(unittest.TestCase):
    def test_strips_secrets_from_editor_and_preserves_on_save(self):
        c = mock.Mock()
        c.request.side_effect = [
            {"config": {
                "theme": "tokyo-night",
                "pairingToken": "secret-pair-123",
                "grokApiKey": "xai-secret-456",
                "nested": {"webhookKey": "wh-secret-789", "enabled": True},
            }},
            {"ok": True},
        ]
        seen_in_editor = {}

        def fake_editor(path: Path):
            txt = path.read_text(encoding="utf-8")
            seen_in_editor["raw"] = txt
            data = json.loads(txt)
            data["theme"] = "catppuccin"
            path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

        res = tv_config.edit_tv_config(c, editor_fn=fake_editor)
        self.assertTrue(res["ok"])
        self.assertTrue(res["changed"])
        # Secrets must NEVER appear in the editable file
        self.assertNotIn("secret-pair-123", seen_in_editor["raw"])
        self.assertNotIn("xai-secret-456", seen_in_editor["raw"])
        self.assertNotIn("wh-secret-789", seen_in_editor["raw"])
        # Secrets must be preserved in PUT /v1/config
        put_call = c.request.call_args_list[1]
        self.assertEqual(put_call.args[0], "PUT")
        self.assertEqual(put_call.args[1], "/v1/config")
        pushed = put_call.args[2]["config"]
        self.assertEqual(pushed["theme"], "catppuccin")
        self.assertEqual(pushed["pairingToken"], "secret-pair-123")
        self.assertEqual(pushed["grokApiKey"], "xai-secret-456")
        self.assertEqual(pushed["nested"]["webhookKey"], "wh-secret-789")

    def test_invalid_json_reports_line_and_keeps_previous_config(self):
        c = mock.Mock()
        c.request.return_value = {"config": {"theme": "tokyo-night"}}

        def bad_editor(path: Path):
            path.write_text('{\n  "theme": "tokyo-night",\n  bad_line\n}\n', encoding="utf-8")

        with self.assertRaises(tv_config.ConfigValidationError) as ctx:
            tv_config.edit_tv_config(c, editor_fn=bad_editor)
        self.assertEqual(ctx.exception.line, 3)
        self.assertIn("line 3", ctx.exception.format_error())
        # Must only have called GET /v1/config, never PUT
        self.assertEqual(len(c.request.call_args_list), 1)

    def test_type_error_reports_line_and_keeps_previous_config(self):
        c = mock.Mock()
        c.request.return_value = {"config": {"theme": "tokyo-night"}}

        def bad_type_editor(path: Path):
            path.write_text('{\n  "theme": 123\n}\n', encoding="utf-8")

        with self.assertRaises(tv_config.ConfigValidationError) as ctx:
            tv_config.edit_tv_config(c, editor_fn=bad_type_editor)
        self.assertEqual(ctx.exception.line, 2)
        self.assertEqual(len(c.request.call_args_list), 1)

    def test_unchanged_file_is_noop(self):
        c = mock.Mock()
        c.request.return_value = {"config": {"theme": "tokyo-night"}}
        res = tv_config.edit_tv_config(c, editor_fn=lambda _p: None)
        self.assertTrue(res["ok"])
        self.assertFalse(res["changed"])
        self.assertEqual(len(c.request.call_args_list), 1)


if __name__ == "__main__":
    unittest.main()
