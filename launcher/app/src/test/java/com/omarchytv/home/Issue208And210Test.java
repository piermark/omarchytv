package com.omarchytv.home;

import com.omarchytv.home.link.HomeWidgets;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

import static org.junit.Assert.*;

public class Issue208And210Test {

    @Test
    public void homeVisibleClearsStuckScreensaver() {
        OmarchyLink.setScreensaver(true);
        assertTrue(OmarchyLink.screensaverShown());
        OmarchyLink.setHomeVisible(true);
        assertFalse("Returning to Home must clear screensaver=true (#208)", OmarchyLink.screensaverShown());
    }

    @Test
    public void widgetsExcludedFromRestSigForInPlaceUpdate() throws Exception {
        JSONObject a = new JSONObject()
                .put("theme", "tokyo-night")
                .put("widgets", new JSONArray().put(new JSONObject().put("id", "w1").put("data", new JSONObject().put("text", "old"))));
        JSONObject b = new JSONObject()
                .put("theme", "tokyo-night")
                .put("widgets", new JSONArray().put(new JSONObject().put("id", "w1").put("data", new JSONObject().put("text", "new"))));
        LauncherConfig ca = new LauncherConfig(null, a, 0L);
        LauncherConfig cb = new LauncherConfig(null, b, 0L);
        assertEquals("Widget content update must not change restSig (no Activity.recreate) (#208)", ca.restSig, cb.restSig);
    }

    @Test
    public void imageWidgetRefreshSecValidatedAndCacheBusted() throws Exception {
        JSONArray all = new JSONArray();
        JSONObject w = HomeWidgets.create(all, new JSONObject()
                .put("id", "cam1")
                .put("type", "image")
                .put("data", new JSONObject().put("url", "http://192.168.1.50/snap.png").put("fit", "contain").put("refreshSec", 15)),
                "pc", 1000L);
        assertEquals(15, w.getJSONObject("data").getInt("refreshSec"));
        assertEquals("http://192.168.1.50/snap.png?_otv=42", WidgetGrid.cacheBust("http://192.168.1.50/snap.png", 42L));
        assertEquals("http://192.168.1.50/snap.png?a=1&_otv=42", WidgetGrid.cacheBust("http://192.168.1.50/snap.png?a=1", 42L));

        // Clamp low positive values to 5s minimum
        JSONObject w2 = HomeWidgets.create(all, new JSONObject()
                .put("id", "cam2")
                .put("type", "image")
                .put("data", new JSONObject().put("url", "http://192.168.1.50/snap2.png").put("refreshSec", 1)),
                "pc", 1000L);
        assertEquals(5, w2.getJSONObject("data").getInt("refreshSec"));
    }

    @Test
    public void classicHomeFlagAndHomeStartPage() throws Exception {
        JSONArray all = new JSONArray();
        HomeWidgets.create(all, new JSONObject()
                .put("id", "score")
                .put("type", "stat")
                .put("classicHome", true)
                .put("data", new JSONObject().put("value", "3-1")),
                "pc", 1000L);
        HomeWidgets.create(all, new JSONObject()
                .put("id", "other")
                .put("type", "text")
                .put("data", new JSONObject().put("text", "hidden")),
                "pc", 1000L);
        JSONArray cw = HomeWidgets.classicHomeWidgets(all);
        assertEquals(1, cw.length());
        assertEquals("score", cw.getJSONObject(0).getString("id"));

        // Can toggle classicHome off via update
        HomeWidgets.update(all, "score", new JSONObject().put("classicHome", false), 1001L);
        assertEquals(0, HomeWidgets.classicHomeWidgets(all).length());

        // homeStartPage config parsing & clamping
        LauncherConfig c = new LauncherConfig(null, new JSONObject().put("homeStartPage", 2), 0L);
        assertEquals(2, c.homeStartPage);
        LauncherConfig neg = new LauncherConfig(null, new JSONObject().put("homeStartPage", -5), 0L);
        assertEquals(0, neg.homeStartPage);
    }

    @Test
    public void lanUrlScreensaverAllowsLanRejectsPublic() throws Exception {
        LauncherConfig ok = new LauncherConfig(null, new JSONObject().put("screensaver", new JSONObject().put("mode", "url").put("url", "http://192.168.1.10:3000/dashboard")), 0L);
        assertEquals("url", ok.screensaverMode);
        assertEquals("http://192.168.1.10:3000/dashboard", ok.screensaverUrl);

        LauncherConfig bad = new LauncherConfig(null, new JSONObject().put("screensaver", new JSONObject().put("mode", "url").put("url", "https://evil.example.com/")), 0L);
        assertEquals("", bad.screensaverUrl);
        assertNotEquals("url", bad.screensaverMode);
    }
}
