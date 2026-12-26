package com.omarchytv.home;

import android.app.ActivityManager;
import android.content.Context;

/**
 * Light mode for 1 GB TVs, on by default and automatic (omarchytv.json "lightMode" absent or true). Only an explicit
 * "lightMode": false turns it off. When on and this TV is small
 * (ActivityManager.isLowRamDevice() or at most about 1.2 GB of RAM), the heavy animations stay off: the Radiomarchy
 * fractal wallpaper and OmaFire show the still underneath, fireworks are skipped, and the existing weak-TV plan
 * (FractalView.preferPlain) is used for intros, theme loops and radio fractals. Off, or on a bigger TV, nothing changes.
 */
final class LightMode {
    private LightMode() {
    }

    static final long MAX_RAM = 1200L * 1024 * 1024;

    static boolean smallTv(boolean lowRamDevice, long totalMem) {
        return lowRamDevice || (totalMem > 0 && totalMem <= MAX_RAM);
    }

    /** The setting: on unless omarchytv.json has an explicit "lightMode": false (absent key = automatic, on). */
    static boolean enabled(org.json.JSONObject j) {
        return j == null || j.optBoolean("lightMode", true);
    }

    static boolean active(boolean enabled, boolean lowRamDevice, long totalMem) {
        return enabled && smallTv(lowRamDevice, totalMem);
    }

    static boolean active(Context c) {
        try {
            if (c == null || !LauncherConfig.get(c).lightMode) return false;
            ActivityManager am = (ActivityManager) c.getSystemService(Context.ACTIVITY_SERVICE);
            if (am == null) return false;
            ActivityManager.MemoryInfo mi = new ActivityManager.MemoryInfo();
            am.getMemoryInfo(mi);
            return active(true, am.isLowRamDevice(), mi.totalMem);
        } catch (Throwable t) {
            return false;
        }
    }
}
