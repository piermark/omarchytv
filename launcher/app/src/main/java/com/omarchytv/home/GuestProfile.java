package com.omarchytv.home;

import org.json.JSONArray;
import org.json.JSONObject;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * v2.26 guest and kids profile (opt-in, omarchytv.json "guestProfile", OFF by default):
 *
 *   "guestProfile": {"enabled": true, "profile": "guest" | "kids",
 *                    "allowedApps": ["org.example.cartoons", "org.example.radio"],
 *                    "pinSalt": "random-text", "pinHash": "<sha256 hex of pinSalt + ':' + pin>"}
 *
 * While the profile is active the TV shows only the allowed apps, and Settings, the menu and PC features are not
 * reachable. Leaving needs the PIN when one is set (stored only as a salted SHA-256 hash), otherwise the key combo
 * Left Right Left Right. Pure logic.
 */
final class GuestProfile {
    final boolean enabled;
    final String profile;
    final List<String> allowedApps;
    final String pinSalt;
    final String pinHash;

    private GuestProfile(boolean enabled, String profile, List<String> allowed, String salt, String hash) {
        this.enabled = enabled;
        this.profile = profile;
        this.allowedApps = Collections.unmodifiableList(allowed);
        this.pinSalt = salt;
        this.pinHash = hash;
    }

    static GuestProfile parse(JSONObject cfg) {
        JSONObject g = cfg == null ? null : cfg.optJSONObject("guestProfile");
        if (g == null) return new GuestProfile(false, "guest", new ArrayList<>(), "", "");
        String p = g.optString("profile", "guest");
        if (!"kids".equals(p)) p = "guest";
        List<String> allowed = new ArrayList<>();
        JSONArray a = g.optJSONArray("allowedApps");
        if (a != null) {
            for (int i = 0; i < a.length() && allowed.size() < 40; i++) {
                String s = a.optString(i, "").trim();
                if (s.matches("[A-Za-z][A-Za-z0-9_]*(\\.[A-Za-z0-9_]+)+") && !allowed.contains(s)) allowed.add(s);
            }
        }
        String hash = g.optString("pinHash", "").trim().toLowerCase();
        if (!hash.matches("[0-9a-f]{64}")) hash = "";
        return new GuestProfile(g.optBoolean("enabled", false), p, allowed, g.optString("pinSalt", ""), hash);
    }

    boolean hasPin() {
        return !pinHash.isEmpty();
    }

    boolean checkPin(String pin) {
        if (!hasPin() || pin == null) return false;
        return constantEquals(sha256(pinSalt + ":" + pin), pinHash);
    }

    boolean allows(String pkg) {
        return pkg != null && allowedApps.contains(pkg);
    }

    /** Settings and menus are never reachable while a profile is active. */
    static boolean settingsAllowed(boolean profileActive) {
        return !profileActive;
    }

    String title() {
        return "kids".equals(profile) ? "KIDS" : "GUEST";
    }

    static String sha256(String s) {
        try {
            byte[] d = MessageDigest.getInstance("SHA-256").digest(s.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte b : d) sb.append(String.format("%02x", b));
            return sb.toString();
        } catch (NoSuchAlgorithmException e) {
            return "";
        }
    }

    private static boolean constantEquals(String a, String b) {
        if (a.length() != b.length()) return false;
        int r = 0;
        for (int i = 0; i < a.length(); i++) r |= a.charAt(i) ^ b.charAt(i);
        return r == 0;
    }
}
