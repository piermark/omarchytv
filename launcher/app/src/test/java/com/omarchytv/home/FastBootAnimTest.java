package com.omarchytv.home;

import org.junit.Test;
import static org.junit.Assert.*;

public class FastBootAnimTest {
    @Test
    public void totalDurationIsUnderTwoSeconds() {
        assertTrue("boot animation must stay under 2 seconds", FastBootView.TOTAL_MS < 2000);
        assertTrue(FastBootView.LINES_MS < FastBootView.LOGO_MS);
        assertTrue(FastBootView.LOGO_MS < FastBootView.TOTAL_MS);
    }

    @Test
    public void optInAndSkippedInLightModeAndWeakTvs() {
        assertFalse("off by default", FastBootView.shouldRun(false, false, false));
        assertFalse("skipped in light mode", FastBootView.shouldRun(true, true, false));
        assertFalse("skipped on weak TVs", FastBootView.shouldRun(true, false, true));
        assertTrue("runs when enabled on capable TV outside light mode", FastBootView.shouldRun(true, false, false));
    }

    @Test
    public void progressBoundsAreMonotonic() {
        assertEquals(1, FastBootView.visibleLineCount(0));
        assertEquals(FastBootView.BOOT_LINES.length, FastBootView.visibleLineCount(FastBootView.LINES_MS));
        assertEquals(0f, FastBootView.logoProgress(0), 0.001f);
        assertEquals(1f, FastBootView.logoProgress(FastBootView.LOGO_MS), 0.001f);
        assertEquals(1f, FastBootView.overlayAlpha(FastBootView.LOGO_MS), 0.001f);
        assertEquals(0f, FastBootView.overlayAlpha(FastBootView.TOTAL_MS), 0.001f);
    }
}
