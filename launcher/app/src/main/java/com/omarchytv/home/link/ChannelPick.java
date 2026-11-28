package com.omarchytv.home.link;

import org.json.JSONArray;
import org.json.JSONObject;

/**
 * v2.23 picking a TV channel from the listings ({id, number, name, input}): by id, by the number shown on the remote
 * ("5", "5-1", "5.1" match each other), or one step from the current channel, wrapping around. Pure, tested on the JVM.
 */
public final class ChannelPick {
    private ChannelPick() {
    }

    /** A label from the TV for the PC: printable, cut to n characters. */
    public static String clean(String s, int n) {
        return LinkServer.printable(s == null ? "" : s, n);
    }

    static String norm(String n) {
        return n == null ? "" : n.trim().replace('.', '-');
    }

    /** The channel's index in the list, or -1. */
    public static int pick(JSONArray channels, JSONObject b, long currentId) {
        if (channels == null || channels.length() == 0) return -1;
        if (b.has("id")) {
            long id = b.optLong("id", -1);
            for (int i = 0; i < channels.length(); i++) if (channels.optJSONObject(i).optLong("id") == id) return i;
            return -1;
        }
        if (b.has("number")) {
            String want = norm(String.valueOf(b.opt("number")));
            for (int i = 0; i < channels.length(); i++) if (norm(channels.optJSONObject(i).optString("number")).equals(want)) return i;
            if (!want.contains("-")) {   // "5" also finds "5-1" when there is no plain 5
                for (int i = 0; i < channels.length(); i++) if (norm(channels.optJSONObject(i).optString("number")).startsWith(want + "-")) return i;
            }
            return -1;
        }
        int step = b.optInt("step", 0), n = channels.length();
        for (int i = 0; i < n; i++) if (channels.optJSONObject(i).optLong("id") == currentId) return ((i + step) % n + n) % n;
        return -2;   // no current channel to step from
    }
}
