package com.omarchytv.home;

import org.json.JSONObject;

/**
 * v2.26 show / kiosk mode (opt-in, omarchytv.json "kiosk", OFF by default):
 *
 *   "kiosk": {"enabled": true, "mode": "app" | "page" | "slideshow",
 *             "app": "org.example.signage",            (mode app)
 *             "url": "https://signage.example.lan/",   (mode page, http/https only)
 *             "intervalSec": 10,                       (mode slideshow: the theme's wallpapers)
 *             "pinSalt": "random-text", "pinHash": "<sha256 hex of pinSalt + ':' + pin>"}
 *
 * Locks the TV to one app, one web page or a wallpaper slideshow until exited with the PIN (when set) or the key
 * combo Up Down Up Down. Pure logic.
 */
final class KioskMode {
    final boolean enabled;
    final String mode;
    final String app;
    final String url;
    final int intervalSec;
    final String pinSalt;
    final String pinHash;

    private KioskMode(boolean enabled, String mode, String app, String url, int intervalSec, String salt, String hash) {
        this.enabled = enabled;
        this.mode = mode;
        this.app = app;
        this.url = url;
        this.intervalSec = intervalSec;
        this.pinSalt = salt;
        this.pinHash = hash;
    }

    static KioskMode parse(JSONObject cfg) {
        JSONObject k = cfg == null ? null : cfg.optJSONObject("kiosk");
        if (k == null) return new KioskMode(false, "slideshow", "", "", 10, "", "");
        String mode = k.optString("mode", "slideshow");
        if (!"app".equals(mode) && !"page".equals(mode)) mode = "slideshow";
        String app = k.optString("app", "").trim();
        if (!app.matches("[A-Za-z][A-Za-z0-9_]*(\\.[A-Za-z0-9_]+)+")) app = "";
        String url = k.optString("url", "").trim();
        if (!(url.startsWith("https://") || url.startsWith("http://")) || url.length() > 2000) url = "";
        int iv = k.optInt("intervalSec", 10);
        if (iv < 3 || iv > 600) iv = 10;
        String hash = k.optString("pinHash", "").trim().toLowerCase();
        if (!hash.matches("[0-9a-f]{64}")) hash = "";
        boolean enabled = k.optBoolean("enabled", false);
        if ("app".equals(mode) && app.isEmpty()) enabled = false;
        if ("page".equals(mode) && url.isEmpty()) enabled = false;
        return new KioskMode(enabled, mode, app, url, iv, k.optString("pinSalt", ""), hash);
    }

    boolean hasPin() {
        return !pinHash.isEmpty();
    }

    boolean checkPin(String pin) {
        return hasPin() && pin != null && GuestProfile.sha256(pinSalt + ":" + pin).equals(pinHash);
    }
}
