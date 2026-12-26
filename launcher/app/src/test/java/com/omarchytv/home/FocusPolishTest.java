package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/** Polish 5: clearer remote focus scale-up. */
public class FocusPolishTest {
    @Test
    public void focusedTileScalesUpAndStaysCalmInLightMode() {
        assertEquals(1f, HomeV29.focusScale(false, false), 0.0001f);
        assertEquals(1f, HomeV29.focusScale(false, true), 0.0001f);
        assertTrue(HomeV29.focusScale(true, false) > 1.05f);
        assertTrue(HomeV29.focusScale(true, true) > 1.0f);
        assertTrue(HomeV29.focusScale(true, true) < HomeV29.focusScale(true, false));
    }
}
