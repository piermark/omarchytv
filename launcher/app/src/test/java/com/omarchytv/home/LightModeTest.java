package com.omarchytv.home;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.json.JSONObject;
import org.junit.Test;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

/** Light mode is on by default (automatic) and only acts on small TVs; an explicit "lightMode": false turns it off. */
public class LightModeTest {
    private static final long MB = 1024L * 1024L;

    @Test
    public void switchedOffNeverActive() {
        assertFalse(LightMode.active(false, true, 900 * MB));
        assertFalse(LightMode.active(false, false, 900 * MB));
    }

    @Test
    public void onOnlyForSmallTvs() {
        assertTrue(LightMode.active(true, false, 1000 * MB));
        assertTrue(LightMode.active(true, true, 3000 * MB));
        assertTrue(LightMode.active(true, false, 1200 * MB));
        assertFalse(LightMode.active(true, false, 1200 * MB + 1));
        assertFalse(LightMode.active(true, false, 2048 * MB));
        assertFalse(LightMode.active(true, false, 0));   // unknown RAM is not treated as small
    }

    @Test
    public void absentKeyIsAutomaticOnSmallTvAndInactiveOnBigTv() throws Exception {
        for (JSONObject j : new JSONObject[] {null, new JSONObject(), new JSONObject("{\"themeLoops\": true}")}) {
            assertTrue(LightMode.enabled(j));
            assertTrue(LightMode.active(LightMode.enabled(j), false, 1000 * MB));    // 1 GB TV
            assertTrue(LightMode.active(LightMode.enabled(j), true, 3000 * MB));     // low-RAM device
            assertFalse(LightMode.active(LightMode.enabled(j), false, 2048 * MB));   // bigger TV: unchanged
        }
    }

    @Test
    public void explicitFalseIsInactive() throws Exception {
        JSONObject j = new JSONObject("{\"lightMode\": false}");
        assertFalse(LightMode.enabled(j));
        assertFalse(LightMode.active(LightMode.enabled(j), false, 1000 * MB));
        assertFalse(LightMode.active(LightMode.enabled(j), true, 900 * MB));
    }

    @Test
    public void explicitTrueStaysOn() throws Exception {
        JSONObject j = new JSONObject("{\"lightMode\": true}");
        assertTrue(LightMode.enabled(j));
        assertTrue(LightMode.active(LightMode.enabled(j), false, 1000 * MB));
        assertFalse(LightMode.active(LightMode.enabled(j), false, 2048 * MB));
    }

    @Test
    public void configUsesTheAutomaticDefault() throws Exception {
        String cfg = new String(Files.readAllBytes(new File("src/main/java/com/omarchytv/home/LauncherConfig.java").toPath()), StandardCharsets.UTF_8);
        assertTrue(cfg.contains("lightMode = LightMode.enabled(j);"));
        assertFalse(cfg.contains("optBoolean(\"lightMode\", false)"));
    }

    @Test
    public void savingOtherSettingsDoesNotWriteLightMode() throws Exception {
        // LauncherConfig.update() is a read-modify-write of the file: it only adds "version" and what the edit puts.
        String cfg = new String(Files.readAllBytes(new File("src/main/java/com/omarchytv/home/LauncherConfig.java").toPath()), StandardCharsets.UTF_8);
        assertFalse(cfg.contains("put(\"lightMode\""));
        String main = new String(Files.readAllBytes(new File("src/main/java/com/omarchytv/home/MainActivity.java").toPath()), StandardCharsets.UTF_8);
        assertTrue(main.contains("applyLive(\"wallpaper\", lLight, j -> j.put(\"lightMode\", n));"));
    }
}
