package com.omarchytv.home;

import android.content.Context;
import android.graphics.Color;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;

/**
 * Launcher settings, read from an optional local JSON file that overrides res/values/config.xml.
 * File: <external files dir>/omarchytv.json, i.e. /sdcard/Android/data/com.omarchytv.home/files/omarchytv.json
 * (writable over adb without root; a future LAN companion such as "Omarchy Link" writes the same file).
 * The home screen re-reads it on every resume when its modification time changed. Schema: see PLUGINS.md.
 */
final class LauncherConfig {

    static final String FILE_NAME = "omarchytv.json";

    final List<String> dock;
    /** Saved order of the non-dock apps (package names), written by move mode. */
    final List<String> order;
    final List<String> hidden;
    /** "auto" (follow the TV) or one of {@link #LANGUAGES}. */
    final String language;
    /** Info panes shown top right: "clock", "sysinfo", "weather". */
    final List<String> panes;
    final double weatherLat, weatherLon;
    /** AI usage pushed by the PC plugin (omarchytv.json "ai"); the TV never holds API keys. */
    final List<AiEntry> ai;
    /** Omarchy-style web apps (omarchytv.json "webapps"); default: X. */
    final List<WebApp> webapps;
    /** "assistant" (default: the mic / Search key stays with Google Assistant) or "launcher" (opens > search on Home). */
    final String voiceKey;
    /** Remote key bindings (omarchytv.json "keys"), keyed by Android keycode; see {@link #keyBindings}. */
    final java.util.Map<Integer, KeyBinding[]> keys;
    /**
     * Fire OS partner buttons (omarchytv.json "fireButtons"), keyed by the package the button opens, or "store" for
     * a button whose app is not installed (it opens the App Store page). Fire OS handles these buttons before any
     * accessibility service, so HomeOverride's log watch opens the binding right after (see fireButtonTarget).
     */
    final java.util.Map<String, KeyBinding> fireButtons;

    /** What one press type of a remote key does: type is "app" (package), "intent" (URI string) or "action" (id). */
    static final class KeyBinding {
        static final String APP = "app", INTENT = "intent", ACTION = "action";
        final String type, value;

        KeyBinding(String type, String value) {
            this.type = type;
            this.value = value;
        }
    }

    /** Press types, in the order of the KeyBinding arrays: 1, 2, 3 quick presses, then a long press. */
    static final String[] KEY_PRESSES = {"single", "double", "triple", "long"};
    static final int LONG_PRESS = 3;
    /** OmarchyTV actions a key can run (see MainActivity.runKeyAction). */
    static final String[] KEY_ACTIONS = {"walker", "voice", "home", "ask", "menu", "screensaver", "next-theme",
            "cinemarchy", "radio", "arcade", "grokbot", "terminal", "office",   // v2.15 (#91): the Grok Bot companion, e.g. for Philips TVs whose Blue key opens the manual
            "workspace-1", "workspace-2", "workspace-3", "workspace-4", "workspace-5"};

    /** Maps a key name without the KEYCODE_ prefix to an Android keycode; 0 or less = unknown. */
    interface KeyNames {
        int code(String name);
    }

    /**
     * Parses omarchytv.json "keys": {"BUTTON_12": {"single": {"app": "pkg"}, "double": {"action": "walker"}, ...}}.
     * Unknown key names, bindings that are not exactly one of app / intent / action, and unknown action ids are
     * dropped; a key with nothing left is not in the result (so the system keeps handling it).
     */
    static java.util.Map<Integer, KeyBinding[]> keyBindings(JSONObject keys, KeyNames names) {
        java.util.Map<Integer, KeyBinding[]> out = new java.util.LinkedHashMap<>();
        if (keys == null) return out;
        for (java.util.Iterator<String> it = keys.keys(); it.hasNext(); ) {
            String name = it.next();
            JSONObject presses = keys.optJSONObject(name);
            int code = names.code(name.trim());
            if (presses == null || code <= 0) continue;
            KeyBinding[] b = out.containsKey(code) ? out.get(code) : new KeyBinding[KEY_PRESSES.length];
            boolean any = false;
            for (int i = 0; i < KEY_PRESSES.length; i++) {
                KeyBinding kb = keyBinding(presses.optJSONObject(KEY_PRESSES[i]));
                if (kb != null) b[i] = kb;
                any |= b[i] != null;
            }
            if (any) out.put(code, b);
        }
        return out;
    }

    /** Parses "fireButtons": {"com.amazon.bueller.music": {"app": "pkg"}, "store": {...}}; invalid bindings dropped. */
    static java.util.Map<String, KeyBinding> fireButtonBindings(JSONObject o) {
        java.util.Map<String, KeyBinding> out = new java.util.HashMap<>();
        if (o == null) return out;
        for (java.util.Iterator<String> it = o.keys(); it.hasNext(); ) {
            String target = it.next();
            KeyBinding kb = keyBinding(o.optJSONObject(target));
            if (kb != null && !target.trim().isEmpty()) out.put(target.trim(), kb);
        }
        return out;
    }

    private static KeyBinding keyBinding(JSONObject o) {
        if (o == null) return null;
        KeyBinding found = null;
        for (String type : new String[]{KeyBinding.APP, KeyBinding.INTENT, KeyBinding.ACTION}) {
            if (!o.has(type)) continue;
            if (found != null) return null;   // two kinds at once: ambiguous
            Object v = o.opt(type);
            String s = v instanceof String ? ((String) v).trim() : "";
            boolean ok = !s.isEmpty() && (!type.equals(KeyBinding.INTENT) || s.startsWith("intent:"))
                    && (!type.equals(KeyBinding.ACTION) || Arrays.asList(KEY_ACTIONS).contains(s));
            if (!ok) return null;
            found = new KeyBinding(type, s);
        }
        return found;
    }

    /** True if some press count above {@code count} (1..3) has a binding, i.e. it is worth waiting for another press. */
    static boolean keyWaitsForMore(KeyBinding[] b, int count) {
        for (int c = count + 1; c <= 3; c++) if (b[c - 1] != null) return true;
        return false;
    }

    /** The binding to run for {@code count} quick presses (1..3): that one, else the highest bound count below it. */
    static KeyBinding keyPressBinding(KeyBinding[] b, int count) {
        for (int c = Math.min(count, 3); c >= 1; c--) if (b[c - 1] != null) return b[c - 1];
        return null;
    }

    /** v2.21 agent pages (omarchytv.json "agentPages"): LAN / tailnet pages an agent published as Home tiles. */
    final List<AgentPage> agentPages;

    static final class AgentPage {
        final String id, name, url, icon, by;
        final int badge;

        AgentPage(String id, String name, String url, String icon, int badge, String by) {
            this.id = id;
            this.name = name;
            this.url = url;
            this.icon = icon;
            this.badge = badge;
            this.by = by;
        }

        /** The tile's label: the name, and the badge when there is one ("Dubai flats · 3"). */
        String label() {
            return badge > 0 ? name + " · " + (badge > 99 ? "99+" : String.valueOf(badge)) : name;
        }
    }

    static List<AgentPage> parsePages(JSONObject j) {
        List<AgentPage> out = new ArrayList<>();
        JSONArray a = j != null ? j.optJSONArray("agentPages") : null;
        java.util.Set<String> ids = new java.util.HashSet<>();
        for (int i = 0; a != null && i < a.length() && out.size() < com.omarchytv.home.link.HomePages.MAX_AGENT_PAGES; i++) {
            JSONObject o = a.optJSONObject(i);
            if (o == null) continue;
            String id = o.optString("id"), name = o.optString("name").trim(), url = o.optString("url").trim();
            if (!id.matches("[a-z0-9][a-z0-9-]{0,39}") || name.isEmpty() || !url.startsWith("http://") || !ids.add(id)) continue;
            out.add(new AgentPage(id, name, url, o.optString("icon", ""), Math.max(0, o.optInt("badge", 0)), o.optString("by", "")));
        }
        return out;
    }

    static final class WebApp {
        final String id, name, url, icon, ua;

        WebApp(String id, String name, String url, String icon, String ua) {
            this.id = id;
            this.name = name;
            this.url = url;
            this.icon = icon;
            this.ua = ua;
        }
    }

    /** Built-in AI & Grok Bot WebApps (like Omarchy desktop webapps, zero API cost, persistent login in :web). */
    /** v2.14 the X app: x.com with the remote mapped to X's shortcuts (XKeys). */
    static final WebApp X_WEBAPP = new WebApp("x", "X", "https://x.com/home", "X", "desktop");

    static final WebApp[] BUILTIN_AI_WEBAPPS = new WebApp[]{
            new WebApp("grok-bot", "Grok Bot", "https://grok.com", "G", "desktop"),
            new WebApp("grok", "Grok (X)", "https://x.com/i/grok", "X", "desktop"),
            new WebApp("chatgpt", "ChatGPT", "https://chatgpt.com", "C", "desktop"),
            new WebApp("claude", "Claude", "https://claude.ai", "A", "desktop"),
            new WebApp("hermes", "Hermes", "https://hermes.nousresearch.com", "H", "desktop"),
    };

    static WebApp findBuiltinAiWebApp(String idOrName) {
        if (idOrName == null) return null;
        String k = idOrName.trim().toLowerCase(java.util.Locale.ROOT);
        if (k.startsWith("web:")) k = k.substring(4);
        for (WebApp w : BUILTIN_AI_WEBAPPS) {
            if (w.id.equalsIgnoreCase(k) || w.name.equalsIgnoreCase(k)) return w;
        }
        return null;
    }

    /** Ensures a WebApp exists in {@code root.webapps} and optionally pins {@code web:<id>} in {@code root.dock}. */
    static void ensureWebApp(JSONObject root, WebApp w, boolean pinToDock) throws Exception {
        JSONArray wa = root.optJSONArray("webapps");
        if (wa == null) {
            wa = new JSONArray();
            wa.put(new JSONObject().put("id", "x").put("name", "X").put("url", "https://x.com").put("ua", "mobile"));
            root.put("webapps", wa);
        }
        boolean found = false;
        for (int i = 0; i < wa.length(); i++) {
            JSONObject o = wa.optJSONObject(i);
            if (o != null && w.id.equals(slug(o.optString("id", o.optString("name"))))) {
                found = true;
                break;
            }
        }
        if (!found) {
            JSONObject o = new JSONObject().put("id", w.id).put("name", w.name).put("url", w.url).put("ua", w.ua);
            if (w.icon != null && !w.icon.isEmpty()) o.put("icon", w.icon);
            wa.put(o);
        }
        if (pinToDock) {
            JSONArray dock = root.optJSONArray("dock");
            if (dock == null) {
                dock = new JSONArray();
                root.put("dock", dock);
            }
            String key = "web:" + w.id;
            boolean inDock = false;
            for (int i = 0; i < dock.length(); i++) {
                if (key.equals(dock.optString(i))) {
                    inDock = true;
                    break;
                }
            }
            if (!inDock) dock.put(key);
        }
    }

    static String slug(String s) {
        String out = s.toLowerCase(java.util.Locale.ROOT).replaceAll("[^a-z0-9]+", "-").replaceAll("(^-|-$)", "");
        return out.isEmpty() ? "app" : out;
    }

    /** "> ask" assistant: providers announced by the PC (link.aiProviders), chosen provider, TTS, optional colour key. */
    final List<Provider> aiProviders;
    final String assistantProvider, askKey;
    final boolean assistantTts;

    static final class Provider {
        final String id, name;
        /** v2.20 GrokBot Office tag (claude, chatgpt, grok, ...); "" from an older PC plugin. */
        final String family;

        Provider(String id, String name) {
            this(id, name, "");
        }

        Provider(String id, String name, String family) {
            this.id = id;
            this.name = name;
            this.family = family == null ? "" : family;
        }
    }

    /** A pane pushed by the PC (PUT /v1/widgets → link.panes). Text only. */
    static final class PcPane {
        final String id, title;
        final int ttl;
        final List<String[]> lines;
        /** Optional per-pane timestamp (unix seconds, link.panes[].at); 0 = use link.widgetsAt. */
        final long at;

        PcPane(String id, String title, int ttl, List<String[]> lines) {
            this(id, title, ttl, lines, 0L);
        }

        PcPane(String id, String title, int ttl, List<String[]> lines, long at) {
            this.id = id;
            this.title = title;
            this.ttl = ttl;
            this.lines = lines;
            this.at = at;
        }
    }

    /** A shortcut pushed by the PC (link.shortcuts): type app | view | pc. */
    /** A pushed shortcut {id, label, action: {type: app|view|pc, package?, uri?, command?}}, or null. */
    static Shortcut shortcutOf(JSONObject o) {
        JSONObject a = o != null ? o.optJSONObject("action") : null;
        if (a == null) return null;
        String type = a.optString("type");
        if (!type.equals("app") && !type.equals("view") && !type.equals("pc")) return null;
        return new Shortcut(o.optString("id"), o.optString("label", o.optString("id")), type,
                a.optString("package", ""), a.optString("uri", ""), a.optString("command", ""));
    }

    static final class Shortcut {
        final String id, label, type, pkg, uri, command;

        Shortcut(String id, String label, String type, String pkg, String uri, String command) {
            this.id = id;
            this.label = label;
            this.type = type;
            this.pkg = pkg;
            this.uri = uri;
            this.command = command;
        }
    }

    final List<PcPane> pcPanes;
    final List<Shortcut> shortcuts;
    /** Unix seconds of the last PUT /v1/widgets (link.widgetsAt), 0 if unknown. */
    final long widgetsAt;
    /** omarchytv.json "pcWidgets": {"panes": true, "shortcuts": true, "overflow": "row2"|"skip", "hidden": [ids]}. */
    final boolean pcPanesOn, shortcutsOn;
    final String paneOverflow;
    final List<String> hiddenPcPanes;

    /** Omarchy Link server on/off (omarchytv.json "link": {"enabled": false}); default on. */
    final boolean linkEnabled;
    /** v2.21: GET /v1/theme answers apps on the network ("link": {"shareTheme": false} turns it off); default on. */
    final boolean shareTheme;
    /** v2.21: Tailscale peers (100.64.0.0/10, fd7a:115c:a1e0::/48) may use Omarchy Link, casts and panes; default off. */
    final boolean tailscale;
    /** v2.24: Link also accepts peers from these private networks (a WireGuard tunnel home); off by default. */
    final boolean wireguard;
    final List<String> wireguardNets;
    /** v2.24 offline mode: OmarchyTV itself reaches nothing outside the house (link/NetPolicy). Off by default. */
    final boolean offline;
    /** v2.24 the New Year countdown at 23:59 on 31 December (NewYear); off by default. */
    final boolean newYear;
    /** v2.24 Wrapped: keep this year's own counters on the TV (link/WrappedStats); on by default, Settings turns it off. */
    final boolean wrapped;
    /** v2.21: tones with warn / alert notifications and spoken ones ("link": {"notifySound": false} silences both). */
    final boolean notifySound;
    /** v2.21: the keep-alive service after boot ("link": {"keepAlive": "auto" | true | false}): "auto" keeps it
     *  only on TVs with more than 2.5 GB of RAM, so a 1-2 GB TV keeps no resident process. */
    final String keepAlive;
    /** AI pane when no PC is connected and the data is old: "stale" (dim, "pc offline · 3h ago") or "hide". */
    final String aiOffline;
    /** Unix seconds of the last PUT /v1/ai (omarchytv.json "aiAt"), 0 if never. */
    final long aiAt;
    /** Everything except the keys the Link service rewrites often; equal = no rebuild needed. */
    final String restSig;
    /** Everything the panes/menus show from the PC except the agent list (which updates in place). */
    final String dataSig;
    /** Unix seconds of the last PUT /v1/agents (link.agentsAt), 0 = this TV never saw the agent monitor. */
    final long agentsAt;
    /** Opt-in (default off): a short Home toast when an agent finishes, fails or starts needing input. Top-level "agentNotice". */
    final boolean agentNotice;

    /** "> tv" section with the single Live TV tile (omarchytv.json "tv": {"enabled": true}). */
    final boolean tvEnabled;
    /** #204: TvInputInfo id the "> tv" tile opens; "" (default) = Live TV as before. omarchytv.json "tv": {"input": "..."}. */
    final String tvInput;

    /** Workspace names for "workspaces": {"order"}, index + 1 = the workspace (1 home · 2 tv · 3 apps · 4 pc · 5 system). */
    static final String[] WORKSPACE_IDS = {"home", "tv", "apps", "pc", "system"};

    /**
     * Workspaces in bar order (omarchytv.json "workspaces": {"order": ["home", "apps", "pc", "system"]}): the bar
     * numbers them 1..n by position, the 1-5 keys and CH+/CH− follow it, and the ones left out are hidden.
     * Default all five in their usual order; home is always kept (put first when missing).
     */
    final List<Integer> workspaceOrder;

    /** The bar shows workspace names instead of numbers ("workspaces": {"labels": "names"}; default "numbers"). */
    final boolean workspaceNamesInBar;

    /** Renamed workspaces ("workspaces": {"names": {"pc": "cachy"}}), by workspace number; the rest use their id. */
    private final java.util.Map<Integer, String> workspaceNames;

    /** omarchytv.json "barWeather": true puts icon + temperature in the bar, left of the status icons (default off). */
    final boolean barWeather;

    /**
     * Panes the TV fetches itself (omarchytv.json "remotePanes": {"url": "https://…", "refreshSec": 300}): same
     * body as PUT /v1/widgets, panes only. http:// only to a literal LAN address ({@link RemotePanes#urlAllowed}).
     * Empty url (default) = off. See {@link RemotePanes}.
     */
    final String remotePanesUrl;
    final int remotePanesRefreshSec;

    /**
     * AI-pane sources the PC can mirror (omarchytv.json "aiSources", pushed with PUT /v1/ai). Present only when
     * the PC accepts the "ai_sources" event; the TV then shows one switch per source. Ids are whatever the PC sends.
     */
    final List<AiSource> aiSources;

    static final class AiSource {
        final String id, name;
        final boolean enabled, available;

        AiSource(String id, String name, boolean enabled, boolean available) {
            this.id = id;
            this.name = name;
            this.enabled = enabled;
            this.available = available;
        }
    }

    private static double num(JSONObject o, String key, double fallback) {
        if (!o.has(key)) return fallback;
        if (o.isNull(key)) return Double.NaN;
        return o.optDouble(key, Double.NaN);
    }

    static final class AiEntry {
        final String name, unit;
        final double used, limit;
        /** Epoch ms, or 0 when missing. */
        final long resetsAt, updatedAt;

        AiEntry(String name, double used, double limit, String unit, long resetsAt, long updatedAt) {
            this.name = name;
            this.used = used;
            this.limit = limit;
            this.unit = unit;
            this.resetsAt = resetsAt;
            this.updatedAt = updatedAt;
        }

        /** PC's own one-line text (mirrored bar widgets), or "". */
        String detail = "";
        /** 0..1 left, from the PC; NaN when not sent. */
        double percentRemaining = Double.NaN;

        /** "used" is JSON null / missing: show "?" (never 0). */
        boolean usedUnknown() {
            return Double.isNaN(used);
        }

        /** 0..1, -1 when there is no limit to compare with, or -2 when a number is unknown ("?"). */
        double fraction() {
            if (!Double.isNaN(percentRemaining)) return Math.max(0, Math.min(1, 1 - percentRemaining));
            if (Double.isNaN(used)) return -2;
            if ("%".equals(unit)) return Double.isNaN(limit) ? Math.max(0, Math.min(1, used / 100)) : Math.max(0, Math.min(1, used / (limit > 0 ? limit : 100)));
            if (Double.isNaN(limit)) return -2;
            return limit > 0 ? Math.max(0, Math.min(1, used / limit)) : -1;
        }
    }

    /** ISO-8601 with Z or +hh:mm offset, optional fraction, for API 24-25 (no java.time). 0 if unparseable. */
    static long isoCompat(String s) {
        try {
            String t = s.trim();
            int ms = 0;
            int dot = t.indexOf('.', 19);
            if (dot > 0) {
                int end = dot + 1;
                while (end < t.length() && Character.isDigit(t.charAt(end))) end++;
                ms = Integer.parseInt((t.substring(dot + 1, end) + "000").substring(0, 3));
                t = t.substring(0, dot) + t.substring(end);
            }
            java.text.SimpleDateFormat f = new java.text.SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX", java.util.Locale.US);
            java.util.Date d = f.parse(t);
            return d == null ? 0L : d.getTime() + ms;
        } catch (Exception e) {
            return 0L;
        }
    }

    /** Epoch seconds, epoch ms, or an ISO-8601 string ("2026-10-19T00:10:00Z", with offset too). 0 if unknown. */
    static long parseTime(Object o) {
        try {
            if (o instanceof Number) {
                long v = ((Number) o).longValue();
                return v < 100_000_000_000L ? v * 1000L : v;
            }
            if (o instanceof String && !((String) o).isEmpty()) {
                String s = ((String) o).trim();
                if (s.matches("\\d+")) return parseTime(Long.parseLong(s));
                if (android.os.Build.VERSION.SDK_INT >= 26) return java.time.OffsetDateTime.parse(s).toInstant().toEpochMilli();
                return isoCompat(s);   // java.time is missing on Android 7.x (minSdk 24, issue #56)
            }
        } catch (Exception ignored) {
        }
        return 0L;
    }
    final String weatherPlace;
    /** "tempUnit": "C" (default) or "F"; Open-Meteo answers stay in °C, converted only for display. */
    final boolean tempF;
    final String wallpaper;          // "omarchy", "procedural", or an absolute image path
    /** Opt-in PC active wallpaper sync (default false: use bundled MIT theme wallpaper / Liftoff Sunset fallback). */
    final boolean syncPcWallpaper;
    /** v2.14 reverse theme sync (default false): a theme picked on the TV also switches the paired PC. */
    final boolean themeToPc;
    /** v2.14 plugins: Retro CRT ("off" | "light" | "strong") and Omastorm (radar from the PC), both off by default. */
    final String pluginRetroCrt;
    final boolean pluginOmastorm;
    /** v2.14 Living screensaver (default off): weather, GitHub, PC notifications (livingNotes, default off) and X
     *  (livingX "off" | "notify" | "api") in ASCII boxes next to the screensaver art. */
    final boolean living, livingNotes, livingGithub, livingRadar;
    final String livingX;
    /** v2.14 "TV and PC power together" (default false): TV on wakes the PC (Wake-on-LAN), TV off suspends it. */
    final boolean pcPower;
    /** The paired PC's MAC / subnet broadcast for Wake-on-LAN, from omarchy-link's "pc_wol" ("" until it sent them). */
    final String pcMac, pcBroadcast;
    /** v2.13: play animated MP4 intro (e.g. cumulus, last-horizon) before settling on still wallpaper. */
    final boolean wallpaperIntro;
    /** v2.14 "Always-animated wallpaper" (default false): loop the theme's animated wallpaper while Home is on screen
     *  instead of playing it once and settling on the still. Video, Cinemarchy and the screensaver pause it (onPause). */
    final boolean wallpaperLoop;
    /** Opt-in Omarchy 4.6-style moving wallpaper (default false): the current still's loop plays in its place while Home is on screen. */
    final boolean themeLoops;
    /** Light mode for 1 GB TVs, on by default and automatic: "lightMode" (absent = true; only an explicit false turns it off). */
    final boolean lightMode;
    /** v2.26 opt-in fast Omarchy-style boot animation (<2 s, skipped in light mode / weak TVs). */
    final boolean fastBootAnim;
    /** v2.26 opt-in blurred wallpaper behind tiled panels (blurred once on theme change; off in light mode). */
    final boolean blurPanels;
    /** v2.26 opt-in: the TV remote can control the PC (toggle Up Up Down; keys go to the PC allowlist). */
    final boolean pcRemote;
    /** Opt-in OLED panel protection (default false): periodic pixel shift + earlier screensaver. */
    final boolean oledPanel;
    /** Opt-in "On air" banner when paired PC mic/webcam is active (default false). */
    final boolean onAir;
    /** Opt-in red Hue light while "On air" is active (default false). */
    final boolean onAirHue;
    /** v2.14 boot screen (BootScreenView): "boot" (default, once per TV boot), "wake" (also when the screen turns on), "off". */
    final String bootScreen;
    /** v2.14 boot screen scanlines and text glow (default true). */
    final boolean bootFx;
    /** v2.14 boot screen sound (default true) and OmaFire wallpaper sound (default false). */
    final boolean bootSound, omafireSound;
    /** v2.14 OmarchyTV Arcade: sound effects (default true) and RICE WARS re-theming the Omarchy PC (default false). */
    final boolean arcadeSound, arcadePcTheme;
    /** v2.14 QR code of OmarchyTV: "off", "live" (default: small, in the Live screensaver), "boot" (boot screen too). */
    final String shareQr;
    /** v2.13: rotate among animated themes on Home resume/boot (default true; locked false on manual pick). */
    final boolean randomTheme;
    /** v2.13: rotate among animated wallpapers/intros on Home resume/boot (default true; locked false on manual pick). */
    final boolean randomWallpaper;
    /** v2.13 Plugins Engine: SpaceX TV (com.sighmon.spacex-tv) & Agent Desktop (io.github.tcballard.grokbot-desktop). */
    final boolean pluginSpacexTv;
    /** v2.22 #163 the web settings page on :47800/settings/ (link.webSettings). */
    final boolean webSettings;
    /** v2.22 #162 the Radio plugin (plugins.radio, off unless turned on) and its play / pause key (radio.key). */
    final boolean pluginRadio;
    final String radioKey;
    final boolean pluginGrokbot;
    final String grokbotMessage;
    /** Experimental: the bot @tcballard's Agent Desktop companion shows on the PC, pushed by omarchy-link
     *  ("" = not mirrored). Shape/colour names from his bots.json; fill 0 = use the theme accent. */
    final String grokbotBotName, grokbotBotShape, grokbotBotMode, grokbotBotVersion;
    final int grokbotBotFill;
    /** v2.13 floating Grok Bot companion on the home screen: on/off, corner, extra offset (dp). */
    final boolean companionOverlay;
    final String companionCorner;
    final int companionOffsetX, companionOffsetY;
    /** v2.14 companion look, as on webOS/Tizen: shape / colour ("" follows the PC bot; else one of Tom Ballard's
     *  14 shapes / 11 colours), size (small, medium, large), name badge, animation (bob, blink, look around,
     *  sleep), and agent ("grokbot" = the PC companion when linked, "ask" = OmarchyTV's Ask). */
    final String companionShape, companionColor, companionSize, companionAgent;
    final boolean companionBadge, companionAnim;
    static final String[] ANIMATED_THEMES = {"last-horizon", "cumulus"};
    static final String[][] ANIMATED_INTROS = {
            {"last-horizon", "0", "wallpapers/last-horizon/01-eyes-wide.webp"},
            {"cumulus", "0", "wallpapers/cumulus/01-cloud-town-path.webp"},
            {"cumulus", "1", "wallpapers/cumulus/02-cottage.webp"},
            {"cumulus", "2", "wallpapers/cumulus/03-airship.webp"},
            {"cumulus", "3", "wallpapers/cumulus/04-lighthouse.webp"}
    };
    /** v2.14: OmaFire (Wes Grimes) joins the random wallpaper pool: one draw in the pool of intros + fires. */
    static final String[] RANDOM_FIRES = {"omafire:campfire", "omafire:embers"};
    /** v2.14: the theme made for OmaFire (palette from Wes Grimes' scene); with the theme's own wallpaper it shows the campfire. */
    static final String CAMPFIRE_THEME = "campfire";

    /** A fire for this rotation, or null for an intro: each of the intros and fires is equally likely, never the same fire twice. */
    static String randomFire(java.util.Random rng, String curWp) {
        int n = ANIMATED_INTROS.length + RANDOM_FIRES.length;
        int pick = rng.nextInt(n) - ANIMATED_INTROS.length;
        if (pick < 0) return null;
        String fire = RANDOM_FIRES[pick];
        if (fire.equals(curWp)) fire = RANDOM_FIRES[(pick + 1) % RANDOM_FIRES.length];
        return fire;
    }
    /** v2.13: OLED anti-burn-in pixel shift / periodic subtle drift. */
    final boolean antiBurnIn;
    /** v2.13: Ambient lighting / Ambilight mode: "off" (default), "theme", "hybrid", "video". */
    final String ambilightMode;
    /** v2.13: Optional WLED / Hyperion.NG bridge host on LAN. */
    final String ambilightHost;
    /** v2.13: Ambilight / hub brightness 0..100 (default 70). */
    final int ambilightBrightness;
    /** v2.13: Philips JointSpace host ("127.0.0.1" = this TV, or a LAN IP). */
    final String ambilightTvIp;
    /** v2.13: Screensaver mode ("logo" default or "aquarium"). */
    final String screensaverMode;
    /** #208: optional LAN/tailnet URL screensaver target ("screensaver": {"mode": "url", "url": "http://..."}). */
    final String screensaverUrl;
    /** #210: widget page to open on launcher start (0 = classic Home, 1..N = widget page). */
    final int homeStartPage;
    /** v2.27: Omarchy-style Photo & Video Slideshow settings ("slideshow": {...}), off by default. */
    final boolean slideshowEnabled;
    final int slideshowIntervalSec;
    final boolean slideshowReducedMotion;
    final boolean slideshowVideoMuted;
    final int slideshowVideoMaxSec;
    final boolean slideshowVideoOnWeak;
    final String slideshowFolder;
    final String slideshowLanUrl;
    final String slideshowSharedAlbumUrl;
    /** v2.10: which of the current theme's official backgrounds (assets/wallpapers/<theme>/), like Omarchy next-background. */
    final int wallpaperBg;
    /** v2.15 (#71): "randomScope": "intros" (the animated intros, default) or "all" (every bundled theme). */
    final String randomScope;
    /** The resolved Omarchy theme (see Theme). */
    final Theme theme;
    final int accent;                // focus border start, walker border, active workspace underline
    final int accent2;               // focus border end, "TV" gradient end
    final String logo;               // "omarchy-tv" (default), "omarchy" or "original" (see Art)
    final String screensaverArt;     // defaults to logo
    /** v2.15 the Pulse screensaver's scene: sphere (default), skyline, orbit, calm, hacker, noir; 2.15.1 mars, monolith. */
    final String pulseScene;
    /** 2.15.1 how rich Pulse draws (screensaver.pulseGraphics): auto (default, starts at 1.8 and adapts), low, medium, high. */
    final String pulseGraphics;
    /** Pulse's planes: how far the panel looks (screensaver.planesNm: 25 default, 50, 100, 150, 200, 250), the earthquakes
     *  panel (screensaver.earthquakes, default on) and OpenSky as a second plane feed (screensaver.opensky, default off). */
    final int pulsePlanesNm;
    final boolean pulseQuakes, pulseOpensky;
    /** 2.15.1 Pulse's racing side panel (screensaver.racing; default: on when the Home racing widget is on). */
    final boolean pulseRacing;
    /** 2.15.1 which Pulse side panels show (screensaver.pulsePanels). Missing keys are on. */
    static final String[] PULSE_PANEL_IDS = {"weather", "air", "system", "sky", "space", "launches", "planes", "earthquakes", "racing", "omarchy", "pc"};
    final java.util.Map<String, Boolean> pulsePanels;
    /** v2.15: Home says once that Pulse is the new screensaver; "Previous screensaver" can undo the switch. */
    final boolean pulseNotice, hasSsBefore;
    /** v2.22: true when a notification of this level is below agentAlertMin and the TV drops it. */
    static boolean belowAgentMin(String min, String level) {
        return levelRank(level) < levelRank(min);
    }

    private static int levelRank(String level) {
        return "alert".equals(level) ? 2 : "warn".equals(level) ? 1 : 0;
    }

    /** v2.15 "agentAlert": a PC agent waiting for you shows up on the TV, over whatever is playing (off by default). */
    /** v2.22 #157 omarchytv.json "widgets": positioned, typed Home widgets (see link/HomeWidgets). */
    final JSONArray gridWidgets;
    /** v2.22 #158 {"widgets", "widgetPages"} for HomePages; the page an agent asked to show (and when); rotation;
     *  where the navigator sits ("bottom" or "top"). */
    final JSONObject pagesRoot;
    final int widgetPageCurrent, widgetPageRotateSec;
    final long widgetPageShowAt;
    final String widgetNavPosition;
    final boolean agentAlert;
    /** v2.22 "agentAlertMin": the lowest notification level shown, "info" (all), "warn" or "alert"; set with the remote. */
    final String agentAlertMin;
    /** v2.22 AI LIVE in the corner while you watch: "off" (default), "questions" or "live". */
    final String liveCorner;
    final boolean screensaverClock;
    /** v2.13: procedural ST3 synth audio for Aquarium screensaver (default true). */
    final boolean saverSound;
    /** v2.9: screensaver.txt pushed by the PC (link.screensaver, PUT /v1/screensaver); "" = OMARCHY TV logo. */
    final String screensaverText;
    /**
     * #84: whether the PC's screensaver.txt is what the saver shows ("screensaver.pcText", true by default). It stays
     * true for anyone who never touched the Logo row, so a PC that pushes a text keeps being seen; picking an art on
     * the TV turns it off, and the "Screensaver from PC" row turns it back on.
     */
    final boolean screensaverFromPc;
    /** Logo width as a share of the screen: "small" 45%, "medium" 56%, "large" 68% (default). */
    final String screensaverSize;
    /** Effect animation speed: "slow", "normal" (default), "fast". */
    final String screensaverSpeed;
    /** Launcher UI size: "small", "medium" (default), "large". */
    final String uiSize;
    /** Hyprland-style geometry, adjustable in settings: text scale, tile scale, gaps (dp), border (dp). */
    final float fontScale, tileScale;
    /**
     * Layout → App size (geometry "appSize"): large / medium / small / compact = 4 / 5 / 6 / 7 tiles per row.
     * The base banner shrinks with the column count (198dp × 4 / columns, 16:9); tileScale stays a fine adjust.
     */
    final String appSize;
    final int columns;
    static final String[] APP_SIZES = {"large", "medium", "small", "compact"};
    final int gapDp, borderDp;
    /** Settings → Layout → Transparency: 0-60 % for pane / menu / header backgrounds (see Surfaces). */
    final int transparency;
    /** Layout → Wallpaper dimming: "off" (default: wallpaper untouched, like the Omarchy desktop), "light", "medium". */
    final String wallpaperDim;
    /** Opt-in night dim (default off): dim Home between nightDimFrom and nightDimTo. "nightDim": {"enabled", "from", "to"}. */
    final boolean nightDim;
    final String nightDimFrom, nightDimTo;
    /** Screensaver: minutes of no remote input on the home screen before it shows (1/2/5/10/15). Legacy. */
    final int screensaverIdleMin;
    /** v2.10: seconds of no remote input on the home before the screensaver (60/150/300/600; 0 = never). Default 150 (Omarchy). */
    final int screensaverIdleSec;
    /** v2.10: animated OMARCHY TV logo on home open (default on). */
    final boolean logoAnim;
    /** v2.10: text tiles (terminal style) instead of banners (default off). */
    final boolean textTiles;
    /** v2.10: home widgets on/off: weather, pc, ai, deploys, term, grokbot, apps (default all on). */
    final boolean wWeather, wPc, wAi, wDeploys, wTerm, wGrokbot, wApps;
    /** "racing" home widget (remaining 2026 F1 + MotoGP weekends, homeWidgets.racing, default off) and its
     *  countdown in the bar (racing.bar; 2.15.1: off unless set, the panel has its own countdown). */
    final boolean wRacing, barRacing;
    /** omarchytv.json racing.timezone: the zone session times are shown in (default Asia/Bangkok). */
    final String racingTz;
    /** 2.15 omarchytv.json racing.series: the series the widget follows (Racing.SERIES ids), default f1 and motogp. */
    final java.util.List<String> racingSeries;
    /** v2.10 "Disponi riquadri": panel id -> {cellX, cellY} offset on a 12x8 screen grid (empty = default layout). */
    final java.util.Map<String, int[]> panelPos;
    /** v2.10: Send to TV (cast) is off until switched on (omarchytv.json "cast": {"enabled": true}). */
    final boolean castEnabled;
    /** Screensaver: also offer it as the TV's system screensaver (DreamService components enabled). */
    final boolean screensaverSystem;
    /** Home prompt "<user>@<host>:~$" (omarchytv.json "prompt": {"user", "host"}), sanitised by {@link #promptPart}. */
    final String promptUser, promptHost;
    /** Widget ids in bar order, e.g. "omarchy.clock". Parsed and kept for the plugin contract; see PLUGINS.md. */
    final List<String> widgets;
    final long sourceModified;
    final boolean needsResumeMigrations;

    private static LauncherConfig cached;

    LauncherConfig(Context c, JSONObject j, long modified) {
        dock = strings(j, "dock", c != null ? Arrays.asList(c.getResources().getStringArray(R.array.dock_apps)) : Collections.<String>emptyList());
        hidden = strings(j, "hidden", c != null ? Arrays.asList(c.getResources().getStringArray(R.array.hidden_apps)) : Collections.<String>emptyList());
        order = strings(j, "order", Collections.<String>emptyList());
        language = j != null ? j.optString("language", "auto").trim() : "auto";
        panes = strings(j, "panes", c != null ? Arrays.asList(c.getResources().getStringArray(R.array.default_panes)) : Collections.<String>emptyList());
        List<AiEntry> aiList = new ArrayList<>();
        JSONArray aa = j != null ? j.optJSONArray("ai") : null;
        if (aa != null) {
            for (int i = 0; i < aa.length() && aiList.size() < 6; i++) {
                JSONObject e = aa.optJSONObject(i);
                if (e == null || e.optString("name").trim().isEmpty()) continue;
                // JSON null means "unknown" (PROTOCOL.md §6): keep it as NaN, shown as "?", never as 0.
                AiEntry en = new AiEntry(e.optString("name").trim(), num(e, "used", 0), num(e, "limit", 0),
                        e.optString("unit", "").trim(), parseTime(e.opt("resetsAt")), parseTime(e.opt("updatedAt")));
                en.detail = e.optString("detail", "").trim();
                if (e.has("percentRemaining") && !e.isNull("percentRemaining")) en.percentRemaining = e.optDouble("percentRemaining", Double.NaN);
                aiList.add(en);
            }
        }
        ai = Collections.unmodifiableList(aiList);
        List<AiSource> srcs = new ArrayList<>();
        JSONArray sa = j != null ? j.optJSONArray("aiSources") : null;
        if (sa != null) {
            for (int i = 0; i < sa.length() && srcs.size() < 16; i++) {
                JSONObject o = sa.optJSONObject(i);
                if (o == null || o.optString("id").isEmpty()) continue;
                srcs.add(new AiSource(o.optString("id"), o.optString("name", o.optString("id")), o.optBoolean("enabled"),
                        o.optBoolean("available", true)));
            }
        }
        aiSources = Collections.unmodifiableList(srcs);
        JSONObject lkc = j != null ? j.optJSONObject("link") : null;
        screensaverText = lkc != null ? lkc.optString("screensaver", "") : "";
        List<PcPane> pp = new ArrayList<>();
        JSONArray lpa = lkc != null ? lkc.optJSONArray("panes") : null;
        if (lpa != null) {
            for (int i = 0; i < lpa.length() && pp.size() < 8; i++) {
                JSONObject o = lpa.optJSONObject(i);
                if (o == null || o.optString("id").isEmpty()) continue;
                List<String[]> ls = new ArrayList<>();
                JSONArray la = o.optJSONArray("lines");
                for (int k = 0; la != null && k < la.length() && ls.size() < 8; k++) {
                    JSONObject l = la.optJSONObject(k);
                    if (l != null) ls.add(new String[]{l.optString("label", ""), l.optString("value", "")});
                }
                pp.add(new PcPane(o.optString("id"), o.optString("title", o.optString("id")), o.optInt("ttl", 180), ls, Math.max(0L, o.optLong("at", 0L))));
            }
        }
        pcPanes = Collections.unmodifiableList(pp);
        List<Shortcut> sc = new ArrayList<>();
        JSONArray lsa = lkc != null ? lkc.optJSONArray("shortcuts") : null;
        if (lsa != null) {
            for (int i = 0; i < lsa.length() && sc.size() < 16; i++) {
                Shortcut x = shortcutOf(lsa.optJSONObject(i));
                if (x != null) sc.add(x);
            }
        }
        shortcuts = Collections.unmodifiableList(sc);
        widgetsAt = lkc != null ? lkc.optLong("widgetsAt", 0) : 0;
        JSONArray gwa = j != null ? j.optJSONArray("widgets") : null;   // v2.22 #157, drawn by WidgetGrid
        gridWidgets = gwa != null ? gwa : new JSONArray();
        JSONObject pgRoot = new JSONObject();
        try {
            pgRoot.put("widgets", gridWidgets);
            JSONArray wpg = j != null ? j.optJSONArray("widgetPages") : null;
            if (wpg != null) pgRoot.put("widgetPages", wpg);
        } catch (JSONException ignored) {
        }
        pagesRoot = pgRoot;
        widgetPageCurrent = j != null ? j.optInt("widgetPageCurrent", 0) : 0;
        widgetPageShowAt = j != null ? j.optLong("widgetPageShowAt", 0) : 0;
        widgetPageRotateSec = j != null ? Math.max(0, Math.min(3600, j.optInt("widgetPageRotateSec", 0))) : 0;
        homeStartPage = j != null ? Math.max(0, Math.min(com.omarchytv.home.link.HomeWidgets.MAX_PAGE, j.optInt("homeStartPage", 0))) : 0;
        widgetNavPosition = j != null && "top".equals(j.optString("widgetNavPosition")) ? "top" : "bottom";
        JSONObject wg = j != null ? j.optJSONObject("pcWidgets") : null;
        pcPanesOn = wg == null || wg.optBoolean("panes", true);
        shortcutsOn = wg == null || wg.optBoolean("shortcuts", true);
        paneOverflow = wg != null && "skip".equals(wg.optString("overflow")) ? "skip" : "row2";
        hiddenPcPanes = strings(wg, "hidden", Collections.<String>emptyList());
        linkEnabled = lkc == null || lkc.optBoolean("enabled", true);
        shareTheme = lkc == null || lkc.optBoolean("shareTheme", true);
        tailscale = lkc != null && lkc.optBoolean("tailscale", false);
        notifySound = lkc == null || lkc.optBoolean("notifySound", true);
        webSettings = lkc != null && lkc.optBoolean("webSettings", false);   // v2.22 #163, off by default
        Object ka = lkc == null ? null : lkc.opt("keepAlive");
        keepAlive = Boolean.TRUE.equals(ka) || "on".equals(ka) ? "on"
                : Boolean.FALSE.equals(ka) || "off".equals(ka) ? "off" : "auto";
        com.omarchytv.home.link.Tailnet.allowed = tailscale;
        wireguard = lkc != null && lkc.optBoolean("wireguard", false);   // v2.24, off by default
        wireguardNets = strings(lkc, "wireguardNets", Collections.<String>emptyList());
        com.omarchytv.home.link.NetPolicy.setWireGuard(wireguard, wireguardNets);
        offline = j != null && j.optBoolean("offline", false);   // v2.24 offline mode, off by default
        com.omarchytv.home.link.NetPolicy.offline = offline;
        newYear = j != null && j.optBoolean("newYear", false);
        wrapped = j == null || j.optBoolean("wrapped", true);   // 2.24: on (the counters never leave the TV)
        JSONObject ap = j != null ? j.optJSONObject("aiPane") : null;
        aiOffline = ap != null && "hide".equals(ap.optString("offline")) ? "hide" : "stale";
        aiAt = j != null ? j.optLong("aiAt", 0) : 0;
        StringBuilder sig = new StringBuilder();
        if (j != null) {
            for (java.util.Iterator<String> it = j.keys(); it.hasNext(); ) {
                String k = it.next();
                if (k.equals("ai") || k.equals("aiAt") || k.equals("aiSources") || k.equals("keys") || k.equals("fireButtons") || k.equals("widgets") || k.equals("widgetPages") || k.equals("widgetPageCurrent") || k.equals("widgetPageShowAt")) continue;
                Object v = j.opt(k);
                if (k.equals("link") && v instanceof JSONObject) {
                    // only link.enabled matters for the screen; pcs/panes/providers change without a rebuild
                    v = ((JSONObject) v).opt("enabled");
                }
                sig.append(k).append('=').append(v).append('\u0001');
            }
        }
        restSig = sig.toString();
        JSONObject lk2 = j != null ? j.optJSONObject("link") : null;
        agentsAt = lk2 != null ? lk2.optLong("agentsAt", 0) : 0;
        agentNotice = j != null && j.optBoolean("agentNotice", false);
        StringBuilder ds = new StringBuilder();
        if (j != null) ds.append(j.opt("ai")).append('\u0001').append(j.opt("aiAt")).append('\u0001').append(j.opt("aiSources")).append('\u0001');
        if (lk2 != null) {
            for (java.util.Iterator<String> it = lk2.keys(); it.hasNext(); ) {
                String k = it.next();
                if (!k.equals("agents") && !k.equals("agentsAt")) ds.append(k).append('=').append(lk2.opt(k)).append('\u0001');
            }
        }
        dataSig = ds.toString();
        List<WebApp> web = new ArrayList<>();
        JSONArray wa2 = j != null ? j.optJSONArray("webapps") : null;
        if (wa2 == null) {
            web.add(new WebApp("grok-bot", "Grok Bot", "https://grok.com", "G", "desktop"));
            web.add(new WebApp("x", "X", "https://x.com", "", "mobile"));
        } else {
            java.util.Set<String> ids = new java.util.HashSet<>();
            for (int i = 0; i < wa2.length() && web.size() < 50; i++) {
                JSONObject o = wa2.optJSONObject(i);
                if (o == null) continue;
                String url = o.optString("url").trim(), name = o.optString("name").trim();
                if (!(url.startsWith("https://") || url.startsWith("http://")) || name.isEmpty()) continue;
                String id = slug(o.optString("id", name));
                if (!ids.add(id)) continue;
                web.add(new WebApp(id, name, url, o.optString("icon", "").trim(), "desktop".equals(o.optString("ua")) ? "desktop" : "mobile"));
            }
        }
        webapps = Collections.unmodifiableList(web);
        agentPages = Collections.unmodifiableList(parsePages(j));
        List<Provider> provs = new ArrayList<>();
        JSONObject lk = j != null ? j.optJSONObject("link") : null;
        JSONArray pa = lk != null ? lk.optJSONArray("aiProviders") : null;
        if (pa != null) {
            for (int i = 0; i < pa.length() && provs.size() < 16; i++) {
                JSONObject o = pa.optJSONObject(i);
                if (o != null && !o.optString("id").isEmpty()) provs.add(new Provider(o.optString("id"), o.optString("name", o.optString("id")), o.optString("provider", "")));
            }
        }
        aiProviders = Collections.unmodifiableList(provs);
        JSONObject as = j != null ? j.optJSONObject("assistant") : null;
        assistantProvider = as != null ? as.optString("provider", "") : "";
        assistantTts = as != null && as.optBoolean("tts", false);
        askKey = as != null ? as.optString("key", "none") : "none";
        // v2.14: the voice key opens the Grok Bot companion by default; "launcher" (Walker, the v2.10 default) and
        // "assistant" (Google Assistant) stay selectable.
        String vk = j != null ? j.optString("voiceKey", "companion") : "companion";
        voiceKey = "assistant".equals(vk) || "launcher".equals(vk) ? vk : "companion";
        keys = Collections.unmodifiableMap(keyBindings(j != null ? j.optJSONObject("keys") : null,
                n -> android.view.KeyEvent.keyCodeFromString("KEYCODE_" + n)));
        fireButtons = Collections.unmodifiableMap(fireButtonBindings(j != null ? j.optJSONObject("fireButtons") : null));
        JSONObject tv = j != null ? j.optJSONObject("tv") : null;
        tvEnabled = tv == null || tv.optBoolean("enabled", true);
        tvInput = tv == null ? "" : tv.optString("input", "").trim();
        JSONObject workspaces = j != null ? j.optJSONObject("workspaces") : null;
        workspaceOrder = Collections.unmodifiableList(workspaceOrder(workspaces));
        workspaceNamesInBar = workspaces != null && "names".equals(workspaces.optString("labels"));
        workspaceNames = Collections.unmodifiableMap(workspaceNames(workspaces));
        JSONObject rp = j != null ? j.optJSONObject("remotePanes") : null;
        String rpUrl = rp != null ? rp.optString("url", "").trim() : "";
        remotePanesUrl = RemotePanes.urlAllowed(rpUrl) ? rpUrl : "";
        remotePanesRefreshSec = rp != null ? (int) clamp(rp.optInt("refreshSec", 300), 300, 86_400) : 300;
        barWeather = j != null && j.optBoolean("barWeather", false);
        JSONObject wx = j != null ? j.optJSONObject("weather") : null;
        weatherLat = wx != null ? wx.optDouble("lat", Double.NaN) : Double.NaN;
        weatherLon = wx != null ? wx.optDouble("lon", Double.NaN) : Double.NaN;
        weatherPlace = wx != null ? wx.optString("place", "") : "";
        tempF = j != null && "F".equalsIgnoreCase(j.optString("tempUnit", "C").trim());
        String defWp = c != null ? c.getString(R.string.wallpaper).trim() : FractalLayer.ID;
        wallpaper = j != null ? j.optString("wallpaper", defWp).trim() : defWp;
        syncPcWallpaper = j != null && j.optBoolean("syncPcWallpaper", false);
        themeToPc = j != null && j.optBoolean("themeToPc", false);
        pcPower = j != null && j.optBoolean("pcPower", false);
        JSONObject lv = j != null ? j.optJSONObject("living") : null;
        living = lv != null && lv.optBoolean("enabled", false);
        livingNotes = lv != null && lv.optBoolean("notes", false);
        livingGithub = lv == null || lv.optBoolean("github", true);
        livingRadar = lv != null && lv.optBoolean("radar", false);
        String lx = lv != null ? lv.optString("x", "off") : "off";
        livingX = "notify".equals(lx) || "api".equals(lx) ? lx : "off";
        JSONObject lkWol = j != null && j.optJSONObject("link") != null ? j.optJSONObject("link").optJSONObject("pcWol") : null;
        pcMac = lkWol != null && WakeOnLan.mac(lkWol.optString("mac", "")) != null ? lkWol.optString("mac") : "";
        pcBroadcast = lkWol != null && WakeOnLan.ipv4(lkWol.optString("broadcast", "")) ? lkWol.optString("broadcast") : "";
        wallpaperIntro = j == null || j.optBoolean("wallpaper_intro", j.optBoolean("wallpaperIntro", true));
        wallpaperLoop = j != null && j.optBoolean("wallpaperLoop", false);
        themeLoops = j != null && j.optBoolean("themeLoops", false);
        lightMode = LightMode.enabled(j);
        fastBootAnim = j != null && j.optBoolean("fastBootAnim", false);
        blurPanels = j != null && j.optBoolean("blurPanels", false);
        pcRemote = j != null && j.optBoolean("pcRemote", false);
        oledPanel = j != null && j.optBoolean("oledPanel", false);
        onAir = j != null && j.optBoolean("onAir", false);
        onAirHue = j != null && j.optBoolean("onAirHue", false);
        bootScreen = bootScreenMode(j != null ? j.optString("bootScreen", "boot") : "boot");
        bootFx = j == null || j.optBoolean("bootFx", true);
        bootSound = j == null || j.optBoolean("bootSound", true);
        omafireSound = j != null && j.optBoolean("omafireSound", false);
        arcadeSound = j == null || j.optBoolean("arcadeSound", true);
        arcadePcTheme = j != null && j.optBoolean("arcadePcTheme", false);
        String sq = j != null ? j.optString("shareQr", "live") : "live";
        shareQr = "off".equals(sq) || "boot".equals(sq) ? sq : "live";
        randomTheme = j == null || j.optBoolean("random_theme", j.optBoolean("randomTheme", true));
        // 2.20: a fresh install keeps the Radiomarchy fractals wallpaper (random off). A saved file still defaults random on unless migration locked it.
        randomWallpaper = j != null && j.optBoolean("random_wallpaper", j.optBoolean("randomWallpaper", true));
        JSONObject plObj = j != null ? j.optJSONObject("plugins") : null;
        pluginSpacexTv = plObj != null && plObj.has("spacexTv") && plObj.optBoolean("spacexTv");   // 2.20: off unless the user (or a saved setting) turned it on
        pluginGrokbot = plObj == null || plObj.optBoolean("grokbot", true);
        pluginRadio = plObj != null && plObj.optBoolean("radio", false);
        JSONObject radioObj = j != null ? j.optJSONObject("radio") : null;
        String rk = radioObj != null ? radioObj.optString("key", "off") : "off";
        radioKey = java.util.Arrays.asList("red", "green", "yellow", "blue", "play_pause").contains(rk) ? rk : "off";
        String crt = plObj != null ? plObj.optString("retroCrt", "off") : "off";
        pluginRetroCrt = "light".equals(crt) || "strong".equals(crt) ? crt : "off";
        pluginOmastorm = plObj != null && plObj.optBoolean("omastorm", false);
        grokbotMessage = plObj != null ? plObj.optString("grokbotMessage", "") : "";
        JSONObject gbBot = plObj != null ? plObj.optJSONObject("grokbotBot") : null;
        grokbotBotName = gbBot != null ? gbBot.optString("shortName", gbBot.optString("name", "")) : "";
        grokbotBotShape = gbBot != null ? gbBot.optString("shape", "bean") : "bean";
        grokbotBotMode = gbBot != null ? gbBot.optString("mode", "offline") : "offline";
        grokbotBotVersion = gbBot != null && !gbBot.isNull("version") ? gbBot.optString("version", "") : "";
        int gbFill = 0;
        try {
            String fs = gbBot != null ? gbBot.optString("fill", "") : "";
            if (fs.matches("#[0-9A-Fa-f]{6}")) gbFill = 0xFF000000 | Integer.parseInt(fs.substring(1), 16);
        } catch (NumberFormatException ignored) {
        }
        grokbotBotFill = gbFill;
        companionOverlay = pluginGrokbot && (plObj == null || plObj.optBoolean("companionOverlay", true));
        companionCorner = CompanionPlacement.corner(plObj != null ? plObj.optString("companionCorner", "bottom-right") : "bottom-right");
        companionOffsetX = CompanionPlacement.offset(plObj != null ? plObj.optInt("companionOffsetX", 0) : 0);
        companionOffsetY = CompanionPlacement.offset(plObj != null ? plObj.optInt("companionOffsetY", 0) : 0);
        String cShape = plObj != null ? plObj.optString("companionShape", "").trim() : "";
        companionShape = GrokbotAvatar.known(cShape) ? GrokbotAvatar.resolve(cShape) : "";
        String cColor = plObj != null ? plObj.optString("companionColor", "").trim() : "";
        int cColorIdx = GrokbotAvatar.colorIndex(cColor);
        companionColor = cColorIdx >= 0 ? GrokbotAvatar.COLOR_NAMES[cColorIdx] : "";
        companionSize = CompanionPlacement.size(plObj != null ? plObj.optString("companionSize", "medium") : "medium");
        companionBadge = plObj == null || plObj.optBoolean("companionBadge", true);
        companionAnim = plObj == null || plObj.optBoolean("companionAnim", true);
        companionAgent = plObj != null && "ask".equals(plObj.optString("companionAgent", "grokbot")) ? "ask" : "grokbot";
        antiBurnIn = j == null || j.optBoolean("anti_burn_in", j.optBoolean("antiBurnIn", true));
        String ambMode = j != null ? j.optString("ambilight_mode", j.optString("ambilightMode", "off")).trim() : "off";
        if (!"theme".equals(ambMode) && !"hybrid".equals(ambMode) && !"video".equals(ambMode) && !"cinema".equals(ambMode)) ambMode = "off";
        ambilightMode = ambMode;
        ambilightHost = j != null ? j.optString("ambilight_host", j.optString("ambilightHost", "")).trim() : "";
        ambilightBrightness = j != null ? Math.max(0, Math.min(100, j.optInt("ambilight_brightness", 70))) : 70;
        String tvIp = j != null ? j.optString("ambilight_tv_ip", "127.0.0.1").trim() : "127.0.0.1";
        ambilightTvIp = tvIp.matches("[0-9A-Za-z.:-]{1,64}") ? tvIp : "127.0.0.1";
        wallpaperBg = j != null ? Math.max(0, j.optInt("wallpaper_bg", 0)) : 0;
        randomScope = j != null && "all".equals(j.optString("randomScope", "intros")) ? "all" : "intros";
        JSONObject theme = j != null ? j.optJSONObject("theme") : null;
        if (theme == null && j != null && j.opt("theme") instanceof String) {
            try { theme = new JSONObject().put("name", j.optString("theme", "last-horizon")); } catch (Exception ignored) {}
        }
        // All colours come from the Omarchy theme (pushed colours > bundled stock palette > Last Horizon default).
        this.theme = Theme.resolve(c, theme);
        accent = this.theme.accent;
        accent2 = this.theme.accent2;
        JSONObject ss = j != null ? j.optJSONObject("screensaver") : null;
        String defLogo = c != null ? c.getString(R.string.logo).trim() : "omarchy-tv";
        logo = j != null ? j.optString("logo", defLogo).trim() : defLogo;
        String defaultSsArt = (ss != null && ss.has("mode") && !"aquarium".equals(ss.optString("mode"))) ? logo : "aquarium";
        // v2.15: Pulse is the default screensaver (an existing setup is switched once by pulseDefault()).
        screensaverArt = ss != null ? ss.optString("art", defaultSsArt).trim() : "pulse";
        boolean aqArt = "aquarium".equals(screensaverArt) || "aquarium-classic".equals(screensaverArt);
        String ssMode = ss != null ? ss.optString("mode", aqArt ? "aquarium" : "logo").trim() : "pulse";
        if (aqArt) ssMode = "aquarium";
        if ("pulse".equals(screensaverArt)) ssMode = "pulse";
        String ps = ss != null ? ss.optString("pulseScene", "sphere") : "sphere";
        pulseNotice = j != null && j.optBoolean("pulseNotice", false);
        agentAlert = j != null && j.optBoolean("agentAlert", false);
        String aam = j != null ? j.optString("agentAlertMin", "info") : "info";
        agentAlertMin = "warn".equals(aam) || "alert".equals(aam) ? aam : "info";
        String lc = j != null ? j.optString("liveCorner", "off") : "off";
        liveCorner = "questions".equals(lc) || "live".equals(lc) ? lc : "off";
        hasSsBefore = j != null && j.optJSONObject("ssBefore215") != null;
        pulseScene = Arrays.asList("sphere", "skyline", "orbit", "calm", "hacker", "noir", "mars", "monolith").contains(ps) ? ps : "sphere";
        String pg = ss != null ? ss.optString("pulseGraphics", "auto") : "auto";
        pulseGraphics = Arrays.asList("low", "medium", "high").contains(pg) ? pg : "auto";
        int pnm = ss != null ? ss.optInt("planesNm", 25) : 25;
        pulsePlanesNm = pnm == 50 || pnm == 100 || pnm == 150 || pnm == 200 || pnm == 250 ? pnm : 25;
        org.json.JSONObject ppo = ss != null ? ss.optJSONObject("pulsePanels") : null;
        java.util.Map<String, Boolean> pulsePanelMap = new java.util.HashMap<>();
        for (String id : PULSE_PANEL_IDS) {
            if (ppo != null && ppo.has(id)) pulsePanelMap.put(id, ppo.optBoolean(id, true));
        }
        pulsePanels = java.util.Collections.unmodifiableMap(pulsePanelMap);
        pulseQuakes = pulsePanelMap.containsKey("earthquakes") ? pulsePanelMap.get("earthquakes") : (ss == null || ss.optBoolean("earthquakes", true));
        pulseOpensky = ss != null && ss.optBoolean("opensky", false);
        String rawSsUrl = ss != null ? ss.optString("url", "").trim() : "";
        screensaverUrl = com.omarchytv.home.link.HomeWidgets.lanUrl(rawSsUrl) ? rawSsUrl : "";
        if ("url".equals(screensaverArt) || "url".equals(ssMode)) {
            ssMode = !screensaverUrl.isEmpty() ? "url" : "logo";
        }
        if ("slideshow".equals(screensaverArt) || (ss != null && "slideshow".equals(ss.optString("mode")))) {
            ssMode = "slideshow";
        }
        screensaverMode = ssMode;
        JSONObject sl = j != null ? j.optJSONObject("slideshow") : null;
        slideshowEnabled = sl != null && sl.optBoolean("enabled", false);
        slideshowIntervalSec = sl != null ? Math.max(4, Math.min(300, sl.optInt("intervalSec", 12))) : 12;
        slideshowReducedMotion = sl != null && sl.optBoolean("reducedMotion", false);
        slideshowVideoMuted = sl == null || sl.optBoolean("videoMuted", true);
        slideshowVideoMaxSec = sl != null ? Math.max(0, Math.min(600, sl.optInt("videoMaxSec", 30))) : 30;
        slideshowVideoOnWeak = sl != null && sl.optBoolean("videoOnWeak", false);
        slideshowFolder = sl != null ? sl.optString("folder", "").trim() : "";
        String rawSlLan = sl != null ? sl.optString("lanUrl", "").trim() : "";
        slideshowLanUrl = com.omarchytv.home.link.HomeWidgets.lanUrl(rawSlLan) ? rawSlLan : "";
        String rawSlAlbum = sl != null ? sl.optString("sharedAlbumUrl", "").trim() : "";
        slideshowSharedAlbumUrl = (rawSlAlbum.startsWith("https://photos.app.goo.gl/") || rawSlAlbum.startsWith("https://photos.google.com/share/")) && rawSlAlbum.length() <= 512 && !rawSlAlbum.matches(".*\\s.*") ? rawSlAlbum : "";
        boolean defSsClock = c != null && c.getResources().getBoolean(R.bool.screensaver_clock);
        screensaverClock = ss != null ? ss.optBoolean("clock", defSsClock) : defSsClock;
        screensaverFromPc = ss == null || ss.optBoolean("pcText", true);
        saverSound = ss == null || ss.optBoolean("sound", j != null ? j.optBoolean("saverSound", true) : true);
        uiSize = j != null ? j.optString("uiSize", "medium").trim() : "medium";
        JSONObject geo = j != null ? j.optJSONObject("geometry") : null;
        fontScale = clamp(geo != null ? (float) geo.optDouble("fontScale", 1.0) : 1f, 0.8f, 1.4f);
        tileScale = clamp(geo != null ? (float) geo.optDouble("tileScale", 1.0) : 1f, 0.8f, 1.1f);
        int defCols = c != null ? Math.max(4, Math.min(7, c.getResources().getInteger(R.integer.columns))) : 5;
        String size = geo != null ? geo.optString("appSize", "").trim() : "";
        int idx = Arrays.asList(APP_SIZES).indexOf(size);
        appSize = idx >= 0 ? size : APP_SIZES[defCols - 4];
        columns = idx >= 0 ? idx + 4 : defCols;
        gapDp = (int) clamp(geo != null ? geo.optInt("gaps", 5) : 5, 0, 20);   // Hyprland gaps_in = 5 (Omarchy looknfeel)
        borderDp = (int) clamp(geo != null ? geo.optInt("border", 2) : 2, 1, 4);
        transparency = (int) clamp(geo != null ? geo.optInt("transparency", Surfaces.DEFAULT) : Surfaces.DEFAULT, 5, 60);
        wallpaperDim = geo != null ? geo.optString("wallpaperDim", "off") : "off";
        JSONObject nd = j != null ? j.optJSONObject("nightDim") : null;
        nightDim = nd != null && nd.optBoolean("enabled", false);
        nightDimFrom = nd != null ? nd.optString("from", "22:00") : "22:00";
        nightDimTo = nd != null ? nd.optString("to", "07:00") : "07:00";
        screensaverSize = ss != null ? ss.optString("size", "large").trim() : "large";
        String sspd = ss != null ? ss.optString("speed", "normal").trim().toLowerCase(java.util.Locale.ROOT) : "normal";
        screensaverSpeed = ("slow".equals(sspd) || "fast".equals(sspd)) ? sspd : "normal";
        int idle = ss != null ? ss.optInt("idleMin", 5) : 5;
        screensaverIdleMin = idle == 1 || idle == 2 || idle == 10 || idle == 15 ? idle : 5;
        screensaverSystem = ss != null && ss.optBoolean("system", false);
        int isec = ss != null ? ss.optInt("idleSec", 150) : 150;
        screensaverIdleSec = isec == 0 || isec == 60 || isec == 150 || isec == 300 || isec == 600 ? isec : 150;
        logoAnim = j == null || j.optBoolean("logoAnim", true);
        textTiles = j != null && j.optBoolean("textTiles", false);
        JSONObject hw = j != null ? j.optJSONObject("homeWidgets") : null;
        wGrokbot = hw == null || hw.optBoolean("grokbot", true);
        wWeather = hw == null || hw.optBoolean("weather", true);
        wPc = hw == null || hw.optBoolean("pc", true);
        wAi = hw == null || hw.optBoolean("ai", true);
        wDeploys = hw == null || hw.optBoolean("deploys", true);
        wTerm = hw == null || hw.optBoolean("term", true);
        wApps = hw == null || hw.optBoolean("apps", true);
        wRacing = hw != null && hw.optBoolean("racing", false);   // opt-in: a new widget never appears unasked
        JSONObject rc = j != null ? j.optJSONObject("racing") : null;
        barRacing = rc != null && rc.optBoolean("bar", false);   // 2.15.1: off unless asked (the countdown is in the panel now)
        racingTz = rc != null && !rc.optString("timezone", "").trim().isEmpty() ? rc.optString("timezone").trim() : "";   // 2.15: "" = the TV's own zone
        java.util.List<String> rs = new java.util.ArrayList<>();
        JSONArray rsa = rc != null ? rc.optJSONArray("series") : null;
        for (int i = 0; rsa != null && i < rsa.length(); i++) {
            String id = rsa.optString(i);
            if (Racing.known(id) && !rs.contains(id)) rs.add(id);
        }
        if (rsa == null) { rs.add(Racing.F1); rs.add(Racing.MOTOGP); }
        racingSeries = java.util.Collections.unmodifiableList(rs);
        pulseRacing = pulsePanelMap.containsKey("racing") ? pulsePanelMap.get("racing") : (ss != null && ss.has("racing") ? ss.optBoolean("racing") : wRacing);
        java.util.Map<String, int[]> ppos = new java.util.HashMap<>();
        JSONObject pj = j != null ? j.optJSONObject("panelPos") : null;
        if (pj != null) for (java.util.Iterator<String> it = pj.keys(); it.hasNext(); ) {
            String k = it.next();
            JSONArray a = pj.optJSONArray(k);
            if (a != null && a.length() == 2) ppos.put(k, new int[]{a.optInt(0), a.optInt(1)});
        }
        panelPos = Collections.unmodifiableMap(ppos);
        JSONObject cst = j != null ? j.optJSONObject("cast") : null;
        castEnabled = cst != null && cst.optBoolean("enabled", false);
        JSONObject pr = j != null ? j.optJSONObject("prompt") : null;
        promptUser = promptPart(pr != null ? pr.optString("user", "") : "", "user");
        promptHost = promptPart(pr != null ? pr.optString("host", "") : "", "omarchytv");
        List<String> w = new ArrayList<>();
        JSONArray wa = j != null ? j.optJSONArray("widgets") : null;
        if (wa != null) {
            for (int i = 0; i < wa.length(); i++) {
                Object o = wa.opt(i);
                if (o instanceof JSONObject) {
                    JSONObject wo = (JSONObject) o;
                    if (wo.optBoolean("enabled", true) && !wo.optString("id").isEmpty()) w.add(wo.optString("id"));
                } else if (o instanceof String) {
                    w.add((String) o);
                }
            }
        } else {
            w.addAll(Arrays.asList("omarchy.menu", "omarchy.workspaces", "omarchy.clock", "omarchytv.inputs", "omarchy.network", "omarchytv.settings"));
        }
        widgets = Collections.unmodifiableList(w);
        sourceModified = modified;
        needsResumeMigrations = j == null || !j.optBoolean("pulseDefault215")
                || !j.optBoolean("eyesWp221") || !j.optBoolean("fractalWp220");
    }

    /** Even an empty update syncs the file and discards the cached config. */
    LauncherConfig migrateOnResume(Context c) {
        if (!needsResumeMigrations) return this;
        return update(c, j -> {
            pulseDefault(j);
            eyesWallpaperDefault(j);   // Marks the 2.20 fractals migration as done.
            fractalWallpaperDefault(j);
        });
    }

    /** True if {@code pkg} is hidden (matches exact package or legacy {@code pkg/activity} entries). */
    boolean isHidden(String pkg) {
        if (pkg == null || pkg.isEmpty()) return false;
        if (hidden.contains(pkg)) return true;
        String prefix = pkg + "/";
        for (String h : hidden) {
            if (h != null && h.startsWith(prefix)) return true;
        }
        return false;
    }

    /**
     * Rotates theme and/or animated wallpaper/intro in {@code j} according to {@code random_theme} and
     * {@code random_wallpaper} flags. Returns true if {@code j} was modified.
     */
    /**
     * v2.15: Pulse becomes everyone's screensaver, once. What was there before (art, mode, the Live screen) is kept in
     * "ssBefore215" so Settings › Screensaver can put it back; "pulseNotice" asks Home to say so once. Never again after.
     */
    static boolean pulseDefault(JSONObject j) throws org.json.JSONException {
        if (j == null || j.optBoolean("pulseDefault215", false)) return false;
        JSONObject ss = j.optJSONObject("screensaver");
        if (ss == null) j.put("screensaver", ss = new JSONObject());
        JSONObject lv = j.optJSONObject("living");
        boolean wasPulse = "pulse".equals(ss.optString("art", "")) && (lv == null || !lv.optBoolean("enabled", false));
        if (!wasPulse) {
            // no art set yet = the old default, the Aquarium (so "Previous screensaver" brings that back)
            j.put("ssBefore215", new JSONObject().put("art", ss.optString("art", "aquarium")).put("mode", ss.optString("mode", "aquarium"))
                    .put("living", lv != null && lv.optBoolean("enabled", false)));
            j.put("pulseNotice", true);
        }
        ss.put("art", "pulse").put("mode", "pulse");
        if (lv != null) lv.put("enabled", false);
        j.put("pulseDefault215", true);
        return true;
    }

    /**
     * v2.20: the default Home animated background is Radiomarchy fractals. One-time. An explicit wallpaper
     * (random locked off, or a wallpaper other than the old factory default "omarchy" / empty) is left alone.
     * New and implicit installs get the fractals and random_wallpaper is locked off so rotation cannot replace them.
     */
    /**
     * v2.21: "Last Horizon (Eyes Wide)" by Erik Johansson is the default Home again, the eyes opening and closing in
     * a loop, once per config. Only where nobody chose: a new install, an untouched "omarchy" with random on, or the
     * fractals the 2.20 migration set (not picked by hand: lockWallpaper marks "wallpaperPicked"). A picked
     * wallpaper, a locked random, OmaFire or a still are left alone; a theme picked by hand (random_theme false) is
     * kept and gets its own wallpaper. Fractals stay in Settings › Wallpaper and in the screensaver.
     */
    static boolean eyesWallpaperDefault(JSONObject j) throws org.json.JSONException {
        if (j == null || j.optBoolean("eyesWp221", false)) return false;
        j.put("eyesWp221", true);
        boolean migrated220 = j.optBoolean("fractalWp220", false);
        j.put("fractalWp220", true);   // the 2.20 fractals migration never runs after this one
        if (j.optBoolean("wallpaperPicked", false)) return true;
        boolean randomOff = (j.has("random_wallpaper") && !j.optBoolean("random_wallpaper", true))
                || (j.has("randomWallpaper") && !j.optBoolean("randomWallpaper", true));
        String wp = j.has("wallpaper") ? j.optString("wallpaper", "").trim() : "";
        boolean fresh = wp.isEmpty() || ("omarchy".equals(wp) && !randomOff);
        boolean defaultFractals = FractalLayer.ID.equals(wp) && migrated220;
        if (!fresh && !defaultFractals) return true;
        j.put("wallpaper", "omarchy");
        j.put("wallpaper_bg", 0);
        j.put("random_wallpaper", false);
        if (!j.has("random_theme") || j.optBoolean("random_theme", true)) lockTheme(j, "last-horizon");
        j.put("wallpaperLoop", true);   // the eyes open and close in a loop, not once (nobody chose this either)
        return true;
    }

    static boolean fractalWallpaperDefault(JSONObject j) throws org.json.JSONException {
        if (j == null || j.optBoolean("fractalWp220", false)) return false;
        j.put("fractalWp220", true);
        boolean randomOff = (j.has("random_wallpaper") && !j.optBoolean("random_wallpaper", true))
                || (j.has("randomWallpaper") && !j.optBoolean("randomWallpaper", true));
        String wp = j.has("wallpaper") ? j.optString("wallpaper", "").trim() : "";
        boolean explicitWp = !wp.isEmpty() && !"omarchy".equals(wp) && !FractalLayer.ID.equals(wp);
        if (randomOff || explicitWp) return true;
        j.put("wallpaper", FractalLayer.ID);
        j.put("random_wallpaper", false);
        return true;
    }

    
    /** A Pulse side panel is on unless screensaver.pulsePanels names it false. earthquakes still follows screensaver.earthquakes. */
    boolean pulsePanel(String id) {
        Boolean v = pulsePanels.get(id);
        if (v != null) return v;
        if ("earthquakes".equals(id)) return pulseQuakes;
        if ("racing".equals(id)) return pulseRacing;
        return true;
    }

    /** Write one Pulse panel toggle, keeping screensaver.earthquakes / screensaver.racing in step. */
    static void putPulsePanel(org.json.JSONObject ss, String id, boolean on) throws org.json.JSONException {
        org.json.JSONObject p = ss.optJSONObject("pulsePanels");
        if (p == null) ss.put("pulsePanels", p = new org.json.JSONObject());
        p.put(id, on);
        if ("earthquakes".equals(id)) ss.put("earthquakes", on);
        if ("racing".equals(id)) ss.put("racing", on);
    }

    static org.json.JSONObject pulsePanelsJson(LauncherConfig cfg) throws org.json.JSONException {
        org.json.JSONObject o = new org.json.JSONObject();
        for (String id : PULSE_PANEL_IDS) o.put(id, cfg.pulsePanel(id));
        return o;
    }

    /** Settings › Screensaver › "Previous screensaver": back to what pulseDefault() replaced. */
    static boolean restoreBeforePulse(JSONObject j) throws org.json.JSONException {
        JSONObject b = j != null ? j.optJSONObject("ssBefore215") : null;
        if (b == null) return false;
        JSONObject ss = j.optJSONObject("screensaver");
        if (ss == null) j.put("screensaver", ss = new JSONObject());
        if (b.optString("art", "").isEmpty()) ss.remove("art"); else ss.put("art", b.optString("art"));
        if (b.optString("mode", "").isEmpty()) ss.remove("mode"); else ss.put("mode", b.optString("mode"));
        if (b.optBoolean("living", false)) {
            JSONObject lv = j.optJSONObject("living");
            if (lv == null) j.put("living", lv = new JSONObject());
            lv.put("enabled", true);
        }
        j.remove("ssBefore215");
        return true;
    }

    static boolean applyRandomRotation(JSONObject j, java.util.Random rng) {
        return applyRandomRotation(j, rng, null);
    }

    /**
     * v2.15 (#71): with "randomScope": "all", a random theme is any bundled theme ({@code allThemes}), with one of its
     * own backgrounds when the wallpaper is random too (and the fires now and then). Default "intros": as before.
     */
    static boolean applyRandomRotation(JSONObject j, java.util.Random rng, String[] allThemes) {
        if (j == null || rng == null) return false;
        boolean rt = j.optBoolean("random_theme", j.optBoolean("randomTheme", true));
        boolean rw = j.optBoolean("random_wallpaper", j.optBoolean("randomWallpaper", true));
        if (!rt && !rw) return false;
        try {
            if (rt && "all".equals(j.optString("randomScope", "intros")) && allThemes != null && allThemes.length > 1
                    && !(rw && rng.nextInt(8) == 0)) {   // 1 in 8 the fire still comes (below)
                JSONObject cto = j.optJSONObject("theme");
                String cur = cto != null ? cto.optString("name", "") : j.optString("theme", "");
                String next = allThemes[rng.nextInt(allThemes.length)];
                if (next.equals(cur)) next = allThemes[(java.util.Arrays.asList(allThemes).indexOf(next) + 1 + rng.nextInt(allThemes.length - 1)) % allThemes.length];
                JSONObject t = cto != null ? new JSONObject(cto.toString()) : new JSONObject();
                t.put("name", next);
                t.put("source", "tv");
                j.put("theme", t);
                if (rw) {
                    j.put("wallpaper", "omarchy");
                    j.put("wallpaper_bg", rng.nextInt(12));   // the theme's own backgrounds, taken modulo their count
                }
                return true;
            }
            JSONObject curThemeObj = j.optJSONObject("theme");
            String curTheme = curThemeObj != null ? curThemeObj.optString("name", "last-horizon") : j.optString("theme", "last-horizon");
            int curBg = j.optInt("wallpaper_bg", 0);
            String curWp = j.optString("wallpaper", "omarchy");
            String fire = rw ? randomFire(rng, curWp) : null;
            if (fire != null) {
                if (rt) {   // the fire comes with its own theme, as the intros bring theirs
                    JSONObject t = curThemeObj != null ? new JSONObject(curThemeObj.toString()) : new JSONObject();
                    t.put("name", CAMPFIRE_THEME);
                    t.put("source", "tv");
                    j.put("theme", t);
                }
                j.put("wallpaper", fire);
                j.put("wallpaper_bg", 0);
                return true;
            }
            if (rt && rw) {
                int curIdx = -1;
                for (int i = 0; i < ANIMATED_INTROS.length; i++) {
                    if (ANIMATED_INTROS[i][0].equals(curTheme) && Integer.parseInt(ANIMATED_INTROS[i][1]) == curBg) {
                        curIdx = i;
                        break;
                    }
                }
                int pick = rng.nextInt(ANIMATED_INTROS.length);
                if (ANIMATED_INTROS.length > 1 && pick == curIdx) {
                    pick = (pick + 1 + rng.nextInt(ANIMATED_INTROS.length - 1)) % ANIMATED_INTROS.length;
                }
                String[] entry = ANIMATED_INTROS[pick];
                JSONObject t = curThemeObj != null ? new JSONObject(curThemeObj.toString()) : new JSONObject();
                t.put("name", entry[0]);
                t.put("source", "tv");
                j.put("theme", t);
                j.put("wallpaper", "omarchy");
                j.put("wallpaper_bg", Integer.parseInt(entry[1]));
                return true;
            } else if (rt) {
                String nextTheme = ANIMATED_THEMES[rng.nextInt(ANIMATED_THEMES.length)];
                if (ANIMATED_THEMES.length > 1 && nextTheme.equals(curTheme)) {
                    for (String cand : ANIMATED_THEMES) {
                        if (!cand.equals(curTheme)) { nextTheme = cand; break; }
                    }
                }
                JSONObject t = curThemeObj != null ? new JSONObject(curThemeObj.toString()) : new JSONObject();
                t.put("name", nextTheme);
                t.put("source", "tv");
                j.put("theme", t);
                return true;
            } else {
                int curIdx = -1;
                for (int i = 0; i < ANIMATED_INTROS.length; i++) {
                    if (ANIMATED_INTROS[i][2].equals(curWp)
                            || ("omarchy".equals(curWp) && ANIMATED_INTROS[i][0].equals(curTheme) && Integer.parseInt(ANIMATED_INTROS[i][1]) == curBg)) {
                        curIdx = i;
                        break;
                    }
                }
                int pick = rng.nextInt(ANIMATED_INTROS.length);
                if (ANIMATED_INTROS.length > 1 && pick == curIdx) {
                    pick = (pick + 1 + rng.nextInt(ANIMATED_INTROS.length - 1)) % ANIMATED_INTROS.length;
                }
                String[] entry = ANIMATED_INTROS[pick];
                if (entry[0].equals(curTheme)) {
                    j.put("wallpaper", "omarchy");
                    j.put("wallpaper_bg", Integer.parseInt(entry[1]));
                } else {
                    j.put("wallpaper", entry[2]);
                    j.put("wallpaper_bg", Integer.parseInt(entry[1]));
                }
                return true;
            }
        } catch (Exception e) {
            return false;
        }
    }

    static void lockTheme(JSONObject j, String themeName) throws org.json.JSONException {
        JSONObject t = new JSONObject();
        t.put("name", themeName);
        t.put("source", "tv");
        j.put("theme", t);
        j.put("random_theme", false);
    }

    /**
     * #92: a theme picked from the launcher page's Theme row is a manual choice like the themes page, so it
     * locks the rotation (random_theme = false) and resets the background to the new theme's first one.
     * Rotation stays on for anyone who never picked a theme.
     */
    static void pickTheme(JSONObject j, String themeName) throws org.json.JSONException {
        lockTheme(j, themeName);
        j.put("wallpaper_bg", 0);
    }

    static void lockWallpaper(JSONObject j, String wallpaper, int bgIdx) throws org.json.JSONException {
        j.put("wallpaperPicked", true);   // v2.21: a choice by hand; default migrations never touch it
        j.put("wallpaper", wallpaper);
        j.put("wallpaper_bg", bgIdx);
        j.put("random_wallpaper", false);
    }

    static float sizeFraction(String size) {
        if ("small".equals(size)) return 0.45f;
        if ("medium".equals(size)) return 0.56f;
        return 0.68f;
    }

    private static float clamp(float v, float lo, float hi) {
        return Math.max(lo, Math.min(hi, v));
    }

    /**
     * Launcher languages, in menu order after "auto". Each has res/values-xx/strings.xml (pt-PT is values-pt,
     * pt-BR values-pt-rBR, zh-CN values-zh, nb also values-no) and a native name in {@code lang_*}
     * (values/strings.xml). Arabic is right-to-left text only: the layout is not mirrored (no supportsRtl).
     */
    static final String[] LANGUAGES = {"en", "it", "de", "fr", "es", "pt-PT", "pt-BR", "nl", "pl", "sv", "da",
            "nb", "fi", "cs", "hu", "ro", "el", "tr", "uk", "ru", "ar", "zh-CN", "ja"};

    /** Speech recognition / text-to-speech tag for a locale: its language with the usual country ("it" → it-IT). */
    static String speechTag(java.util.Locale l) {
        String lang = l == null ? "en" : l.getLanguage();
        switch (lang) {
            case "it": return "it-IT";
            case "de": return "de-DE";
            case "fr": return "fr-FR";
            case "es": return "es-ES";
            case "pt": return "BR".equals(l.getCountry()) ? "pt-BR" : "pt-PT";
            case "nl": return "nl-NL";
            case "pl": return "pl-PL";
            case "sv": return "sv-SE";
            case "da": return "da-DK";
            case "cs": return "cs-CZ";
            case "ro": return "ro-RO";
            case "el": return "el-GR";
            case "ru": return "ru-RU";
            case "uk": return "uk-UA";
            case "tr": return "tr-TR";
            case "hu": return "hu-HU";
            case "fi": return "fi-FI";
            case "nb":
            case "no": return "nb-NO";
            case "ar": return "ar-SA";
            case "zh": return "zh-CN";
            case "ja": return "ja-JP";
            default: return "en-US";
        }
    }

    /** Next value in the language menu cycle: auto → en → it → … → ja → auto. */
    static String nextLanguage(String cur) {
        if (cur == null || "auto".equals(cur)) return LANGUAGES[0];
        for (int i = 0; i < LANGUAGES.length; i++) {
            if (LANGUAGES[i].equalsIgnoreCase(cur)) return i + 1 < LANGUAGES.length ? LANGUAGES[i + 1] : "auto";
        }
        return "auto";
    }

    /**
     * Wraps a base context with the configured language, UI scale and text scale. The UI scale is
     * computed from the real screen: layouts are designed for a 960dp-wide screen (a 1920x1080 surface
     * at density 320), so any TV gets the same proportions, times 0.9 / 1.0 / 1.12 for small / medium / large.
     */
    static Context wrap(Context base) {
        try {
            LauncherConfig cfg = get(base);
            android.content.res.Configuration conf = new android.content.res.Configuration(base.getResources().getConfiguration());
            android.util.DisplayMetrics dm = base.getResources().getDisplayMetrics();
            int widthPx = Math.max(dm.widthPixels, dm.heightPixels);
            float mult = "small".equals(cfg.uiSize) ? 0.9f : "large".equals(cfg.uiSize) ? 1.12f : 1f;
            int dpi = Math.round(widthPx / 960f * 160f * mult);
            if (dpi >= 120 && dpi <= 960) conf.densityDpi = dpi;
            conf.fontScale = conf.fontScale * cfg.fontScale;
            if (!"auto".equals(cfg.language) && !cfg.language.isEmpty()) {
                java.util.Locale loc = java.util.Locale.forLanguageTag(cfg.language);   // "pt-BR" needs the tag form
                java.util.Locale.setDefault(loc);
                conf.setLocale(loc);
                conf.setLayoutDirection(loc);
            }
            return base.createConfigurationContext(conf);
        } catch (Exception e) {
            return base;
        }
    }

    static File file(Context c) {
        File dir = c.getExternalFilesDir(null);
        if (dir == null) dir = c.getFilesDir();
        return new File(dir, FILE_NAME);
    }

    /** Current config; re-parsed when the JSON file changed since the last call. Never throws. */
    /** "workspaces": {"order"} as workspace numbers: known names once each, home first when left out. */
    static List<Integer> workspaceOrder(JSONObject ws) {
        JSONArray names = ws != null ? ws.optJSONArray("order") : null;
        List<Integer> order = new ArrayList<>();
        if (names == null) {
            for (int n = 1; n <= WORKSPACE_IDS.length; n++) order.add(n);
            return order;
        }
        for (int i = 0; i < names.length(); i++) {
            int n = Arrays.asList(WORKSPACE_IDS).indexOf(names.optString(i).trim().toLowerCase(java.util.Locale.ROOT)) + 1;
            if (n > 0 && !order.contains(n)) order.add(n);
        }
        if (!order.contains(1)) order.add(0, 1);
        return order;
    }

    /** "workspaces": {"names"} by workspace number: known ids only, names cleaned by {@link #workspaceNamePart}. */
    static java.util.Map<Integer, String> workspaceNames(JSONObject ws) {
        JSONObject names = ws != null ? ws.optJSONObject("names") : null;
        java.util.Map<Integer, String> out = new java.util.HashMap<>();
        for (int n = 1; names != null && n <= WORKSPACE_IDS.length; n++) {
            String v = workspaceNamePart(names.optString(WORKSPACE_IDS[n - 1], ""));
            if (!v.isEmpty()) out.put(n, v);
        }
        return out;
    }

    /** A workspace name as typed: control characters dropped, trimmed, at most 12 characters ("" = use the id). */
    static String workspaceNamePart(String raw) {
        String v = raw == null ? "" : raw.replaceAll("\\p{Cntrl}", "").trim();
        return v.length() > 12 ? v.substring(0, 12).trim() : v;
    }

    /** The name shown for workspace {@code n}: its custom name, else its id. */
    String workspaceName(int n) {
        String v = workspaceNames.get(n);
        return v != null ? v : workspaceId(n);
    }

    static String workspaceId(int n) {
        return n >= 1 && n <= WORKSPACE_IDS.length ? WORKSPACE_IDS[n - 1] : "";
    }

    boolean workspaceShown(int n) {
        return workspaceOrder.contains(n);
    }

    /** The workspace at bar position {@code pos} (1-based), or 0 when there is none. */
    int workspaceAt(int pos) {
        return pos >= 1 && pos <= workspaceOrder.size() ? workspaceOrder.get(pos - 1) : 0;
    }

    /** Bar position (1-based) of workspace {@code n}, or 0 when it's hidden. */
    int positionOf(int n) {
        return workspaceOrder.indexOf(n) + 1;
    }

    /** The workspace next to {@code from} in bar order, {@code step} ±1, wrapping around; home when it's hidden. */
    int nextWorkspace(int from, int step) {
        int pos = positionOf(from);
        if (pos == 0) return 1;
        int count = workspaceOrder.size();
        return workspaceOrder.get(((pos - 1 + step) % count + count) % count);
    }

    static synchronized LauncherConfig get(Context c) {
        Context app = c.getApplicationContext();
        File f = file(app);
        long mod = f.isFile() ? f.lastModified() : 0L;
        if (cached != null && cached.sourceModified == mod) return cached;
        JSONObject j = mod != 0L ? readJson(app) : null;
        cached = new LauncherConfig(app, j, mod);
        return cached;
    }

    /** Reads the JSON file as an object (empty when missing or malformed). */
    static JSONObject readJson(Context c) {
        File f = file(c.getApplicationContext());
        if (!f.isFile() || f.length() > 256 * 1024) return new JSONObject();
        try (FileInputStream in = new FileInputStream(f)) {
            byte[] b = new byte[(int) f.length()];
            int n = 0;
            while (n < b.length) {
                int r = in.read(b, n, b.length - n);
                if (r < 0) break;
                n += r;
            }
            return new JSONObject(new String(b, 0, n, StandardCharsets.UTF_8));
        } catch (Exception e) {
            return new JSONObject();
        }
    }

    interface Edit {
        void apply(JSONObject json) throws Exception;
    }

    /**
     * Read-modify-write of omarchytv.json (atomic rename), keeping keys this version doesn't know, so a
     * PC-side plugin and the launcher can edit the same file. Returns the fresh config.
     */
    /** Like {@link #update} but throws, so the Link service can answer 4xx/5xx instead of a silent no-op. */
    static synchronized void updateOrThrow(Context c, Edit edit) throws Exception {
        Context app = c.getApplicationContext();
        JSONObject j = readJson(app);
        if (!j.has("version")) j.put("version", 1);
        edit.apply(j);
        File f = file(app);
        File tmp = new File(f.getParentFile(), FILE_NAME + ".tmp");
        try (java.io.FileOutputStream out = new java.io.FileOutputStream(tmp)) {
            out.write(j.toString(2).getBytes(StandardCharsets.UTF_8));
            out.getFD().sync();
        }
        if (!tmp.renameTo(f)) {
            f.delete();
            if (!tmp.renameTo(f)) throw new java.io.IOException("cannot write " + f);
        }
        cached = null;
    }

    static synchronized LauncherConfig update(Context c, Edit edit) {
        Context app = c.getApplicationContext();
        JSONObject j = readJson(app);
        try {
            if (!j.has("version")) j.put("version", 1);
            edit.apply(j);
            File f = file(app);
            File tmp = new File(f.getParentFile(), FILE_NAME + ".tmp");
            try (java.io.FileOutputStream out = new java.io.FileOutputStream(tmp)) {
                out.write(j.toString(2).getBytes(StandardCharsets.UTF_8));
                out.getFD().sync();
            }
            if (!tmp.renameTo(f)) {
                f.delete();
                tmp.renameTo(f);
            }
        } catch (Exception ignored) {
        }
        cached = null;
        return get(app);
    }

    static JSONArray array(List<String> items) {
        JSONArray a = new JSONArray();
        for (String s : items) a.put(s);
        return a;
    }

    private static List<String> strings(JSONObject j, String key, List<String> fallback) {
        JSONArray a = j != null ? j.optJSONArray(key) : null;
        if (a == null) return fallback;
        List<String> out = new ArrayList<>();
        for (int i = 0; i < a.length(); i++) {
            String s = a.optString(i, "").trim();
            if (!s.isEmpty()) out.add(s);
        }
        return out;
    }

    private static int color(JSONObject o, String key, int fallback) {
        if (o == null || !o.has(key)) return fallback;
        try {
            return Color.parseColor(o.optString(key));
        } catch (Exception e) {
            return fallback;
        }
    }


    /** Lower case, only [a-z0-9._-], at most 16 characters; empty → {@code def}. */
    static String promptPart(String in, String def) {
        StringBuilder b = new StringBuilder();
        String l = in == null ? "" : in.toLowerCase(java.util.Locale.ROOT);
        for (int i = 0; i < l.length() && b.length() < 16; i++) {
            char ch = l.charAt(i);
            if ((ch >= 'a' && ch <= 'z') || (ch >= '0' && ch <= '9') || ch == '.' || ch == '_' || ch == '-') b.append(ch);
        }
        return b.length() == 0 ? def : b.toString();
    }

    /** omarchytv.json "bootScreen": "boot", "wake" or "off"; anything else is "boot". */
    static String bootScreenMode(String v) {
        String m = v == null ? "" : v.trim().toLowerCase(java.util.Locale.ROOT);
        return "wake".equals(m) || "off".equals(m) ? m : "boot";
    }
}
