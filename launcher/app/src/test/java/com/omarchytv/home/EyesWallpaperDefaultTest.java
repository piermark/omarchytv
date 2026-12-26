package com.omarchytv.home;

import org.json.JSONObject;
import org.junit.Test;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

/** v2.21: Last Horizon (Eyes Wide) is the default Home again, only where nobody chose. */
public class EyesWallpaperDefaultTest {

    private static void assertEyes(JSONObject j) {
        assertEquals("omarchy", j.optString("wallpaper"));
        assertEquals(0, j.optInt("wallpaper_bg", -1));
        assertFalse(j.optBoolean("random_wallpaper", true));
        assertTrue(j.optBoolean("wallpaperLoop", false));
    }

    @Test
    public void newInstallGetsTheEyesLoopingAndNoFractals() throws Exception {
        JSONObject j = new JSONObject();
        assertTrue(LauncherConfig.eyesWallpaperDefault(j));
        assertEyes(j);
        assertEquals("last-horizon", j.getJSONObject("theme").getString("name"));
        assertFalse(j.getBoolean("random_theme"));
        assertFalse("the 2.20 migration does not run after", LauncherConfig.fractalWallpaperDefault(j));
        assertEyes(j);
        assertFalse("once", LauncherConfig.eyesWallpaperDefault(j));
    }

    @Test
    public void the220DefaultFractalsBecomeTheEyes() throws Exception {
        JSONObject j = new JSONObject();
        LauncherConfig.fractalWallpaperDefault(j);   // what 2.20 did on its first launch
        assertTrue(LauncherConfig.eyesWallpaperDefault(j));
        assertEyes(j);
    }

    @Test
    public void fractalsPickedByHandStay() throws Exception {
        JSONObject j = new JSONObject().put("fractalWp220", true);
        LauncherConfig.lockWallpaper(j, FractalLayer.ID, 0);
        assertTrue(LauncherConfig.eyesWallpaperDefault(j));
        assertEquals(FractalLayer.ID, j.getString("wallpaper"));
        assertFalse(j.has("wallpaperLoop"));
    }

    @Test
    public void explicitChoicesStay() throws Exception {
        for (String wp : new String[]{"omafire:embers", "wallpapers/tokyo-night/01-liftoff-sunset.webp", "procedural"}) {
            JSONObject j = new JSONObject().put("wallpaper", wp).put("random_wallpaper", false);
            assertTrue(LauncherConfig.eyesWallpaperDefault(j));
            assertEquals(wp, j.getString("wallpaper"));
        }
        JSONObject locked = new JSONObject().put("wallpaper", "omarchy").put("random_wallpaper", false).put("wallpaper_bg", 2);
        assertTrue(LauncherConfig.eyesWallpaperDefault(locked));
        assertEquals(2, locked.getInt("wallpaper_bg"));
    }

    @Test
    public void aThemePickedByHandKeepsItsTheme() throws Exception {
        JSONObject j = new JSONObject().put("random_theme", false)
                .put("theme", new JSONObject().put("name", "gruvbox").put("source", "tv"));
        LauncherConfig.fractalWallpaperDefault(j);
        assertTrue(LauncherConfig.eyesWallpaperDefault(j));
        assertEquals("gruvbox", j.getJSONObject("theme").getString("name"));
        assertEquals("omarchy", j.getString("wallpaper"));   // the theme's own wallpaper, as before 2.20
    }

    @Test
    public void loopGuardStopsOnlyASlowLoop() {
        WallpaperLoopGuard ok = new WallpaperLoopGuard(15), slow = new WallpaperLoopGuard(15);
        boolean okTrip = false, slowTrip = false;
        for (long t = 0; t <= 20_000; t += 67) okTrip |= ok.frame(t);       // ~15 fps
        for (long t = 0; t <= 20_000; t += 250) slowTrip |= slow.frame(t);  // 4 fps
        assertFalse(okTrip);
        assertTrue(slowTrip);
    }

    @Test
    public void jadeHorseCarvedIntroHasLightCopyForWeakTvs() {
        java.io.File full = new java.io.File("src/main/assets/wallpapers/jade-horse/02-carved-jade-horse.mp4");
        java.io.File light = new java.io.File("src/main/assets/wallpapers/jade-horse/02-carved-jade-horse-light.mp4");
        java.io.File still = new java.io.File("src/main/assets/wallpapers/jade-horse/02-carved-jade-horse.webp");
        assertTrue("still exists", still.isFile());
        assertTrue("full intro exists", full.isFile());
        assertTrue("light intro exists for weak TVs", light.isFile());
        assertTrue("light intro smaller than full", light.length() > 0 && light.length() < full.length());
        String[] cands = ThemeLoop.loopCandidates("wallpapers/jade-horse/02-carved-jade-horse.webp", true);
        assertEquals("wallpapers/jade-horse/02-carved-jade-horse-light.mp4", cands[1]);
    }

    @Test
    public void omarchyThemeLoopsHaveLightCopiesForWeakTvs() {
        String[] stills = {
                "retro-82/10-the-forgotten-boat", "catppuccin-latte/03-color-fade", "catppuccin/05-totoro",
                "ethereal/04-cosmic", "hackerman/04-synth-scape", "lumon/04-united-in-severance",
                "lupine/07-cherry-blossom-bokeh", "nord/05-city-view", "ristretto/06-launch",
                "vantablack/06-dot-hands", "white/05-white",
                "last-horizon/01-eyes-wide"   // already bundled before 2.26
        };
        for (String rel : stills) {
            java.io.File still = new java.io.File("src/main/assets/wallpapers/" + rel + ".webp");
            java.io.File full = new java.io.File("src/main/assets/wallpapers/" + rel + ".mp4");
            java.io.File light = new java.io.File("src/main/assets/wallpapers/" + rel + "-light.mp4");
            assertTrue("still exists: " + rel, still.isFile());
            assertTrue("loop exists: " + rel, full.isFile());
            assertTrue("light loop exists for weak TVs: " + rel, light.isFile());
            assertTrue("light loop smaller than full: " + rel, light.length() > 0 && light.length() < full.length());
            assertEquals("light", WallpaperView.introPlan(true, light.isFile()));
            String[] cands = ThemeLoop.loopCandidates("wallpapers/" + rel + ".webp", true);
            assertEquals("wallpapers/" + rel + "-light.mp4", cands[1]);
        }
    }

    @Test
    public void tokyoNightLiftoffIntroHasLightCopyForWeakTvs() {
        java.io.File still = new java.io.File("src/main/assets/wallpapers/tokyo-night/01-liftoff-sunset.webp");
        java.io.File full = new java.io.File("src/main/assets/wallpapers/tokyo-night/01-liftoff-sunset.mp4");
        java.io.File light = new java.io.File("src/main/assets/wallpapers/tokyo-night/01-liftoff-sunset-light.mp4");
        assertTrue("still exists", still.isFile());
        assertTrue("full intro exists", full.isFile());
        assertTrue("light intro exists for weak TVs", light.isFile());
        assertTrue("light intro smaller than full", light.length() > 0 && light.length() < full.length());
        assertEquals("light", WallpaperView.introPlan(true, light.isFile()));
        String[] cands = ThemeLoop.loopCandidates("wallpapers/tokyo-night/01-liftoff-sunset.webp", true);
        assertEquals("wallpapers/tokyo-night/01-liftoff-sunset-light.mp4", cands[1]);
    }

    @Test
    public void weakTvsPlayOnlyALightCopy() {
        assertEquals("full", WallpaperView.introPlan(false, true));
        assertEquals("full", WallpaperView.introPlan(false, false));
        assertEquals("light", WallpaperView.introPlan(true, true));
        assertEquals("skip", WallpaperView.introPlan(true, false));   // no light copy: stay on the still image
    }

    @Test
    public void cumulusHasLightIntroCopiesForWeakTvs() {
        // Sony KD-55XE9005 (2 GB RAM, Mali-T860): preferPlain is true even with explicit lightMode=false.
        // Without *-light.mp4 copies, introPlan(true, false) returned "skip" so Cumulus stayed static.
        assertTrue(FractalView.preferPlain("Mali-T860", 2L * 1024 * 1024 * 1024, false, false));
        String[] clips = {"01-cloud-town-path", "02-cottage", "03-airship", "04-lighthouse"};
        for (String name : clips) {
            java.io.File full = new java.io.File("src/main/assets/wallpapers/cumulus/" + name + ".mp4");
            java.io.File light = new java.io.File("src/main/assets/wallpapers/cumulus/" + name + "-light.mp4");
            assertTrue("full clip exists: " + name, full.isFile());
            assertTrue("light clip exists for weak TVs: " + name, light.isFile());
            assertTrue("light clip smaller than full: " + name, light.length() > 0 && light.length() < full.length());
            assertEquals("light", WallpaperView.introPlan(true, light.isFile()));
        }
        String[] cands = ThemeLoop.loopCandidates("wallpapers/cumulus/04-lighthouse.webp", true);
        assertEquals("wallpapers/cumulus/04-lighthouse-light.mp4", cands[1]);
    }
}
