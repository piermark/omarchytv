package com.omarchytv.home;

import android.app.AppOpsManager;
import android.app.usage.UsageStats;
import android.app.usage.UsageStatsManager;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.os.Process;

import com.omarchytv.home.link.WrappedStats;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * v2.24 OmarchyTV Wrapped, computed on the TV. The apps come from Android's own usage stats (when OmarchyTV has usage
 * access); Pulse, the screensaver, themes, casts, Radiomarchy and agent questions come from {@link WrappedStats},
 * which counts only while "Wrapped: keep this year's summary" is on (on by default; Settings turns it off). Nothing leaves the TV unless the
 * paired PC asks for it (omarchy-link wrapped).
 */
final class Wrapped {
    private static final String PREFS = "omarchytv-wrapped";

    private Wrapped() {
    }

    static int year() {
        return Calendar.getInstance().get(Calendar.YEAR);
    }

    static String today() {
        Calendar c = Calendar.getInstance();
        return String.format(Locale.ROOT, "%04d-%02d-%02d", c.get(Calendar.YEAR), c.get(Calendar.MONTH) + 1, c.get(Calendar.DAY_OF_MONTH));
    }

    private static synchronized void edit(Context c, java.util.function.Consumer<WrappedStats> f) {
        if (c == null || !LauncherConfig.get(c).wrapped) return;
        SharedPreferences p = c.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        WrappedStats s = new WrappedStats(p.getString("stats", null), year(), today());
        f.accept(s);
        p.edit().putString("stats", s.json()).apply();
    }

    static void add(Context c, String key, long n) {
        edit(c, s -> s.add(key, n));
    }

    static void theme(Context c) {
        String name = Theme.cur().name;
        edit(c, s -> s.themeSeen(name, today()));
    }

    static WrappedStats stats(Context c) {
        SharedPreferences p = c.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        return new WrappedStats(p.getString("stats", null), year(), today());
    }

    static boolean usageAccess(Context c) {
        try {
            AppOpsManager ops = (AppOpsManager) c.getSystemService(Context.APP_OPS_SERVICE);
            @SuppressWarnings("deprecation")
            int m = ops.checkOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), c.getPackageName());
            return m == AppOpsManager.MODE_ALLOWED;
        } catch (RuntimeException e) {
            return false;
        }
    }

    private static long hours(long ms) {
        return Math.round(ms / 3_600_000.0);
    }

    /** The summary the slides and GET /v1/wrapped show. Only real numbers: a part with no data is left out. */
    static JSONObject summary(Context c) {
        JSONObject o = new JSONObject();
        try {
            int year = year();
            o.put("year", year);
            boolean usage = usageAccess(c);
            o.put("usage", usage);
            if (usage) {
                Calendar begin = Calendar.getInstance();
                begin.set(year, Calendar.JANUARY, 1, 0, 0, 0);
                UsageStatsManager um = (UsageStatsManager) c.getSystemService(Context.USAGE_STATS_SERVICE);
                Map<String, UsageStats> all = um == null ? null : um.queryAndAggregateUsageStats(begin.getTimeInMillis(), System.currentTimeMillis());
                List<long[]> rank = new ArrayList<>();
                List<String> pkgs = new ArrayList<>();
                long total = 0, home = 0;
                PackageManager pm = c.getPackageManager();
                for (Map.Entry<String, UsageStats> e : all == null ? new java.util.HashMap<String, UsageStats>().entrySet() : all.entrySet()) {
                    long ms = e.getValue().getTotalTimeInForeground();
                    if (ms < 60_000) continue;
                    String pkg = e.getKey();
                    if (pkg.equals(c.getPackageName())) {
                        home += ms;
                        continue;
                    }
                    if (pm.getLeanbackLaunchIntentForPackage(pkg) == null && pm.getLaunchIntentForPackage(pkg) == null) continue;   // system parts
                    total += ms;
                    pkgs.add(pkg);
                    rank.add(new long[]{ms, pkgs.size() - 1});
                }
                rank.sort((a, b) -> Long.compare(b[0], a[0]));
                JSONArray apps = new JSONArray();
                for (int i = 0; i < rank.size() && i < 5; i++) {
                    String pkg = pkgs.get((int) rank.get(i)[1]);
                    String label;
                    try {
                        label = String.valueOf(pm.getApplicationLabel(pm.getApplicationInfo(pkg, 0)));
                    } catch (Exception ex) {
                        label = pkg;
                    }
                    apps.put(new JSONObject().put("label", label).put("hours", hours(rank.get(i)[0])));
                }
                o.put("apps", apps).put("appHours", hours(total)).put("homeHours", hours(home));
            }
            boolean rec = LauncherConfig.get(c).wrapped;
            WrappedStats s = stats(c);
            o.put("recording", rec).put("since", s.since());
            if (s.get("pulseMs") > 0) o.put("pulseHours", Math.max(1, hours(s.get("pulseMs"))));
            if (s.get("saverMs") > 0) o.put("saverHours", Math.max(1, hours(s.get("saverMs"))));
            for (String k : new String[]{"casts", "radio", "questions"}) if (s.get(k) > 0) o.put(k, s.get(k));
            List<String[]> th = s.themes();
            if (!th.isEmpty()) o.put("theme", new JSONObject().put("name", th.get(0)[0]).put("days", Integer.parseInt(th.get(0)[1])))
                    .put("themes", th.size());
        } catch (Exception ignored) {
        }
        return o;
    }
}
