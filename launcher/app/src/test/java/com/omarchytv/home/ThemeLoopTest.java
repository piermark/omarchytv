package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

/** Omarchy 4.6-style loops: opt-in, mapped from the current still, and the bundled Eyes Wide loop is a TV-sized H.264. */
public class ThemeLoopTest {

    private static String read(String p) throws Exception {
        return new String(Files.readAllBytes(new File(p).toPath()), StandardCharsets.UTF_8);
    }

    @Test
    public void loopPathFollowsTheStillName() {
        assertEquals("wallpaper-loops/last-horizon/01-eyes-wide.mp4",
                ThemeLoop.loopPath("wallpapers/last-horizon/01-eyes-wide.webp", false));
        assertEquals("wallpaper-loops/last-horizon/01-eyes-wide-light.mp4",
                ThemeLoop.loopPath("wallpapers/last-horizon/01-eyes-wide.webp", true));
        assertNull(ThemeLoop.loopPath(null, false));
        assertNull(ThemeLoop.loopPath("procedural", false));
    }

    @Test
    public void offByDefault() throws Exception {
        String cfg = read("src/main/java/com/omarchytv/home/LauncherConfig.java");
        assertTrue(cfg.contains("themeLoops = j != null && j.optBoolean(\"themeLoops\", false);"));
    }

    @Test
    public void bundledLoopsExistAndStaySmall() {
        File full = new File("src/main/assets/wallpaper-loops/last-horizon/01-eyes-wide.mp4");
        File light = new File("src/main/assets/wallpaper-loops/last-horizon/01-eyes-wide-light.mp4");
        assertTrue(full.isFile());
        assertTrue(light.isFile());
        assertTrue("720p loop under 1 MB", full.length() < 1024 * 1024);
        assertTrue("light loop smaller than full", light.length() < full.length());
    }

    @Test
    public void existingIntroPathIsOnlySkippedWhenTheOptionIsOn() throws Exception {
        String m = read("src/main/java/com/omarchytv/home/MainActivity.java");
        assertTrue(m.contains("if (cfg.themeLoops && root != null && playThemeLoop(cfg)) return;"));
        assertFalse(m.contains("themeLoops = true"));
    }
}
