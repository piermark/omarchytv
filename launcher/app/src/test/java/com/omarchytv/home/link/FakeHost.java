package com.omarchytv.home.link;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.net.InetAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;

/** A JVM stand-in for the launcher (MainActivity + LauncherConfig) behind {@link LinkServer.Host}. */
class FakeHost implements LinkServer.Host {
    final File dir, config;
    volatile String code = "123456";
    volatile boolean pairingOpen = true;
    volatile boolean allowLoopback = true;
    volatile boolean back;   // accessibility service "enabled"
    String fgPackage = "com.omarchytv.home", fgLabel = "OmarchyTV";
    boolean homeVisible = true, screensaver;
    final List<String> events = new ArrayList<>();
    final List<String> keys = new ArrayList<>();
    LinkServer server;
    int codes;
    volatile JSONObject theme;               // GET /v1/theme (null = sharing off)
    volatile LinkServer.Blob wallpaper;      // GET /v1/theme/wallpaper

    @Override
    public JSONObject sharedTheme() {
        return theme;
    }

    @Override
    public LinkServer.Blob sharedWallpaper() {
        return wallpaper;
    }

    volatile boolean notifyOn;
    final List<String> asked = new java.util.concurrent.CopyOnWriteArrayList<>();
    final List<String> details = new java.util.concurrent.CopyOnWriteArrayList<>();
    final List<String> levels = new java.util.concurrent.CopyOnWriteArrayList<>();

    @Override
    public String askUser(String id, String from, String question, List<String> choices, long deadlineMs, String detail) {
        details.add(detail);
        return askUser(id, from, question, choices, deadlineMs);
    }
    final List<String> pages = new java.util.concurrent.CopyOnWriteArrayList<>();

    @Override
    public String askUser(String id, String from, String question, List<String> choices, long deadlineMs) {
        if (!notifyOn) return "ask_off";
        asked.add(id + "|" + from + "|" + question + "|" + choices);
        return null;
    }

    @Override
    public String openPage(String url, String from) {
        if (!url.startsWith("http://192.168.")) return "not_lan_url";
        pages.add(url);
        return null;
    }

    @Override
    public String openPages(List<String> urls, String from) {
        if (urls.isEmpty()) return "not_lan_url";
        for (String u : urls) {
            String e = openPage(u, from);
            if (e != null) return e;
        }
        return null;
    }

    @Override
    public JSONObject diagnostics() {
        try {
            return new JSONObject().put("launcherVersion", "2.21.0").put("log", new JSONArray().put("12:00:00 hello"));
        } catch (org.json.JSONException e) {
            return null;
        }
    }

    @Override
    public byte[] sdk() {
        return "/* omarchytv.js */".getBytes(StandardCharsets.UTF_8);
    }
    final java.util.List<String> notes = new java.util.concurrent.CopyOnWriteArrayList<>();

    volatile boolean watching;   // an app is on screen: "info" waits
    final List<String> spoken = new java.util.concurrent.CopyOnWriteArrayList<>();

    @Override
    public void speak(String text) {
        spoken.add(text);
    }

    @Override
    public String notify(String from, String title, String text, String level) {
        if (!notifyOn) return null;
        notes.add(from + ": " + (title.isEmpty() ? "" : title + " · ") + text);
        levels.add(level);
        return watching && "info".equals(level) ? "deferred" : "shown";
    }

    FakeHost(File dir) {
        this.dir = dir;
        dir.mkdirs();
        config = new File(dir, "omarchytv.json");
    }

    String[][] apps = {{"com.netflix.ninja", "Netflix"}, {"com.amazon.amazonvideo.livingroom", "Prime Video"},
            {"com.google.android.youtube.tv", "YouTube"}, {"com.disney.disneyplus", "Disney+"}};

    // v2.22 #163 web settings
    volatile String webAsk;   // the id of the last approval shown on the "TV"
    volatile String haUrl = "", haToken = "";

    @Override public String approveWeb(String id, String device, String peer, boolean fromQr, List<String> choices, long deadlineMs) {
        webAsk = id;
        return null;
    }

    @Override public java.util.Map<String, List<String>> settingsChoices() {
        java.util.Map<String, List<String>> m = new java.util.HashMap<>();
        m.put("theme", java.util.Arrays.asList("last-horizon", "tokyo-night"));
        m.put("language", java.util.Arrays.asList("en", "it"));
        return m;
    }

    @Override public JSONObject haConfig() throws org.json.JSONException {
        return new JSONObject().put("url", haUrl).put("tokenSet", !haToken.isEmpty());
    }

    @Override public void haConfigure(String url, String token) {
        if (url != null) {
            if (token == null && !url.equals(haUrl)) haToken = "";
            haUrl = url;
        }
        if (token != null) haToken = token;
    }

    @Override public byte[] settingsAsset(String name) {
        return "index.html".equals(name) ? "<!doctype html><p>settings".getBytes(StandardCharsets.UTF_8) : null;
    }

    @Override public String tvName() { return "Harness BRAVIA"; }
    @Override public boolean pairingOpen() { return pairingOpen; }
    @Override public String pairingCode() { return code; }

    @Override public synchronized void newPairingCode() {
        codes++;
        code = String.format("%06d", new java.security.SecureRandom().nextInt(1_000_000));
    }

    @Override public boolean allowPeer(InetAddress peer) { return allowLoopback && peer.isLoopbackAddress(); }

    @Override public synchronized JSONObject status() {
        try {
            JSONArray caps = new JSONArray();
            for (String c : new String[]{"theme", "wallpaper", "widgets", "ai", "apps", "launch", "events", "key:home", "key:play_pause",
                    "key:play", "key:pause", "key:stop", "key:next", "key:previous", "key:rewind", "key:fast_forward",
                    "key:volume_up", "key:volume_down", "key:mute"}) caps.put(c);
            if (back) caps.put("key:back");
            if (v223) {   // the harness's "v223 on": an Android 13 TV with a tuner, a lights hub and WebRTC
                for (String c : new String[]{"key:up", "key:down", "key:left", "key:right", "key:select", "key:settings",
                        "key:notifications", "key:sleep_lock", "lights", "assistant:listen", "tv:channels", "tv:inputs", "media:camera-in"}) caps.put(c);
            }
            JSONObject link = readConfig().optJSONObject("link");
            if (link != null && link.optJSONArray("aiProviders") != null && link.optJSONArray("aiProviders").length() > 0) caps.put("ai-ask");
            return new JSONObject().put("tvId", server.store().tvId()).put("name", tvName()).put("protocol", 1).put("launcherVersion", "2.14.0")
                    .put("foreground", new JSONObject().put("package", fgPackage).put("label", fgLabel).put("source", "launcher"))
                    .put("homeVisible", homeVisible).put("screensaver", screensaver).put("screenOn", true)
                    .put("time", System.currentTimeMillis() / 1000).put("capabilities", caps);
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }

    @Override public JSONArray apps() {
        JSONArray a = new JSONArray();
        try {
            for (int i = 0; i < apps.length; i++) a.put(new JSONObject().put("package", apps[i][0]).put("label", apps[i][1]).put("dock", true));
        } catch (Exception ignored) {
        }
        return a;
    }

    @Override public boolean launch(String pkg) {
        for (String[] a : apps) {
            if (a[0].equals(pkg)) {
                synchronized (this) {
                    fgPackage = a[0];
                    fgLabel = a[1];
                    homeVisible = false;
                    screensaver = false;
                }
                server.broadcast("status", server.status());
                return true;
            }
        }
        return false;
    }

    @Override public int key(String key) {
        keys.add(key);
        if ("home".equals(key)) {
            synchronized (this) {
                fgPackage = "com.omarchytv.home";
                fgLabel = "OmarchyTV";
                homeVisible = true;
                screensaver = false;
            }
            server.broadcast("status", server.status());
            return 200;
        }
        if ("back".equals(key)) return back ? 200 : 409;
        if (key.matches("play_pause|play|pause|stop|next|previous|rewind|fast_forward|volume_up|volume_down|mute")) return 200;
        if (v223 && key.matches("up|down|left|right|select|settings|notifications|sleep_lock")) return 200;   // as OmarchyLink.key on Android 13
        return 409;
    }

    @Override
    public JSONObject config() {
        return readConfig();
    }

    synchronized JSONObject readConfig() {
        try {
            return config.exists() ? new JSONObject(new String(Files.readAllBytes(config.toPath()), StandardCharsets.UTF_8)) : new JSONObject();
        } catch (Exception e) {
            return new JSONObject();
        }
    }

    @Override public synchronized void editConfig(LinkServer.ConfigEdit edit) throws Exception {
        JSONObject j = readConfig();
        if (!j.has("version")) j.put("version", 1);
        edit.edit(j);
        File tmp = new File(dir, "omarchytv.json.tmp");
        Files.write(tmp.toPath(), j.toString(2).getBytes(StandardCharsets.UTF_8));
        if (!tmp.renameTo(config)) throw new java.io.IOException("rename");
    }

    @Override public File wallpaperDir() { return new File(dir, "link"); }

    @Override public int[] jpegSize(byte[] jpeg) {
        // SOFn marker scan (the Android side uses BitmapFactory bounds decoding instead)
        int i = 2;
        while (i + 9 < jpeg.length) {
            if ((jpeg[i] & 0xFF) != 0xFF) return null;
            int m = jpeg[i + 1] & 0xFF;
            int len = ((jpeg[i + 2] & 0xFF) << 8) | (jpeg[i + 3] & 0xFF);
            if (m >= 0xC0 && m <= 0xCF && m != 0xC4 && m != 0xC8 && m != 0xCC) {
                int h = ((jpeg[i + 5] & 0xFF) << 8) | (jpeg[i + 6] & 0xFF), w = ((jpeg[i + 7] & 0xFF) << 8) | (jpeg[i + 8] & 0xFF);
                return new int[]{w, h};
            }
            i += 2 + len;
        }
        return null;
    }

    @Override public void onPcsChanged(String pairedName) {
        try {
            JSONArray pcs = server.store().publicPcs();
            editConfig(j -> {
                JSONObject link = j.optJSONObject("link");
                if (link == null) j.put("link", link = new JSONObject());
                link.put("pcs", pcs);
            });
        } catch (Exception ignored) {
        }
        if (pairedName != null) log("paired " + pairedName);
    }

    @Override public synchronized void onEvent(String pcId, String type, JSONObject data) {
        events.add(type + " " + data);
        notifyAll();
        System.out.println("EVENT " + type + " " + data);
        System.out.flush();
    }

    @Override public void log(String message) {
        System.err.println("[link] " + message);
    }

    // ---- cast: what the launcher's player does, like omarchy-link's mock TV (_play): fetch, report, end
    volatile boolean castOn = true, castPlay = true;
    volatile int castLiveBytes = 4096;
    volatile List<String> castKinds = new ArrayList<>(Cast.KINDS);
    File castDir;   // set by the harness: <data>/internal/cast, like getCacheDir()/cast
    final List<String> controls = new ArrayList<>();

    @Override public List<String> castKinds() { return castOn ? castKinds : new ArrayList<>(); }

    @Override public File castDir() { return castOn ? (castDir != null ? castDir : new File(dir, "cast")) : null; }

    private synchronized void append(String name, JSONObject o) {
        try (java.io.FileWriter w = new java.io.FileWriter(new File(dir, name), true)) {
            w.write(o.toString() + "\n");
        } catch (java.io.IOException ignored) {
        }
    }

    @Override public String openCast(Cast c) {
        try {
            JSONObject o = new JSONObject().put("id", c.id).put("kind", c.kind).put("app", c.app);
            if (c.url != null) o.put("url", c.url);
            if (c.videoId != null) o.put("videoId", c.videoId);
            if (c.file != null) o.put("file", c.file.getName());
            if (c.text != null) o.put("text", c.text);
            if (c.mime != null) o.put("mime", c.mime);
            if (!c.title.isEmpty()) o.put("title", c.title);
            if (!c.from.isEmpty()) o.put("from", c.from);
            if (c.position > 0) o.put("position", c.position);
            if (c.live) o.put("live", true);
            append("casts.jsonl", o);
        } catch (Exception ignored) {
        }
        if (castPlay) new Thread(() -> play(c), "fake-player").start();
        return null;
    }

    private void play(Cast c) {
        try {
            Thread.sleep(200);
            server.castState(c.id, "playing", c.position, -1, null);
            if (c.url != null && c.url.startsWith("http://") && (c.kind.equals("video") || c.kind.equals("audio") || c.kind.equals("image"))) {
                java.net.HttpURLConnection h = (java.net.HttpURLConnection) new java.net.URL(c.url).openConnection();
                h.setConnectTimeout(10_000);
                h.setReadTimeout(10_000);
                if (!c.live) h.setRequestProperty("Range", "bytes=0-");
                java.io.ByteArrayOutputStream got = new java.io.ByteArrayOutputStream();
                try (java.io.InputStream in = h.getInputStream()) {
                    byte[] b = new byte[1024];
                    int n;
                    while ((!c.live || got.size() < castLiveBytes) && (n = in.read(b)) > 0) got.write(b, 0, n);
                } catch (java.io.IOException e) {
                    server.castState(c.id, "error", -1, -1, "cannot open media: " + e.getClass().getSimpleName());
                    return;
                } finally {
                    h.disconnect();
                }
                File f = new File(dir, "fetched");
                f.mkdirs();
                Files.write(new File(f, c.id).toPath(), got.toByteArray());
                if (c.live) {
                    server.castState(c.id, "stopped", -1, -1, null);
                    return;
                }
            }
            server.castState(c.id, "ended", 1.0, 1.0, null);
        } catch (Exception e) {
            server.castState(c.id, "error", -1, -1, String.valueOf(e.getMessage()));
        }
    }

    @Override public String castControl(String id, String action, double position) {
        try {
            JSONObject o = new JSONObject().put("action", action).put("id", id);
            if ("seek".equals(action)) o.put("position", position);
            append("controls.jsonl", o);
        } catch (Exception ignored) {
        }
        return null;
    }

    // v2.22 the studio
    final List<String> studio = new ArrayList<>();
    String sceneAsked;
    @Override public synchronized boolean showStudio(String what, String arg) { studio.add(what + ":" + arg); return true; }
    @Override public synchronized boolean askScene(String id, String from, String name, org.json.JSONArray steps, boolean save) { sceneAsked = id; return true; }

    // v2.23 lights, listen, channels, inputs
    org.json.JSONObject lights;
    boolean pushed, listened, tif;
    final java.util.List<String> tuned = new java.util.ArrayList<>();
    @Override public synchronized org.json.JSONObject lights() { return lights; }
    @Override public synchronized boolean lightsPush() { if (lights == null) return false; pushed = true; return true; }
    @Override public synchronized boolean listen() { listened = true; return true; }
    @Override public synchronized org.json.JSONArray tvChannels() {
        if (!tif) return null;
        try {
            return new org.json.JSONArray().put(new org.json.JSONObject().put("id", 11).put("number", "1").put("name", "Demo One").put("input", "tuner.local"));
        } catch (org.json.JSONException e) {
            return null;
        }
    }
    @Override public synchronized int tvChannel(org.json.JSONObject b) {
        if (!tif) return 409;
        if (b.has("id") && b.optLong("id") != 11) return 404;
        tuned.add(b.toString());
        return 200;
    }
    @Override public synchronized org.json.JSONArray tvInputs() {
        if (!tif) return null;
        try {
            return new org.json.JSONArray().put(new org.json.JSONObject().put("id", "hdmi1").put("label", "HDMI 1").put("type", "hdmi").put("passthrough", true))
                    .put(new org.json.JSONObject().put("id", "tuner").put("label", "TV").put("type", "tuner").put("passthrough", false));
        } catch (org.json.JSONException e) {
            return null;
        }
    }
    @Override public synchronized int tvInput(String id) { return !tif ? 409 : "hdmi1".equals(id) ? 200 : "tuner".equals(id) ? 409 : 404; }

    // v2.23 the PC's camera
    volatile boolean v223;
    boolean rtc;
    String rang;
    @Override public synchronized boolean rtcRing(String callId) { if (!rtc) return false; rang = callId; return true; }
}
