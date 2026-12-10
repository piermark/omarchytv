"""v2.24 New Year countdown: in the bar from 26 December, on the TV at 23:59 on the PC's clock (off by default)."""
import datetime as dt
import io
import unittest

import helpers  # noqa: F401
from omarchy_link import newyear, session


def ts(*a):
    return dt.datetime(*a).timestamp()


class NewYearTest(unittest.TestCase):
    def test_bar_window(self):
        self.assertIsNone(newyear.bar_state(ts(2026, 12, 10, 12)))
        st = newyear.bar_state(ts(2026, 12, 26, 0, 0, 1))
        self.assertEqual(st, {"target": int(ts(2027, 1, 1)), "year": 2027})
        self.assertEqual(newyear.bar_state(ts(2027, 1, 1, 0, 30))["year"], 2027)   # "✦ 2027" for an hour
        self.assertIsNone(newyear.bar_state(ts(2027, 1, 1, 1, 30)))

    def test_session_publishes_and_opens_the_tv_once(self):
        s = session.Session(out=io.StringIO())
        calls = []
        tv = type("C", (), {"request": lambda self, m, p, b=None, **k: calls.append((m, p, b)) or {"ok": True}})()
        s.cfg["newYear"] = False
        s.push_new_year(tv, ts(2026, 12, 31, 23, 59, 10))
        self.assertIsNone(s.state.get("newYear"))
        self.assertEqual(calls, [])
        s.cfg["newYear"] = True
        s.push_new_year(tv, ts(2026, 12, 31, 22, 0))
        self.assertEqual(s.state["newYear"]["year"], 2027)
        self.assertEqual(calls, [])                       # not yet
        s.push_new_year(tv, ts(2026, 12, 31, 23, 59, 10))
        s.push_new_year(tv, ts(2026, 12, 31, 23, 59, 13))
        self.assertEqual(len(calls), 1)                   # once
        self.assertEqual(calls[0][:2], ("POST", "/v1/newyear"))
        self.assertEqual(calls[0][2]["inMs"], 50000)
        self.assertTrue(calls[0][2]["midnight"])   # the TV compares it with its own time zone


if __name__ == "__main__":
    unittest.main()
