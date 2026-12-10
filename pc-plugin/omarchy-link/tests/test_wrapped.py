"""v2.24 Wrapped on the PC: only the numbers the TV gave, nothing invented."""
import unittest

import helpers  # noqa: F401
from omarchy_link import wrapped


class WrappedTest(unittest.TestCase):
    def test_lines_show_only_what_exists(self):
        self.assertEqual(wrapped.lines({"year": 2026}), ["My 2026 on OmarchyTV"])
        ls = wrapped.lines({"year": 2026, "appHours": 10, "apps": [{"label": "YouTube", "hours": 7}], "casts": 3})
        self.assertEqual(ls, ["My 2026 on OmarchyTV", "10 hours of TV", "1. YouTube  7 h", "3 casts from the PC"])

    def test_text_is_escaped_for_ffmpeg(self):
        self.assertEqual(wrapped._esc("a:b'c%"), "a\\:b’c\\%")


if __name__ == "__main__":
    unittest.main()
