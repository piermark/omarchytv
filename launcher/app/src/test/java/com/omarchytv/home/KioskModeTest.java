package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.json.JSONObject;
import org.junit.Test;

public class KioskModeTest {
    @Test
    public void offByDefault() throws Exception {
        assertFalse(KioskMode.parse(null).enabled);
        assertFalse(KioskMode.parse(new JSONObject("{}")).enabled);
        assertFalse(KioskMode.parse(new JSONObject("{\"kiosk\": {\"mode\": \"slideshow\"}}")).enabled);
    }

    @Test
    public void modesAndValidation() throws Exception {
        KioskMode app = KioskMode.parse(new JSONObject("{\"kiosk\": {\"enabled\": true, \"mode\": \"app\", \"app\": \"org.example.signage\"}}"));
        assertTrue(app.enabled);
        assertEquals("app", app.mode);
        KioskMode noApp = KioskMode.parse(new JSONObject("{\"kiosk\": {\"enabled\": true, \"mode\": \"app\"}}"));
        assertFalse(noApp.enabled);
        KioskMode badUrl = KioskMode.parse(new JSONObject("{\"kiosk\": {\"enabled\": true, \"mode\": \"page\", \"url\": \"javascript:alert(1)\"}}"));
        assertFalse(badUrl.enabled);
        KioskMode page = KioskMode.parse(new JSONObject("{\"kiosk\": {\"enabled\": true, \"mode\": \"page\", \"url\": \"https://signage.example.lan/\"}}"));
        assertTrue(page.enabled);
        KioskMode show = KioskMode.parse(new JSONObject("{\"kiosk\": {\"enabled\": true, \"intervalSec\": 1}}"));
        assertEquals("slideshow", show.mode);
        assertEquals(10, show.intervalSec);
    }

    @Test
    public void pin() throws Exception {
        String hash = GuestProfile.sha256("abc:1357");
        KioskMode k = KioskMode.parse(new JSONObject("{\"kiosk\": {\"enabled\": true, \"pinSalt\": \"abc\", \"pinHash\": \"" + hash + "\"}}"));
        assertTrue(k.hasPin());
        assertTrue(k.checkPin("1357"));
        assertFalse(k.checkPin("0000"));
    }
}
