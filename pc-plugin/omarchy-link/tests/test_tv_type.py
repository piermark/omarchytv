import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from omarchy_link import tv_type


class TvTypeTests(unittest.TestCase):
    def test_send_text_posts_to_remote_text(self):
        c = mock.Mock()
        c.request.return_value = {"ok": True, "via": "accessibility"}
        res = tv_type.send_text(c, "hello tv", submit=True, append=False)
        self.assertTrue(res["ok"])
        c.request.assert_called_once_with("POST", "/v1/remote/text", {"text": "hello tv", "submit": True, "append": False})

    def test_rejects_empty_and_overlong_text(self):
        with self.assertRaises(ValueError):
            tv_type.prepare_text("")
        with self.assertRaises(ValueError):
            tv_type.prepare_text("x" * 600)

    def test_strips_newlines(self):
        self.assertEqual(tv_type.prepare_text("demo-pass\n"), "demo-pass")


if __name__ == "__main__":
    unittest.main()
