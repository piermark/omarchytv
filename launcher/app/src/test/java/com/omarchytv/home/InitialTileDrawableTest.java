package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/** Defect 3: apps, web apps and shortcuts without a logo get a themed initial tile. */
public class InitialTileDrawableTest {
    @Test
    public void extractsUppercaseInitialSkippingSymbols() {
        assertEquals("X", InitialTileDrawable.initial("X"));
        assertEquals("Y", InitialTileDrawable.initial("youtube"));
        assertEquals("1", InitialTileDrawable.initial("  1Password"));
        assertEquals("N", InitialTileDrawable.initial("@news"));
        assertEquals("?", InitialTileDrawable.initial("   "));
        assertEquals("?", InitialTileDrawable.initial(null));
        assertEquals("?", InitialTileDrawable.initial("!!!"));
    }

    @Test
    public void accentIsDeterministicAndFromThemePalette() {
        Theme t = Theme.cur();
        int c1 = InitialTileDrawable.accentFor("Plex", t);
        int c2 = InitialTileDrawable.accentFor("  plex  ", t);
        assertEquals(c1, c2);
        assertTrue(c1 == t.accent || c1 == t.cyan || c1 == t.blue || c1 == t.magenta || c1 == t.green || c1 == t.yellow);
    }

    @Test
    public void glyphColorContrastsWithFill() {
        Theme t = Theme.cur();
        int onLight = InitialTileDrawable.glyphColorFor(0xFFF5F5F5, t);
        int onDark = InitialTileDrawable.glyphColorFor(0xFF101014, t);
        assertTrue(InitialTileDrawable.luminance(onLight) < 0.4);
        assertTrue(InitialTileDrawable.luminance(onDark) > 0.6);
    }
}
