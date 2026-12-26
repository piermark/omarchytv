package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/** Polish 7: 150-200 ms page transitions, automatically off in light mode or on low-RAM devices. */
public class PageTransitionTest {
    @Test
    public void transitionsAre150To200MsNormallyAndZeroOnLightOrLowRam() {
        int normal = HomeV29.transitionMs(false, false);
        assertTrue(normal >= 150 && normal <= 200);
        assertEquals(0, HomeV29.transitionMs(true, false));
        assertEquals(0, HomeV29.transitionMs(false, true));
        assertEquals(0, HomeV29.transitionMs(true, true));
    }
}
