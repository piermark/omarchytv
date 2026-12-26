package com.omarchytv.home;

import android.content.Context;

import com.omarchytv.home.link.HomeWidgets;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Curated in-repo community widget gallery with pinned SHA-256 fingerprints.
 * Every pack's canonical JSON payload is verified against its pinned SHA-256 before installation; any mismatch
 * is refused.
 */
final class WidgetGallery {
    static final String ASSET = "widget_gallery.json";

    static final class Pack {
        final String id, name, author, license, description, sha256, payload;

        Pack(String id, String name, String author, String license, String description, String sha256, String payload) {
            this.id = id;
            this.name = name;
            this.author = author;
            this.license = license;
            this.description = description;
            this.sha256 = sha256 == null ? "" : sha256.trim().toLowerCase(Locale.ROOT);
            this.payload = payload == null ? "" : payload;
        }
    }

    private WidgetGallery() {
    }

    static String sha256Hex(byte[] bytes) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            byte[] dig = md.digest(bytes);
            StringBuilder sb = new StringBuilder(dig.length * 2);
            for (byte b : dig) sb.append(String.format(Locale.ROOT, "%02x", b & 0xFF));
            return sb.toString();
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("SHA-256 unavailable", e);
        }
    }

    /** Constant-time SHA-256 verification of a pack's payload against its pinned fingerprint. */
    static boolean verify(Pack pack) {
        if (pack == null || pack.sha256.length() != 64 || pack.payload.isEmpty()) return false;
        String actual = sha256Hex(pack.payload.getBytes(StandardCharsets.UTF_8));
        return MessageDigest.isEqual(
                actual.getBytes(StandardCharsets.US_ASCII),
                pack.sha256.getBytes(StandardCharsets.US_ASCII));
    }

    static List<Pack> parse(String json) throws JSONException {
        List<Pack> out = new ArrayList<>();
        JSONArray arr = new JSONObject(json).optJSONArray("packs");
        if (arr == null) return out;
        for (int i = 0; i < arr.length(); i++) {
            JSONObject o = arr.optJSONObject(i);
            if (o == null) continue;
            out.add(new Pack(
                    o.optString("id", ""),
                    o.optString("name", ""),
                    o.optString("author", ""),
                    o.optString("license", "MIT"),
                    o.optString("description", ""),
                    o.optString("sha256", ""),
                    o.optString("payload", "")));
        }
        return out;
    }

    static List<Pack> loadBundled(Context c) {
        try (InputStream in = c.getAssets().open(ASSET)) {
            ByteArrayOutputStream buf = new ByteArrayOutputStream();
            byte[] tmp = new byte[4096];
            int n;
            while ((n = in.read(tmp)) >= 0) buf.write(tmp, 0, n);
            return parse(buf.toString("UTF-8"));
        } catch (IOException | JSONException e) {
            return new ArrayList<>();
        }
    }

    /**
     * Verifies the pack's pinned SHA-256 fingerprint and installs its widget onto {@code page} in {@code root}.
     * Refuses any mismatch with {@link SecurityException} without modifying {@code root}.
     */
    static JSONObject install(JSONObject root, Pack pack, int page, long nowSec) throws HomeWidgets.Bad, JSONException {
        if (!verify(pack)) {
            throw new SecurityException("Widget pack SHA-256 mismatch: " + (pack == null ? "null" : pack.id));
        }
        JSONObject spec = new JSONObject(pack.payload);
        spec.put("page", Math.max(1, page));
        JSONArray all = root.optJSONArray("widgets");
        if (all == null) {
            all = new JSONArray();
            root.put("widgets", all);
        }
        return HomeWidgets.create(all, spec, "gallery", nowSec);
    }
}
