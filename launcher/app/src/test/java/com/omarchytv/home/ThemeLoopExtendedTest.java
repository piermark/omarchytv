package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/** Priority A: extended Omarchy 4.6 animated wallpapers policy and multi-theme loop discovery. */
public class ThemeLoopExtendedTest {
    @Test
    public void allowedOnlyWhenOptedInAndNotLightOrLowRam() {
        assertFalse(ThemeLoop.allowed(false, false, false));
        assertTrue(ThemeLoop.allowed(true, false, false));
        assertFalse(ThemeLoop.allowed(true, true, false));
        assertFalse(ThemeLoop.allowed(true, false, true));
        assertFalse(ThemeLoop.allowed(true, true, true));
    }

    @Test
    public void loopCandidatesIncludeBothWallpaperLoopsAndInlineThemeVideos() {
        String[] c = ThemeLoop.loopCandidates("wallpapers/cumulus/01-cloud-town-path.webp", false);
        assertEquals(2, c.length);
        assertEquals("wallpaper-loops/cumulus/01-cloud-town-path.mp4", c[0]);
        assertEquals("wallpapers/cumulus/01-cloud-town-path.mp4", c[1]);

        String[] cl = ThemeLoop.loopCandidates("wallpapers/last-horizon/01-eyes-wide.webp", true);
        assertEquals("wallpaper-loops/last-horizon/01-eyes-wide-light.mp4", cl[0]);
        assertEquals("wallpapers/last-horizon/01-eyes-wide-light.mp4", cl[1]);
    }
}
