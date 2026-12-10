package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import java.util.Calendar;

import org.junit.Test;

/** v2.24 when the New Year countdown opens. */
public class NewYearTest {
    private static long at(int y, int mo, int d, int h, int mi, int s) {
        Calendar c = Calendar.getInstance();
        c.clear();
        c.set(y, mo, d, h, mi, s);
        return c.getTimeInMillis();
    }

    @Test
    public void midnightIsTheNextFirstOfJanuary() {
        assertEquals(60_000L, NewYear.msToMidnight(at(2026, Calendar.DECEMBER, 31, 23, 59, 0)));
        assertEquals(24 * 3_600_000L, NewYear.msToMidnight(at(2026, Calendar.DECEMBER, 31, 0, 0, 0)));
        assertTrue(NewYear.msToMidnight(at(2027, Calendar.JANUARY, 1, 0, 0, 1)) > 300L * 24 * 3_600_000L);
    }

    @Test
    public void thePcsMidnightIsUsedOnlyInTheSameTimeZone() {
        // The PC calls at its own 23:59:10: midnight in 50 s on the PC's clock.
        assertEquals(50_000L, NewYear.chooseIn(50_000L, 49_000L));                 // same zone: the PC's exact second
        assertEquals(-1L, NewYear.chooseIn(50_000L, 50_000L + 3_600_000L));        // TV an hour behind (London, PC in Rome): its own 23:59 opens it
        assertEquals(-1L, NewYear.chooseIn(50_000L, 364L * 24 * 3_600_000L));     // TV ahead (Tokyo): already 2027 there
        assertEquals(600_000L, NewYear.chooseIn(50_000L, 600_000L));               // a TV clock 9 min off: its own midnight
    }

    @Test
    public void theYearIsTheOneThatStarts() {
        assertEquals(2027, NewYearActivity.yearAt(at(2027, Calendar.JANUARY, 1, 0, 0, 0)));
        assertEquals(2027, NewYearActivity.yearAt(at(2026, Calendar.DECEMBER, 10, 12, 0, 20)));   // a test on 10 Dec
    }

    @Test
    public void opensForTheLastMinuteOnlyWhenOn() {
        long evening = at(2026, Calendar.DECEMBER, 31, 22, 0, 0);
        assertEquals(-1, NewYear.openIn(evening, false));
        assertEquals(2 * 3_600_000L - 60_000L, NewYear.openIn(evening, true));
        assertEquals(-1, NewYear.openIn(at(2026, Calendar.DECEMBER, 10, 12, 0, 0), true));   // not today
        assertEquals(0, NewYear.openIn(at(2026, Calendar.DECEMBER, 31, 23, 59, 40), true));    // late: open now
        assertEquals(-1, NewYear.openIn(at(2027, Calendar.JANUARY, 1, 0, 5, 0), true));         // after midnight
    }
}
