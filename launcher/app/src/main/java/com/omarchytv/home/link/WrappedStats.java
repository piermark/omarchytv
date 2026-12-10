package com.omarchytv.home.link;

import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Iterator;
import java.util.List;

/**
 * v2.24 OmarchyTV Wrapped: the year's own counters, kept on the TV only (omarchytv-wrapped prefs, one JSON per year)
 * while "Wrapped: keep this year's summary" is on (on by default since 2.24). Plain Java so it is unit-tested. Nothing here is
 * ever sent anywhere unless the paired PC asks (GET /v1/wrapped).
 *
 * <p>{"year": 2026, "since": "2026-12-11", "pulseMs", "saverMs", "casts", "radio", "questions", "themes": {name: days},
 * "days": "2026-12-11,2026-12-12…" (the last day a theme was counted, so a theme counts once a day)}
 */
public final class WrappedStats {
    private JSONObject o;

    public WrappedStats(String json, int year, String today) {
        JSONObject in = null;
        try {
            in = json == null || json.isEmpty() ? null : new JSONObject(json);
        } catch (JSONException ignored) {
        }
        if (in == null || in.optInt("year") != year) {
            in = new JSONObject();
            try {
                in.put("year", year).put("since", today).put("themes", new JSONObject());
            } catch (JSONException ignored) {
            }
        }
        o = in;
    }

    public String json() {
        return o.toString();
    }

    public void add(String key, long n) {
        try {
            o.put(key, o.optLong(key, 0) + Math.max(0, n));
        } catch (JSONException ignored) {
        }
    }

    /** The theme on screen today: counted once per day. */
    public void themeSeen(String theme, String today) {
        if (theme == null || theme.isEmpty()) return;
        String t = theme.length() > 40 ? theme.substring(0, 40) : theme;
        try {
            JSONObject seen = o.optJSONObject("seen");
            if (seen == null) o.put("seen", seen = new JSONObject());
            if (today.equals(seen.optString(t))) return;
            seen.put(t, today);
            JSONObject th = o.optJSONObject("themes");
            if (th == null) o.put("themes", th = new JSONObject());
            th.put(t, th.optInt(t, 0) + 1);
        } catch (JSONException ignored) {
        }
    }

    public long get(String key) {
        return o.optLong(key, 0);
    }

    public String since() {
        return o.optString("since", "");
    }

    /** Themes by days, most first: [{name, days}]. */
    public List<String[]> themes() {
        List<String[]> out = new ArrayList<>();
        JSONObject th = o.optJSONObject("themes");
        if (th == null) return out;
        for (Iterator<String> it = th.keys(); it.hasNext(); ) {
            String k = it.next();
            out.add(new String[]{k, String.valueOf(th.optInt(k))});
        }
        Collections.sort(out, (a, b) -> Integer.parseInt(b[1]) - Integer.parseInt(a[1]));
        return out;
    }
}
