package com.omarchytv.home;

/**
 * Opt-in OLED panel protection ("oledPanel": true, default off). Android cannot reliably detect OLED panels, so
 * owners enable it explicitly: shifts the clock and Home panels by a few pixels every 2 minutes and caps the
 * screensaver idle timeout to 3 minutes.
 */
final class OledCare {
    static final int MAX_IDLE_SEC = 180;
    static final long SHIFT_STEP_MS = 120_000L;
    private static final int[][] ORBIT = {
            {0, 0}, {3, 0}, {3, 2}, {0, 3},
            {-3, 2}, {-3, 0}, {-2, -3}, {2, -2}
    };

    private OledCare() {
    }

    /** Effective screensaver idle delay in seconds (capped at 3 min when OLED care is on; unchanged when off). */
    static int effectiveScreensaverSec(int configuredSec, boolean oledPanel) {
        if (!oledPanel) return configuredSec;
        if (configuredSec <= 0) return MAX_IDLE_SEC;
        return Math.min(configuredSec, MAX_IDLE_SEC);
    }

    /** Gentle {dx, dy} pixel shift in dp-sized steps for the clock and Home panels; {0, 0} when off. */
    static int[] pixelShift(long nowMs, boolean oledPanel) {
        if (!oledPanel) return new int[]{0, 0};
        int idx = (int) Math.floorMod(nowMs / SHIFT_STEP_MS, ORBIT.length);
        return new int[]{ORBIT[idx][0], ORBIT[idx][1]};
    }
}
