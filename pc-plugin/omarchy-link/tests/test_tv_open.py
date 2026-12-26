import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
from omarchy_link import tv_open


class TvOpenTests(unittest.TestCase):
    def test_youtube_url_classified_as_youtube(self):
        item = tv_open.classify_for_tv("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        self.assertEqual(item["kind"], "youtube")

    def test_direct_video_url_classified_as_video(self):
        item = tv_open.classify_for_tv("https://example.com/demo/clip.mp4")
        self.assertEqual(item["kind"], "video")

    def test_web_page_classified_as_web_or_url(self):
        item = tv_open.classify_for_tv("https://example.com/article")
        self.assertIn(item["kind"], ("web", "url"))

    def test_rejects_empty_or_non_url_clipboard(self):
        with self.assertRaises(tv_open.OpenUrlError):
            tv_open.normalize_url("")
        with self.assertRaises(tv_open.OpenUrlError):
            tv_open.normalize_url("not a url at all")
        with self.assertRaises(tv_open.OpenUrlError):
            tv_open.normalize_url("javascript:alert(1)")

    def test_open_on_tv_reads_clipboard_when_no_arg(self):
        fake_client = mock.Mock()
        with mock.patch.object(tv_open.cast, "via_link", return_value={"ok": True}) as via:
            res = tv_open.open_on_tv(fake_client, None, clipboard_fn=lambda: "https://youtu.be/abc123XYZ00")
        self.assertEqual(res["kind"], "youtube")
        via.assert_called_once()
        args, kwargs = via.call_args
        self.assertIs(args[0], fake_client)
        self.assertEqual(args[1]["kind"], "youtube")
        self.assertFalse(kwargs["serve_ok"])


if __name__ == "__main__":
    unittest.main()
