package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNull;

import org.junit.Test;

import java.util.Arrays;
import java.util.Collections;
import java.util.List;

/** #204 Android TV: the TV tile input choice is opt-in; default and missing inputs mean Live TV. */
public class TvTileInputTest {
    private static final List<String> IDS = Arrays.asList("hdmi1", "hdmi2", "hdmi3");

    @Test
    public void defaultAndUnknownChoicesMeanLiveTv() {
        assertEquals("", TvTileInput.effective(null, IDS));
        assertEquals("", TvTileInput.effective("", IDS));
        assertEquals("", TvTileInput.effective("   ", IDS));
        assertEquals("", TvTileInput.effective("gone", IDS));
        assertEquals("", TvTileInput.effective("hdmi1", Collections.<String>emptyList()));
        assertEquals("hdmi3", TvTileInput.effective("hdmi3", IDS));
    }

    @Test
    public void okCyclesLiveTvThenEachInputThenBack() {
        assertEquals("hdmi1", TvTileInput.next("", IDS));
        assertEquals("hdmi2", TvTileInput.next("hdmi1", IDS));
        assertEquals("hdmi3", TvTileInput.next("hdmi2", IDS));
        assertEquals("", TvTileInput.next("hdmi3", IDS));
        assertEquals("hdmi1", TvTileInput.next("gone", IDS));   // a saved input that vanished counts as Live TV
        assertEquals("", TvTileInput.next("", Collections.<String>emptyList()));
    }

    @Test
    public void labelIsNullForLiveTv() {
        List<TvTileInput.Input> in = Arrays.asList(new TvTileInput.Input("hdmi1", "HDMI 1"), new TvTileInput.Input("hdmi3", "HDMI 3"));
        assertNull(TvTileInput.labelOf("", in));
        assertNull(TvTileInput.labelOf("hdmi2", in));
        assertEquals("HDMI 3", TvTileInput.labelOf("hdmi3", in));
    }
}
