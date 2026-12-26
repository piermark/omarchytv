package com.omarchytv.home;

/** Pure path mapping for Omarchy 4.6-style wallpaper loops. */
final class ThemeLoop {
    private ThemeLoop() {
    }

    static String loopPath(String stillAsset, boolean light) {
        if (stillAsset == null || !stillAsset.startsWith("wallpapers/") || !stillAsset.endsWith(".webp")) return null;
        String rel = stillAsset.substring("wallpapers/".length(), stillAsset.length() - 5);
        return "wallpaper-loops/" + rel + (light ? "-light" : "") + ".mp4";
    }
}
