package com.omarchytv.home.link;

import static org.junit.Assert.assertEquals;

import org.json.JSONObject;
import org.junit.Test;

/** #183: tv_get_state says "app" while some other app (or the cast player) is in front, never "unknown" for it. */
public class StateScreenTest {
    private static JSONObject st(boolean on, boolean saver, boolean home) throws Exception {
        return new JSONObject().put("screenOn", on).put("screensaver", saver).put("homeVisible", home);
    }

    @Test
    public void screenValues() throws Exception {
        assertEquals("off", AppApi.screenOf(st(false, true, true)));
        assertEquals("screensaver", AppApi.screenOf(st(true, true, false)));
        assertEquals("home", AppApi.screenOf(st(true, false, true)));
        assertEquals("app", AppApi.screenOf(st(true, false, false)));   // no usage access: still "app", app null
        assertEquals("unknown", AppApi.screenOf(new JSONObject()));      // the status itself failed
    }
}
