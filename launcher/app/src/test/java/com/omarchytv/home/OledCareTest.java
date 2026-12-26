package com.omarchytv.home;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/** Polish 11: opt-in OLED panel care (pixel shift + earlier screensaver, off by default). */
public class OledCareTest {
    @Test
    public void offByDefaultAndPreservesSettingsWhenOff() {
        assertEquals(600, OledCare.effectiveScreensaverSec(600, false));
        assertEquals(0, OledCare.effectiveScreensaverSec(0, false));
        assertArrayEquals(new int[]{0, 0}, OledCare.pixelShift(OledCare.SHIFT_STEP_MS * 3, false));
    }

    @Test
    public void capsScreensaverAndShiftsWithinSafeBoundsWhenOn() {
        assertEquals(180, OledCare.effectiveScreensaverSec(600, true));
        assertEquals(180, OledCare.effectiveScreensaverSec(0, true));
        assertEquals(60, OledCare.effectiveScreensaverSec(60, true));
        boolean moved = false;
        for (int i = 0; i < 8; i++) {
            int[] d = OledCare.pixelShift(i * OledCare.SHIFT_STEP_MS, true);
            assertTrue(Math.abs(d[0]) <= 3 && Math.abs(d[1]) <= 3);
            if (d[0] != 0 || d[1] != 0) moved = true;
        }
        assertTrue(moved);
    }
}
