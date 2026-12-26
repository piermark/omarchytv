package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.json.JSONObject;
import org.junit.Test;

public class GuestProfileTest {
    @Test
    public void offByDefault() throws Exception {
        assertFalse(GuestProfile.parse(null).enabled);
        assertFalse(GuestProfile.parse(new JSONObject("{}")).enabled);
        assertFalse(GuestProfile.parse(new JSONObject("{\"guestProfile\": {\"profile\": \"kids\"}}")).enabled);
    }

    @Test
    public void allowedAppsOnlyAndSettingsBlocked() throws Exception {
        GuestProfile g = GuestProfile.parse(new JSONObject(
                "{\"guestProfile\": {\"enabled\": true, \"profile\": \"kids\", \"allowedApps\": [\"org.example.cartoons\", \"bad pkg\", \"org.example.cartoons\"]}}"));
        assertTrue(g.enabled);
        assertEquals("KIDS", g.title());
        assertEquals(1, g.allowedApps.size());
        assertTrue(g.allows("org.example.cartoons"));
        assertFalse(g.allows("com.android.tv.settings"));
        assertFalse(g.allows(null));
        assertFalse(GuestProfile.settingsAllowed(true));
        assertTrue(GuestProfile.settingsAllowed(false));
    }

    @Test
    public void pinIsCheckedAgainstSaltedHash() throws Exception {
        String salt = "s4lt";
        String hash = GuestProfile.sha256(salt + ":2468");
        GuestProfile g = GuestProfile.parse(new JSONObject("{\"guestProfile\": {\"enabled\": true, \"pinSalt\": \"" + salt
                + "\", \"pinHash\": \"" + hash + "\"}}"));
        assertTrue(g.hasPin());
        assertTrue(g.checkPin("2468"));
        assertFalse(g.checkPin("2469"));
        assertFalse(g.checkPin(null));
        GuestProfile bad = GuestProfile.parse(new JSONObject("{\"guestProfile\": {\"enabled\": true, \"pinHash\": \"1234\"}}"));
        assertFalse(bad.hasPin());   // a plain PIN in the config is not accepted as a hash
        assertFalse(bad.checkPin("1234"));
    }
}
