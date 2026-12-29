package com.omarchytv.home;

import android.app.ActivityManager;
import android.content.Context;
import android.os.Build;

import com.omarchytv.home.link.HomeWidgets;
import com.omarchytv.home.link.NetPolicy;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * v2.27 Omarchy-style Photo & Video Slideshow storage, magic-byte validation, and source sync.
 * Plain Java where possible so all security and parsing rules are unit-tested on the JVM.
 */
public final class SlideshowStore {

    public static final int MAX_ITEMS = 200;
    public static final long MAX_PHOTO_BYTES = 25L * 1024 * 1024;
    public static final long MAX_VIDEO_BYTES = 150L * 1024 * 1024;
    public static final long MAX_TOTAL_BYTES = 500L * 1024 * 1024;
    public static final long MIN_FREE_BYTES = 200L * 1024 * 1024;
    public static final long WEAK_TV_RAM_BYTES = 2500L * 1024 * 1024;
    private static final int MAX_REMOTE_ITEMS = 60;
    private static final SecureRandom RNG = new SecureRandom();
    private static final Pattern LH3_URL = Pattern.compile("https://lh3\\.googleusercontent\\.com/(?:pw/|p/|a/)[A-Za-z0-9_\\-]{20,220}");

    private SlideshowStore() {
    }

    public enum MediaKind { PHOTO, VIDEO }

    public enum MediaType {
        JPEG("jpg", "image/jpeg", MediaKind.PHOTO),
        PNG("png", "image/png", MediaKind.PHOTO),
        WEBP("webp", "image/webp", MediaKind.PHOTO),
        HEIC("heic", "image/heic", MediaKind.PHOTO),
        MP4("mp4", "video/mp4", MediaKind.VIDEO),
        WEBM("webm", "video/webm", MediaKind.VIDEO);

        public final String ext, mime;
        public final MediaKind kind;

        MediaType(String ext, String mime, MediaKind kind) {
            this.ext = ext;
            this.mime = mime;
            this.kind = kind;
        }
    }

    public static final class MediaItem {
        public final File file;
        public final MediaType type;
        public final String source;
        public final String caption;

        public MediaItem(File file, MediaType type, String source, String caption) {
            this.file = file;
            this.type = type;
            this.source = source;
            this.caption = caption == null ? "" : caption;
        }
    }

    public static final class SaveResult {
        public final boolean ok;
        public final File file;
        public final MediaType type;
        public final String error;

        private SaveResult(boolean ok, File file, MediaType type, String error) {
            this.ok = ok;
            this.file = file;
            this.type = type;
            this.error = error;
        }

        static SaveResult ok(File f, MediaType t) { return new SaveResult(true, f, t, ""); }
        static SaveResult fail(String msg) { return new SaveResult(false, null, null, msg); }
    }

    /** True on TVs with < 2.5 GB RAM or low-RAM flag: enables slideshow light mode. */
    public static boolean isWeakTv(Context c) {
        try {
            if (c == null) return false;
            ActivityManager am = (ActivityManager) c.getSystemService(Context.ACTIVITY_SERVICE);
            if (am == null) return false;
            ActivityManager.MemoryInfo mi = new ActivityManager.MemoryInfo();
            am.getMemoryInfo(mi);
            return am.isLowRamDevice() || (mi.totalMem > 0 && mi.totalMem < WEAK_TV_RAM_BYTES);
        } catch (Throwable t) {
            return false;
        }
    }

    public static File storeDir(Context c) {
        File d = new File(c.getFilesDir(), "slideshow");
        if (!d.exists()) d.mkdirs();
        return d;
    }

    public static File cacheDir(Context c) {
        File d = new File(storeDir(c), "cache");
        if (!d.exists()) d.mkdirs();
        return d;
    }

    /** Strict content-based magic-byte detection. Never trusts file extensions or Content-Type headers. */
    public static MediaType detectMediaType(byte[] head, int len, int apiLevel) {
        if (head == null || len < 12) return null;
        // JPEG: FF D8 FF
        if ((head[0] & 0xFF) == 0xFF && (head[1] & 0xFF) == 0xD8 && (head[2] & 0xFF) == 0xFF) {
            return MediaType.JPEG;
        }
        // PNG: 89 50 4E 47 0D 0A 1A 0A
        if ((head[0] & 0xFF) == 0x89 && head[1] == 'P' && head[2] == 'N' && head[3] == 'G'
                && head[4] == 0x0D && head[5] == 0x0A && head[6] == 0x1A && head[7] == 0x0A) {
            return MediaType.PNG;
        }
        // WebP: RIFF....WEBP
        if (head[0] == 'R' && head[1] == 'I' && head[2] == 'F' && head[3] == 'F'
                && head[8] == 'W' && head[9] == 'E' && head[10] == 'B' && head[11] == 'P') {
            return MediaType.WEBP;
        }
        // WebM / Matroska EBML header: 1A 45 DF A3
        if ((head[0] & 0xFF) == 0x1A && (head[1] & 0xFF) == 0x45
                && (head[2] & 0xFF) == 0xDF && (head[3] & 0xFF) == 0xA3) {
            return MediaType.WEBM;
        }
        // ISO BMFF (ftyp at bytes 4..7): distinguish HEIC vs MP4
        if (head[4] == 'f' && head[5] == 't' && head[6] == 'y' && head[7] == 'p') {
            String brand = new String(head, 8, 4, StandardCharsets.US_ASCII);
            if ("heic".equals(brand) || "heix".equals(brand) || "hevc".equals(brand)
                    || "mif1".equals(brand) || "msf1".equals(brand)) {
                return apiLevel >= 28 ? MediaType.HEIC : null;
            }
            if ("isom".equals(brand) || "iso2".equals(brand) || "mp41".equals(brand)
                    || "mp42".equals(brand) || "avc1".equals(brand) || "M4V ".equals(brand)
                    || "qt  ".equals(brand) || "dash".equals(brand)) {
                return MediaType.MP4;
            }
        }
        return null;
    }

    /** True if bytes look like HEIC/HEIF specifically (to give a clear Android < 9 message). */
    public static boolean looksLikeHeic(byte[] head, int len) {
        if (head == null || len < 12) return false;
        if (head[4] != 'f' || head[5] != 't' || head[6] != 'y' || head[7] != 'p') return false;
        String brand = new String(head, 8, 4, StandardCharsets.US_ASCII);
        return "heic".equals(brand) || "heix".equals(brand) || "hevc".equals(brand)
                || "mif1".equals(brand) || "msf1".equals(brand);
    }

    public static MediaType detectFile(File f, int apiLevel) {
        if (f == null || !f.isFile() || !f.canRead() || f.length() < 12) return null;
        byte[] head = new byte[16];
        try (FileInputStream in = new FileInputStream(f)) {
            int n = in.read(head);
            return detectMediaType(head, n, apiLevel);
        } catch (IOException e) {
            return null;
        }
    }

    /** Validates and saves an uploaded photo or video into {@code dir} with a safe generated filename. */
    public static SaveResult saveUpload(File dir, byte[] data, int apiLevel, long usableSpace) {
        if (dir == null || data == null || data.length < 12) {
            return SaveResult.fail("Empty or invalid file");
        }
        MediaType type = detectMediaType(data, Math.min(data.length, 16), apiLevel);
        if (type == null) {
            if (looksLikeHeic(data, Math.min(data.length, 16)) && apiLevel < 28) {
                return SaveResult.fail("HEIC requires Android 9+; please convert to JPEG");
            }
            return SaveResult.fail("Unsupported file type (allowed: JPG, PNG, WebP, HEIC on Android 9+, MP4, WebM)");
        }
        long maxOne = type.kind == MediaKind.VIDEO ? MAX_VIDEO_BYTES : MAX_PHOTO_BYTES;
        if (data.length > maxOne) {
            return SaveResult.fail("File too large (max " + (maxOne / (1024 * 1024)) + " MB)");
        }
        if (!dir.exists() && !dir.mkdirs()) {
            return SaveResult.fail("Cannot create storage directory");
        }
        File[] existing = dir.listFiles(File::isFile);
        int count = existing != null ? existing.length : 0;
        if (count >= MAX_ITEMS) {
            return SaveResult.fail("Slideshow full (max " + MAX_ITEMS + " items)");
        }
        long total = 0;
        if (existing != null) for (File f : existing) total += f.length();
        if (total + data.length > MAX_TOTAL_BYTES) {
            return SaveResult.fail("Storage quota reached (max " + (MAX_TOTAL_BYTES / (1024 * 1024)) + " MB)");
        }
        if (usableSpace >= 0 && usableSpace - data.length < MIN_FREE_BYTES) {
            return SaveResult.fail("Low free space on TV (keep at least 200 MB free)");
        }
        byte[] rnd = new byte[6];
        RNG.nextBytes(rnd);
        StringBuilder hex = new StringBuilder();
        for (byte b : rnd) hex.append(String.format(Locale.ROOT, "%02x", b & 0xFF));
        String safeName = "media_" + System.currentTimeMillis() + "_" + hex + "." + type.ext;
        File out = new File(dir, safeName);
        try (FileOutputStream fos = new FileOutputStream(out)) {
            fos.write(data);
        } catch (IOException e) {
            out.delete();
            return SaveResult.fail("Write error");
        }
        return SaveResult.ok(out, type);
    }

    /** Collects validated media from app-private uploads, cache, and optional folder in the app's own storage. */
    public static List<MediaItem> listMedia(File storeDir, String folderPath, int apiLevel) {
        List<MediaItem> out = new ArrayList<>();
        addDir(out, storeDir, "upload", apiLevel);
        if (storeDir != null) addDir(out, new File(storeDir, "cache"), "cache", apiLevel);
        if (folderPath != null && !folderPath.trim().isEmpty()) {
            File f = new File(folderPath.trim());
            if (f.isDirectory() && f.canRead()) addDir(out, f, "folder", apiLevel);
        }
        Collections.sort(out, Comparator.comparing(m -> m.file.getName()));
        return out;
    }

    private static void addDir(List<MediaItem> out, File dir, String source, int apiLevel) {
        if (dir == null || !dir.isDirectory()) return;
        File[] files = dir.listFiles(File::isFile);
        if (files == null) return;
        Arrays.sort(files, Comparator.comparing(File::getName));
        for (File f : files) {
            if (out.size() >= MAX_ITEMS) break;
            MediaType t = detectFile(f, apiLevel);
            if (t != null) out.add(new MediaItem(f, t, source, ""));
        }
    }

    /**
     * Best-effort extraction of photo URLs from a Google Photos public shared-album HTML page.
     * Unofficial: returns an empty list gracefully if Google changes its markup.
     */
    public static List<String> extractSharedAlbumUrls(String html, boolean weakTv) {
        if (html == null || html.isEmpty()) return Collections.emptyList();
        Set<String> found = new LinkedHashSet<>();
        Matcher m = LH3_URL.matcher(html);
        String suffix = weakTv ? "=w1280-h720" : "=w1920-h1080";
        while (m.find() && found.size() < MAX_REMOTE_ITEMS) {
            String u = m.group();
            // Skip tiny avatar/icon paths
            if (u.contains("/a/")) continue;
            found.add(u + suffix);
        }
        return new ArrayList<>(found);
    }

    /** Syncs a LAN HTTP JSON manifest ({items: [{url, kind, caption}]}) into {@code cacheDir}. Never throws. */
    public static int syncLanManifest(File cacheDir, String manifestUrl, int apiLevel) {
        if (cacheDir == null || !HomeWidgets.lanUrl(manifestUrl)) return 0;
        if (!cacheDir.exists()) cacheDir.mkdirs();
        try {
            byte[] raw = httpGet(manifestUrl, 2 * 1024 * 1024);
            if (raw == null) return 0;
            JSONObject doc = new JSONObject(new String(raw, StandardCharsets.UTF_8));
            JSONArray items = doc.optJSONArray("items");
            if (items == null) return 0;
            int saved = 0;
            for (int i = 0; i < items.length() && i < MAX_REMOTE_ITEMS; i++) {
                JSONObject it = items.optJSONObject(i);
                if (it == null) continue;
                String u = it.optString("url", "").trim();
                if (!HomeWidgets.lanUrl(u)) continue;
                byte[] media = httpGet(u, (int) MAX_PHOTO_BYTES);
                if (media == null) continue;
                MediaType t = detectMediaType(media, Math.min(media.length, 16), apiLevel);
                if (t == null) continue;
                File target = new File(cacheDir, String.format(Locale.ROOT, "lan_%03d.%s", i, t.ext));
                try (FileOutputStream fos = new FileOutputStream(target)) {
                    fos.write(media);
                    saved++;
                }
            }
            return saved;
        } catch (Exception e) {
            return 0;
        }
    }

    /** Best-effort sync of a Google Photos public shared-album link into {@code cacheDir}. Never throws. */
    public static int syncSharedAlbum(File cacheDir, String sharedUrl, boolean weakTv, int apiLevel) {
        if (NetPolicy.offline || cacheDir == null || sharedUrl == null) return 0;
        if (!sharedUrl.startsWith("https://photos.app.goo.gl/") && !sharedUrl.startsWith("https://photos.google.com/share/")) {
            return 0;
        }
        if (!cacheDir.exists()) cacheDir.mkdirs();
        try {
            byte[] page = httpGet(sharedUrl, 4 * 1024 * 1024);
            if (page == null) return 0;
            List<String> urls = extractSharedAlbumUrls(new String(page, StandardCharsets.UTF_8), weakTv);
            int saved = 0;
            for (int i = 0; i < urls.size(); i++) {
                byte[] img = httpGet(urls.get(i), (int) MAX_PHOTO_BYTES);
                if (img == null) continue;
                MediaType t = detectMediaType(img, Math.min(img.length, 16), apiLevel);
                if (t == null || t.kind != MediaKind.PHOTO) continue;
                File target = new File(cacheDir, String.format(Locale.ROOT, "gphotos_%03d.%s", i, t.ext));
                try (FileOutputStream fos = new FileOutputStream(target)) {
                    fos.write(img);
                    saved++;
                }
            }
            return saved;
        } catch (Exception e) {
            return 0;
        }
    }

    private static byte[] httpGet(String urlStr, int maxBytes) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(urlStr).openConnection();
            c.setConnectTimeout(6000);
            c.setReadTimeout(12000);
            c.setInstanceFollowRedirects(true);
            c.setRequestProperty("User-Agent", "OmarchyTV-Slideshow/2.27");
            if (c.getResponseCode() != 200) return null;
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            try (InputStream in = c.getInputStream()) {
                int n;
                while ((n = in.read(buf)) > 0) {
                    out.write(buf, 0, n);
                    if (out.size() > maxBytes) return null;
                }
            }
            return out.toByteArray();
        } catch (Exception e) {
            return null;
        } finally {
            if (c != null) c.disconnect();
        }
    }

    public static int currentApi() {
        return Build.VERSION.SDK_INT;
    }
}
