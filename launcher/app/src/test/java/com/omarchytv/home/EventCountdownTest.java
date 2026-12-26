package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;

import org.junit.Test;

import java.util.Calendar;
import java.util.GregorianCalendar;

/** Phase 1 item 1: custom event countdown voice/text parser and duration formatter. */
public class EventCountdownTest {
    @Test
    public void parsesEnglishAndItalianDurations() {
        long now = new GregorianCalendar(2026, Calendar.DECEMBER, 26, 10, 0).getTimeInMillis();
        EventCountdown.Request f1 = EventCountdown.parse("countdown 5m for F1 Start", now);
        assertNotNull(f1);
        assertEquals("F1 Start", f1.title);
        assertEquals(300_000L, f1.inMs);

        EventCountdown.Request build = EventCountdown.parse("timer 1h 30m build end", now);
        assertNotNull(build);
        assertEquals("build end", build.title);
        assertEquals(5_400_000L, build.inMs);

        EventCountdown.Request it = EventCountdown.parse("conto alla rovescia 2 ore per lancio razzo", now);
        assertNotNull(it);
        assertEquals("lancio razzo", it.title);
        assertEquals(7_200_000L, it.inMs);
    }

    @Test
    public void parsesIsoDateAndRejectsNonCountdowns() {
        long now = new GregorianCalendar(2026, Calendar.DECEMBER, 26, 10, 0).getTimeInMillis();
        EventCountdown.Request dt = EventCountdown.parse("countdown to 2027-01-01 00:00 Birthday", now);
        assertNotNull(dt);
        assertEquals("Birthday", dt.title);
        assertNull(EventCountdown.parse("open YouTube", now));
        assertNull(EventCountdown.parse("what is the weather", now));
    }

    @Test
    public void formatsRemainingClock() {
        assertEquals("00:45", EventCountdown.formatRemaining(45));
        assertEquals("05:00", EventCountdown.formatRemaining(300));
        assertEquals("01:30:05", EventCountdown.formatRemaining(5405));
        assertEquals("2d 03:04", EventCountdown.formatRemaining(2 * 86400 + 3 * 3600 + 4 * 60));
    }
}
