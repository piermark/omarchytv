package com.omarchytv.home;

import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;

import java.util.Calendar;

/**
 * v2.24 New Year countdown (setting "newYear", off by default). At 23:59:00 on 31 December the launcher opens
 * {@link NewYearActivity}; the PC can also open it, synced to its own clock (POST /v1/newyear). Checked once an
 * hour while the launcher runs: nothing is scheduled outside the last day of the year.
 */
final class NewYear {
    private static final String TAG = "OmarchyNewYear";
    private static final Handler H = new Handler(Looper.getMainLooper());
    @android.annotation.SuppressLint("StaticFieldLeak")   // the application context only
    private static Context app;
    private static int shownForYear;

    private NewYear() {
    }

    /** Milliseconds from {@code now} to the next local midnight of 1 January. */
    static long msToMidnight(long now) {
        Calendar c = Calendar.getInstance();
        c.setTimeInMillis(now);
        c.set(Calendar.MONTH, Calendar.JANUARY);
        c.set(Calendar.DAY_OF_MONTH, 1);
        c.set(Calendar.HOUR_OF_DAY, 0);
        c.set(Calendar.MINUTE, 0);
        c.set(Calendar.SECOND, 0);
        c.set(Calendar.MILLISECOND, 0);
        c.add(Calendar.YEAR, 1);
        return c.getTimeInMillis() - now;
    }

    /** When to open the countdown, as a delay from now (ms), or -1: not today, or too late. */
    static long openIn(long now, boolean on) {
        if (!on) return -1;
        long left = msToMidnight(now);
        if (left > 26 * 3_600_000L) return -1;
        long open = left - 60_000L;   // the last minute
        if (open < -5_000L) return left > 0 ? 0 : -1;   // started late (TV switched on at 23:59:30): open now
        return Math.max(0, open);
    }

    static void init(Context c) {
        app = c.getApplicationContext();
        H.removeCallbacks(check);
        H.post(check);
    }

    private static final Runnable check = new Runnable() {
        @Override
        public void run() {
            H.removeCallbacks(open);
            long now = System.currentTimeMillis();
            long in = openIn(now, app != null && LauncherConfig.get(app).newYear);
            if (in >= 0 && in < 3_600_000L) H.postDelayed(open, in);
            H.postDelayed(this, in >= 0 && in < 3_600_000L ? in + 5 * 60_000L : 3_600_000L);
        }
    };

    private static final Runnable open = () -> show(app, -1);

    /** Opens the countdown (inMs: to midnight; -1 = by this TV's clock). Once per year from the schedule. */
    /**
     * The PC's midnight is not always the TV's (a PC abroad, on the tailnet or a WireGuard tunnel). The PC's countdown
     * is used only when it agrees with this TV's own local midnight within 2 minutes (then the PC's clock gives a
     * second-exact start); otherwise the TV's own midnight, when that is within the hour; else nothing (-1).
     */
    static long chooseIn(long pcIn, long ownIn) {
        if (pcIn >= 0 && Math.abs(pcIn - ownIn) <= 120_000L) return pcIn;
        if (ownIn > 0 && ownIn <= 3_600_000L) return ownIn;
        return -1;
    }

    /** POST /v1/newyear: {@code midnight} = the PC's 23:59 call (checked against this TV's time zone); else a test. */
    static boolean fromPc(Context c, long inMs, boolean midnight) {
        long in = midnight ? chooseIn(inMs, msToMidnight(System.currentTimeMillis())) : inMs;
        if (in < 0) {
            Log.i(TAG, "the PC's midnight is not this TV's: the TV keeps its own");
            return false;
        }
        show(c, in);
        return true;
    }

    static void show(Context c, long inMs) {
        if (c == null) return;
        long now = System.currentTimeMillis();
        long in = inMs >= 0 ? inMs : msToMidnight(now);
        Calendar cal = Calendar.getInstance();
        cal.setTimeInMillis(now + in);
        int year = cal.get(Calendar.YEAR);
        if (inMs < 0 && shownForYear == year) return;
        shownForYear = year;
        try {
            c.startActivity(NewYearActivity.intent(c, in));
        } catch (RuntimeException e) {
            Log.w(TAG, "open: " + e);
        }
    }

    /** At midnight: a few flashes in party colours on the lights the person already has on, then the theme again. */
    static void flashLights(Context c) {
        LauncherConfig cfg = LauncherConfig.get(c);
        if ("off".equals(cfg.ambilightMode)) return;
        Theme t = Theme.cur();
        int[] seq = {t.accent, t.yellow, t.red, t.accent2, t.green, t.cyan, t.accent, t.yellow};
        Context a = c.getApplicationContext();
        for (int i = 0; i < seq.length; i++) {
            final int col = seq[i];
            H.postDelayed(() -> com.omarchytv.home.lights.Lights.push(a, col, col, t.bg, 100, false), i * 900L);
        }
        H.postDelayed(() -> AmbilightController.syncTheme(a), seq.length * 900L + 1500);
    }
}
