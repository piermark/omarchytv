package com.omarchytv.home;

import android.app.Activity;
import android.graphics.Color;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;

import java.util.Calendar;

/**
 * Opt-in night dim: while enabled, a translucent black layer covers Home between "from" and "to" (default 22:00-07:00).
 * Off by default, so Home looks exactly as before unless the owner turns it on. omarchytv.json:
 * "nightDim": {"enabled": false, "from": "22:00", "to": "07:00"}.
 */
final class NightDim {
    private NightDim() {
    }

    static final int ALPHA = 0x59;   // about 35% black
    private static View overlay;

    /** Minutes since midnight for "HH:MM", or fallback when malformed. */
    static int minutes(String hhmm, int fallback) {
        if (hhmm == null) return fallback;
        String[] p = hhmm.trim().split(":");
        if (p.length != 2) return fallback;
        try {
            int h = Integer.parseInt(p[0]), m = Integer.parseInt(p[1]);
            if (h < 0 || h > 23 || m < 0 || m > 59) return fallback;
            return h * 60 + m;
        } catch (NumberFormatException e) {
            return fallback;
        }
    }

    /** True when minute-of-day now is inside [from, to); a window may cross midnight. Equal ends = never. */
    static boolean inWindow(int now, int from, int to) {
        if (from == to) return false;
        if (from < to) return now >= from && now < to;
        return now >= from || now < to;
    }

    static boolean active(boolean enabled, String from, String to, int nowMinutes) {
        if (!enabled) return false;
        return inWindow(nowMinutes, minutes(from, 22 * 60), minutes(to, 7 * 60));
    }

    static void apply(Activity a) {
        try {
            LauncherConfig cfg = LauncherConfig.get(a);
            Calendar c = Calendar.getInstance();
            boolean on = active(cfg.nightDim, cfg.nightDimFrom, cfg.nightDimTo, c.get(Calendar.HOUR_OF_DAY) * 60 + c.get(Calendar.MINUTE));
            ViewGroup root = a.findViewById(R.id.root);
            if (root == null) return;
            if (!on) {
                if (overlay != null && overlay.getParent() == root) root.removeView(overlay);
                overlay = null;
                return;
            }
            if (overlay == null || overlay.getParent() != root) {
                if (overlay != null && overlay.getParent() instanceof ViewGroup) ((ViewGroup) overlay.getParent()).removeView(overlay);
                overlay = new View(a);
                overlay.setBackgroundColor(Color.argb(ALPHA, 0, 0, 0));
                overlay.setFocusable(false);
                overlay.setClickable(false);
                overlay.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
                root.addView(overlay, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
            }
            overlay.bringToFront();
        } catch (RuntimeException ignored) {
            // a decoration: never break Home
        }
    }
}
