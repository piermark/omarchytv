package com.omarchytv.home;

/**
 * Pure path mapping and device policy for Omarchy 4.6-style animated theme wallpapers.
 * Opt-in ("themeLoops": true, default off), automatically off in light mode and on low-RAM TVs.
 */
final class ThemeLoop {
    private ThemeLoop() {
    }

    /** Animated wallpapers run only when explicitly opted in and neither light mode nor low-RAM is active. */
    static boolean allowed(boolean themeLoops, boolean lightMode, boolean lowRam) {
        return themeLoops && !lightMode && !lowRam;
    }

    static String loopPath(String stillAsset, boolean light) {
        if (stillAsset == null || !stillAsset.startsWith("wallpapers/") || !stillAsset.endsWith(".webp")) return null;
        String rel = stillAsset.substring("wallpapers/".length(), stillAsset.length() - 5);
        return "wallpaper-loops/" + rel + (light ? "-light" : "") + ".mp4";
    }

    /**
     * Candidate MP4 loop assets for a still wallpaper: first assets/wallpaper-loops/<rel>[-light].mp4,
     * then assets/wallpapers/<rel>[-light].mp4 (covers themes like cumulus that ship MP4s alongside stills).
     */
    static String[] loopCandidates(String stillAsset, boolean light) {
        if (stillAsset == null || !stillAsset.startsWith("wallpapers/") || !stillAsset.endsWith(".webp")) {
            return new String[0];
        }
        String rel = stillAsset.substring("wallpapers/".length(), stillAsset.length() - 5);
        String suffix = (light ? "-light" : "") + ".mp4";
        return new String[]{
                "wallpaper-loops/" + rel + suffix,
                "wallpapers/" + rel + suffix
        };
    }
}
