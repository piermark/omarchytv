package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.json.JSONObject;
import org.junit.Test;

/** Phase 2: On air banner state transitions and formatting. */
public class OnAirTest {
    @Test
    public void tracksStateTransitionsAndFormatsBanner() throws Exception {
        OnAir.clear();
        assertFalse(OnAir.isActive());
        assertEquals("", OnAir.bannerText(false, false, false, "IN CALL"));

        assertTrue(OnAir.update(new JSONObject().put("active", true).put("mic", true).put("camera", false)));
        assertTrue(OnAir.isActive());
        assertFalse(OnAir.update(new JSONObject().put("active", true).put("mic", true).put("camera", false)));
        assertEquals("● IN CALL · MIC", OnAir.bannerText(true, true, false, "IN CALL"));
        assertEquals("● IN CALL · MIC + CAM", OnAir.bannerText(true, true, true, "IN CALL"));
        assertEquals("● IN CALL · CAM", OnAir.bannerText(true, false, true, "IN CALL"));

        assertTrue(OnAir.update(new JSONObject().put("active", false).put("mic", false).put("camera", false)));
        assertFalse(OnAir.isActive());
    }
}
