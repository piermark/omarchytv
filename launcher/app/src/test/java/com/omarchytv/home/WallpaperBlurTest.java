package com.omarchytv.home;

import org.junit.Test;
import static org.junit.Assert.*;

public class WallpaperBlurTest {
    @Test
    public void optInAndDisabledInLightMode() {
        assertFalse("off by default", WallpaperBlur.shouldBlur(false, false));
        assertFalse("off in light mode", WallpaperBlur.shouldBlur(true, true));
        assertTrue("on when enabled outside light mode", WallpaperBlur.shouldBlur(true, false));
    }

    @Test
    public void downscaleDimsFor1080p() {
        int[] d = WallpaperBlur.downscaleDims(1920, 1080);
        assertEquals(240, d[0]);
        assertEquals(135, d[1]);
    }

    @Test
    public void boxBlurSmoothsSharpEdge() {
        int w = 16, h = 8;
        int[] pix = new int[w * h];
        for (int y = 0; y < h; y++) {
            for (int x = 0; x < w; x++) {
                pix[y * w + x] = (x < 8) ? 0xFF000000 : 0xFFFFFFFF;
            }
        }
        WallpaperBlur.boxBlur(pix, w, h, 2);
        int edgeR = (pix[4 * w + 7] >> 16) & 0xFF;
        assertTrue("boundary pixel should be smoothed between 0 and 255, got " + edgeR,
                edgeR > 20 && edgeR < 235);
    }
}
