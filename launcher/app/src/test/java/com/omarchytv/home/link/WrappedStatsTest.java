package com.omarchytv.home.link;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/** v2.24 Wrapped's own counters: per year, themes once a day. */
public class WrappedStatsTest {
    @Test
    public void countsAndThemes() {
        WrappedStats s = new WrappedStats(null, 2026, "2026-12-11");
        s.add("casts", 1);
        s.add("casts", 2);
        s.add("pulseMs", 3_600_000);
        s.add("casts", -5);   // never down
        s.themeSeen("tokyo-night", "2026-12-11");
        s.themeSeen("tokyo-night", "2026-12-11");   // same day: once
        s.themeSeen("tokyo-night", "2026-12-12");
        s.themeSeen("ai-neon-rain", "2026-12-12");
        WrappedStats again = new WrappedStats(s.json(), 2026, "2026-12-13");
        assertEquals(3, again.get("casts"));
        assertEquals("2026-12-11", again.since());
        assertEquals("tokyo-night", again.themes().get(0)[0]);
        assertEquals("2", again.themes().get(0)[1]);
    }

    @Test
    public void aNewYearStartsEmpty() {
        WrappedStats old = new WrappedStats(null, 2026, "2026-12-11");
        old.add("radio", 40);
        WrappedStats s = new WrappedStats(old.json(), 2027, "2027-01-01");
        assertEquals(0, s.get("radio"));
        assertTrue(s.themes().isEmpty());
        assertEquals("2027-01-01", s.since());
    }
}
