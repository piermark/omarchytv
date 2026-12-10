package com.omarchytv.home.link;

import java.io.IOException;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.Proxy;
import java.net.ProxySelector;
import java.net.SocketAddress;
import java.net.URI;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;

/**
 * v2.24 the network rules that are not Tailscale. Plain Java so the rules are unit-tested.
 *
 * <ul>
 * <li><b>Offline mode</b> ({@code "offline": true}, off by default): OmarchyTV itself reaches nothing outside the house.
 * Every {@link java.net.HttpURLConnection} of the app (weather, radio, updates, Pulse's data, ExoPlayer streams…) goes
 * through {@link Selector}, which sends a request for an internet host to a closed local port, so it fails at once and
 * no DNS name is resolved. WebViews ask {@link #blocked(String)} in shouldInterceptRequest. Allowed: literal LAN,
 * loopback, link-local and tailnet addresses, {@code localhost} and {@code *.local} names.</li>
 * <li><b>WireGuard</b> ({@code "link": {"wireguard": true, "wireguardNets": ["10.6.0.0/24"]}}, off by default): Link
 * also accepts peers from these private networks, e.g. a laptop that comes home through a WireGuard tunnel to the
 * router. Only RFC 1918 / ULA networks, IPv4 /16 or narrower, IPv6 /48 or narrower, at most {@link #MAX_NETS}.</li>
 * </ul>
 */
public final class NetPolicy {
    public static final int MAX_NETS = 4;
    /** Set from omarchytv.json when the config loads. */
    public static volatile boolean offline;
    public static volatile boolean wireguard;
    private static volatile List<byte[][]> wgNets = Collections.emptyList();   // {address, {prefix}}

    private NetPolicy() {
    }

    // ---- offline -----------------------------------------------------------------------------------------------

    /** May the app reach this host? Always yes online; offline only the house (and the tailnet). */
    public static boolean hostAllowed(String host) {
        if (!offline) return true;
        return localHost(host);
    }

    /** A host that never leaves the house: a literal private / loopback / link-local / tailnet address, localhost, *.local. */
    public static boolean localHost(String host) {
        if (host == null || host.isEmpty()) return false;
        String h = host.toLowerCase(Locale.ROOT);
        if (h.startsWith("[") && h.endsWith("]")) h = h.substring(1, h.length() - 1);
        if ("localhost".equals(h) || h.endsWith(".local")) return true;
        byte[] a = literal(h);
        if (a == null) return false;   // a DNS name: never resolved here
        if (a.length == 4) {
            int b0 = a[0] & 0xFF, b1 = a[1] & 0xFF;
            return b0 == 10 || b0 == 127 || (b0 == 172 && (b1 & 0xF0) == 16) || (b0 == 192 && b1 == 168)
                    || (b0 == 169 && b1 == 254) || (b0 == 100 && (b1 & 0xC0) == 64);
        }
        if ((a[0] & 0xFE) == 0xFC) return true;                       // fc00::/7 (ULA, the tailnet's fd7a:…)
        if ((a[0] & 0xFF) == 0xFE && (a[1] & 0xC0) == 0x80) return true;   // fe80::/10
        boolean loop = true;
        for (int i = 0; i < 15; i++) if (a[i] != 0) loop = false;
        return loop && a[15] == 1;
    }

    /** A URL a WebView may not load now (offline and not a house address). data:, blob:, file: and app assets pass. */
    public static boolean blocked(String url) {
        if (!offline || url == null) return false;
        try {
            URI u = new URI(url);
            String s = u.getScheme() == null ? "" : u.getScheme().toLowerCase(Locale.ROOT);
            if (!s.equals("http") && !s.equals("https") && !s.equals("ws") && !s.equals("wss")) return false;
            String host = u.getHost();
            if ("appassets.androidplatform.net".equals(host)) return false;   // local assets served by the app itself
            return !localHost(host);
        } catch (Exception e) {
            return true;
        }
    }

    /** IPv4 / IPv6 literal bytes, or null for a name. Never does a DNS lookup. */
    static byte[] literal(String h) {
        if (h == null || h.isEmpty()) return null;
        if (h.matches("^[0-9]{1,3}(\\.[0-9]{1,3}){3}$")) {
            String[] p = h.split("\\.");
            byte[] out = new byte[4];
            for (int i = 0; i < 4; i++) {
                int v = Integer.parseInt(p[i]);
                if (v > 255) return null;
                out[i] = (byte) v;
            }
            return out;
        }
        if (h.indexOf(':') >= 0 && h.matches("^[0-9a-fA-F:.%a-z0-9]+$")) {
            try {
                String bare = h.indexOf('%') >= 0 ? h.substring(0, h.indexOf('%')) : h;
                return InetAddress.getByName(bare).getAddress();   // a literal: parsed, not resolved
            } catch (Exception e) {
                return null;
            }
        }
        return null;
    }

    /**
     * Installed once at start (OmarchyApp). Online it changes nothing; offline an internet host gets a proxy on a
     * closed local port, so the request fails fast without resolving the name.
     */
    public static final class Selector extends ProxySelector {
        static final Proxy DEAD = new Proxy(Proxy.Type.HTTP, InetSocketAddress.createUnresolved("127.0.0.1", 9));
        private final ProxySelector base;

        public Selector(ProxySelector base) {
            this.base = base;
        }

        @Override
        public List<Proxy> select(URI uri) {
            if (uri != null && offline && !localHost(uri.getHost())) return Collections.singletonList(DEAD);
            if (base != null) return base.select(uri);
            return Collections.singletonList(Proxy.NO_PROXY);
        }

        @Override
        public void connectFailed(URI uri, SocketAddress sa, IOException ioe) {
            if (base != null && !(offline && uri != null && !localHost(uri.getHost()))) base.connectFailed(uri, sa, ioe);
        }
    }

    // ---- WireGuard ---------------------------------------------------------------------------------------------

    /** Parses "10.6.0.0/24" or "fd42::/64": a private network of the allowed size, or null. */
    public static byte[][] parseNet(String cidr) {
        if (cidr == null) return null;
        String s = cidr.trim();
        int slash = s.indexOf('/');
        if (slash <= 0) return null;
        byte[] a = literal(s.substring(0, slash).toLowerCase(Locale.ROOT));
        int bits;
        try {
            bits = Integer.parseInt(s.substring(slash + 1));
        } catch (NumberFormatException e) {
            return null;
        }
        if (a == null) return null;
        if (a.length == 4) {
            int b0 = a[0] & 0xFF, b1 = a[1] & 0xFF;
            boolean priv = b0 == 10 || (b0 == 172 && (b1 & 0xF0) == 16) || (b0 == 192 && b1 == 168);
            if (!priv || bits < 16 || bits > 32) return null;
        } else {
            if ((a[0] & 0xFE) != 0xFC || bits < 48 || bits > 128) return null;
            if ((a[0] & 0xFF) == 0xFD && (a[1] & 0xFF) == 0x7A && (a[2] & 0xFF) == 0x11 && (a[3] & 0xFF) == 0x5C) return null;   // the tailnet's own
        }
        if ((a.length == 4 && (a[0] & 0xFF) == 100 && (a[1] & 0xC0) == 64)) return null;   // never the tailnet range
        return new byte[][]{a, {(byte) bits}};
    }

    /** The canonical text of a parsed network ("10.6.0.0/24"). */
    public static String text(byte[][] net) {
        byte[] a = net[0].clone();
        int bits = net[1][0] & 0xFF;
        for (int i = 0, b = bits; i < a.length; i++, b -= 8) {
            if (b >= 8) continue;
            a[i] = (byte) (b <= 0 ? 0 : a[i] & ((0xFF << (8 - b)) & 0xFF));
        }
        try {
            String h = InetAddress.getByAddress(a).getHostAddress();
            return h + "/" + bits;
        } catch (Exception e) {
            return "?";
        }
    }

    /** Valid, de-duplicated networks from a list (bad entries are dropped), at most {@link #MAX_NETS}. */
    public static List<byte[][]> parseNets(List<String> in) {
        List<byte[][]> out = new ArrayList<>();
        List<String> seen = new ArrayList<>();
        for (int i = 0; in != null && i < in.size() && out.size() < MAX_NETS; i++) {
            byte[][] n = parseNet(in.get(i));
            if (n == null) continue;
            String t = text(n);
            if (seen.contains(t)) continue;
            seen.add(t);
            out.add(n);
        }
        return out;
    }

    public static void setWireGuard(boolean on, List<String> nets) {
        wgNets = Collections.unmodifiableList(parseNets(nets));
        wireguard = on;
    }

    public static List<String> wireGuardNets() {
        List<String> out = new ArrayList<>();
        for (byte[][] n : wgNets) out.add(text(n));
        return out;
    }

    /** A peer from one of the WireGuard networks, and only with the switch on. */
    public static boolean wireGuardPeer(InetAddress peer) {
        if (!wireguard || peer == null) return false;
        byte[] p = Tailnet.unmap(peer.getAddress());
        for (byte[][] n : wgNets) if (Tailnet.samePrefix(n[0], n[1][0] & 0xFF, p)) return true;
        return false;
    }
}
