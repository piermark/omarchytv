package com.omarchytv.home;

import java.io.UnsupportedEncodingException;
import java.net.URLEncoder;
import java.util.Locale;

/**
 * Pure builders for QR payloads shown by {@link QrActivity}:
 * phone pairing, sharing an AI/custom theme, guest Wi-Fi (standard WIFI: format), and a GitHub issue link
 * with the app version prefilled. Never includes secrets, tokens or hostnames.
 */
final class QrPayloads {
    static final String GITHUB_ISSUES_NEW = "https://github.com/piermark/omarchytv/issues/new";

    private QrPayloads() {
    }

    /** Phone pairing URL (local web settings with pairing code, or public skill URL with LAN fragment). */
    static String phonePairUrl(String ip, int port, String code, String fallbackUrl) {
        if (ip != null && ip.matches("[0-9]{1,3}(\\.[0-9]{1,3}){3}") && port > 0 && port <= 65535
                && code != null && !code.trim().isEmpty()) {
            return "http://" + ip + ":" + port + "/settings/?code=" + enc(code.trim());
        }
        return SkillQr.thisTv(fallbackUrl == null || fallbackUrl.isEmpty() ? SkillQr.BASE : fallbackUrl, ip, port);
    }

    /** Compact shareable URI for the active (or AI-generated) theme palette. */
    static String themeShareUri(Theme t) {
        if (t == null) t = Theme.cur();
        return "omarchytv://theme?name=" + enc(t.name == null ? "custom" : t.name)
                + "&bg=" + hex(t.bg)
                + "&fg=" + hex(t.fg)
                + "&accent=" + hex(t.accent)
                + "&accent2=" + hex(t.accent2)
                + "&mode=" + (t.light ? "light" : "dark");
    }

    /** Standard WIFI: QR format (ZXing / Android / iOS camera compatible). */
    static String wifiQr(String ssid, String password, boolean hidden) {
        if (ssid == null || ssid.trim().isEmpty()) return "";
        String cleanSsid = escapeWifi(ssid.trim());
        String pass = password == null ? "" : password;
        StringBuilder sb = new StringBuilder("WIFI:");
        if (pass.isEmpty()) {
            sb.append("T:nopass;S:").append(cleanSsid).append(";");
        } else {
            sb.append("T:WPA;S:").append(cleanSsid).append(";P:").append(escapeWifi(pass)).append(";");
        }
        if (hidden) sb.append("H:true;");
        sb.append(";");
        return sb.toString();
    }

    /** GitHub new-issue URL with OmarchyTV version and Android API level prefilled (no personal data). */
    static String githubIssueUrl(String appVersion, String androidRelease, int sdk) {
        String ver = appVersion == null || appVersion.trim().isEmpty() ? "unknown" : appVersion.trim();
        String rel = androidRelease == null || androidRelease.trim().isEmpty() ? "?" : androidRelease.trim();
        String body = "OmarchyTV: v" + ver + "\nAndroid: " + rel + " (API " + sdk + ")\n\nSteps to reproduce:\n1. ";
        return GITHUB_ISSUES_NEW + "?body=" + enc(body);
    }

    static String escapeWifi(String s) {
        StringBuilder b = new StringBuilder(s.length());
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == '\\' || c == ';' || c == ',' || c == ':' || c == '"') b.append('\\');
            b.append(c);
        }
        return b.toString();
    }

    private static String hex(int argb) {
        return String.format(Locale.ROOT, "%06x", argb & 0xFFFFFF);
    }

    /** Prompts the user for guest Wi-Fi SSID and optional password, then displays a standard WIFI: QR. */
    static void showGuestWifiDialog(android.app.Activity act) {
        android.widget.LinearLayout box = new android.widget.LinearLayout(act);
        box.setOrientation(android.widget.LinearLayout.VERTICAL);
        int pad = Math.round(18 * act.getResources().getDisplayMetrics().density);
        box.setPadding(pad, pad, pad, pad);
        android.widget.EditText ssid = new android.widget.EditText(act);
        ssid.setHint(R.string.qr_guest_wifi_ssid);
        ssid.setSingleLine(true);
        android.widget.EditText pass = new android.widget.EditText(act);
        pass.setHint(R.string.qr_guest_wifi_pass);
        pass.setSingleLine(true);
        pass.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
        box.addView(ssid);
        box.addView(pass);
        android.app.AlertDialog dlg = new android.app.AlertDialog.Builder(act)
                .setTitle(R.string.qr_guest_wifi)
                .setView(box)
                .setPositiveButton(android.R.string.ok, (di, w) -> {
                    String s = ssid.getText().toString().trim();
                    if (s.isEmpty()) return;
                    String payload = wifiQr(s, pass.getText().toString(), false);
                    act.startActivity(QrActivity.intent(act,
                            act.getString(R.string.qr_guest_wifi) + " · " + s,
                            payload, act.getString(R.string.qr_guest_wifi_hint), false));
                })
                .setNegativeButton(android.R.string.cancel, null)
                .create();
        DialogInput.wire(pass, dlg);
        dlg.show();
    }

    private static String enc(String s) {
        try {
            return URLEncoder.encode(s, "UTF-8");
        } catch (UnsupportedEncodingException e) {
            return s;
        }
    }
}
