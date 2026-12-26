package com.omarchytv.home;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

/** Light mode is opt-in and only acts on small TVs. */
public class LightModeTest {
    private static final long MB = 1024L * 1024L;

    @Test
    public void offByDefaultNeverActive() {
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
    public void configDefaultsOff() throws Exception {
        String cfg = new String(Files.readAllBytes(new File("src/main/java/com/omarchytv/home/LauncherConfig.java").toPath()), StandardCharsets.UTF_8);
        assertTrue(cfg.contains("lightMode = j != null && j.optBoolean(\"lightMode\", false);"));
    }
}
