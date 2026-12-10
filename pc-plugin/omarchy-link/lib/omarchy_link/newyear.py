"""v2.24 New Year: when the bar shows the countdown (from 26 December to an hour after midnight)."""

from __future__ import annotations

import datetime as dt

SHOW_FROM_DAY = 26     # 26 December
AFTER_S = 3600         # "✦ 2027" for an hour after midnight


def next_midnight(now: float) -> tuple[float, int]:
    """(epoch of the next local 1 January 00:00, that year)."""
    d = dt.datetime.fromtimestamp(now)
    target = dt.datetime(d.year + 1, 1, 1)
    return target.timestamp(), d.year + 1


def bar_state(now: float) -> dict | None:
    d = dt.datetime.fromtimestamp(now)
    if d.month == 1 and d.day == 1:
        last = dt.datetime(d.year, 1, 1).timestamp()
        if now - last < AFTER_S:
            return {"target": int(last), "year": d.year}
        return None
    if d.month == 12 and d.day >= SHOW_FROM_DAY:
        target, year = next_midnight(now)
        return {"target": int(target), "year": year}
    return None
