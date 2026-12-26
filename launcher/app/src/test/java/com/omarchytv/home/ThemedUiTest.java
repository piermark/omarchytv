package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/** Polish 10: theme palette resolution for dialogs, inputs and notifications. */
public class ThemedUiTest {
    @Test
    public void resolvesFiveRolePaletteWithReadableContrast() {
        Theme t = Theme.cur();
        int[] pal = ThemedUi.dialogPalette(t);
        assertEquals(5, pal.length);
        assertEquals(t.bgDark, pal[0]);
        assertEquals(t.activeBorder, pal[1]);
        assertEquals(t.fgBright, pal[2]);
        double cr = Surfaces.contrast(Surfaces.luminance(pal[2] & 0xFFFFFF), Surfaces.luminance(pal[0] & 0xFFFFFF));
        assertTrue("Dialog text contrast should be >= 4.5, got " + cr, cr >= 4.5);
    }
}
