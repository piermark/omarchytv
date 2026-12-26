package com.omarchytv.home;

import static com.omarchytv.home.CastSubtitleStyle.Field.*;
import static org.junit.Assert.assertEquals;

import java.util.Collections;
import java.util.HashMap;
import java.util.Map;

import org.junit.Test;

public class CastSubtitleStyleTest {
    private final CastSubtitleStyle style = new CastSubtitleStyle(Collections.emptyMap());

    @Test
    public void preservesOriginalAppearanceAndResetsAllChoices() {
        for (CastSubtitleStyle.Field field : CastSubtitleStyle.Field.values()) style.step(field, 1);
        style.reset();
        assertEquals(26, style.value(SIZE));
        assertEquals(0xFFFFFFFF, style.value(TEXT));
        assertEquals(0, style.background());
        assertEquals(0, style.value(POSITION));
    }

    @Test
    public void backgroundAndOpacityAreIndependentAndWrap() {
        style.step(BACKGROUND, -1);
        assertEquals(0x00FFFFFF, style.background());
        style.step(OPACITY, -1);
        assertEquals(0xFFFFFFFF, style.background());
        style.step(BACKGROUND, 1);
        assertEquals(0xFF000000, style.background());
        style.step(OPACITY, 1);
        assertEquals(0, style.background());
        style.step(OPACITY, 1);
        assertEquals(0x40000000, style.background());
    }

    @Test
    public void invalidPreferencesFallBackIndividually() {
        Map<String, Object> saved = new HashMap<>();
        saved.put("SIZE", -1);
        saved.put("TEXT", "yellow");
        saved.put("BACKGROUND", 99);
        saved.put("OPACITY", 2);
        saved.put("POSITION", 1);
        CastSubtitleStyle loaded = new CastSubtitleStyle(saved);
        assertEquals(26, loaded.value(SIZE));
        assertEquals(0xFFFFFFFF, loaded.value(TEXT));
        assertEquals(0x80000000, loaded.background());
        assertEquals(1, loaded.value(POSITION));
    }
}
