package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/** Night dim is opt-in and only active inside its window. */
public class NightDimTest {
    @Test
    public void offByDefaultNeverDims() {
        assertFalse(NightDim.active(false, "22:00", "07:00", 23 * 60));
        assertFalse(NightDim.active(false, "00:00", "23:59", 12 * 60));
    }

    @Test
    public void windowAcrossMidnight() {
        assertTrue(NightDim.active(true, "22:00", "07:00", 22 * 60));
        assertTrue(NightDim.active(true, "22:00", "07:00", 3 * 60));
        assertFalse(NightDim.active(true, "22:00", "07:00", 7 * 60));
        assertFalse(NightDim.active(true, "22:00", "07:00", 12 * 60));
        assertFalse(NightDim.active(true, "22:00", "07:00", 21 * 60 + 59));
    }

    @Test
    public void daytimeWindowAndBadValues() {
        assertTrue(NightDim.active(true, "13:00", "15:00", 14 * 60));
        assertFalse(NightDim.active(true, "13:00", "15:00", 15 * 60));
        assertFalse(NightDim.active(true, "10:00", "10:00", 10 * 60));
        assertEquals(22 * 60, NightDim.minutes("bad", 22 * 60));
        assertEquals(22 * 60, NightDim.minutes("25:00", 22 * 60));
        assertEquals(6 * 60 + 30, NightDim.minutes("06:30", 0));
        assertTrue(NightDim.active(true, "oops", null, 23 * 60));   // falls back to 22:00-07:00
    }
}
