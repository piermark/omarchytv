package com.omarchytv.home;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.speech.tts.TextToSpeech;
import android.view.KeyEvent;
import android.view.WindowManager;
import android.widget.FrameLayout;

import java.util.Calendar;
import java.util.Locale;

/**
 * v2.24 New Year on the TV: the last minute counted down (the last ten seconds read aloud), then fireworks in the
 * theme's colours, "Happy 2027!" and, when Ambilight / lights are on, the room's lights flash with it. Opened by
 * {@link NewYear} at 23:59 (setting on) or by the PC (omarchy-link newyear, synced to the PC's clock). Any key closes it.
 */
public final class NewYearActivity extends Activity {
    static final String EXTRA_IN_MS = "in_ms";
    static final String EXTRA_TITLE = "event_title";
    private String customTitle;
    private float totalSec = 60f;
    private final Handler h = new Handler(Looper.getMainLooper());
    private long targetAt;   // SystemClock.elapsedRealtime() of midnight
    private FireworksView fx;
    private TextToSpeech tts;
    private boolean ttsReady, celebrated;
    private int lastSpoken = -1;
    private int year;

    static Intent intent(Context c, long inMs) {
        return new Intent(c, NewYearActivity.class).putExtra(EXTRA_IN_MS, inMs)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
    }

    /** Custom event countdown reusing the New Year sky, ring and fireworks. */
    static Intent eventIntent(Context c, String title, long inMs) {
        return intent(c, inMs).putExtra(EXTRA_TITLE, title == null ? "" : title.trim());
    }

    private NewYearView skyView, front;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        Theme t = Theme.cur();
        FrameLayout root = new FrameLayout(this);
        skyView = new NewYearView(this, true);
        root.addView(skyView, new FrameLayout.LayoutParams(-1, -1));
        fx = new FireworksView(this);
        fx.setPalette(t.accent, t.accent2, t.red, t.yellow, t.green, t.cyan);
        fx.rate = 0;
        root.addView(fx, new FrameLayout.LayoutParams(-1, -1));
        front = new NewYearView(this, false);
        root.addView(front, new FrameLayout.LayoutParams(-1, -1));
        setContentView(root);
        setTarget(getIntent());
        tts = new TextToSpeech(this, s -> {
            ttsReady = s == TextToSpeech.SUCCESS;
            if (ttsReady) tts.setLanguage(Locale.getDefault());
        });
        h.post(tick);
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        if (!celebrated) setTarget(i);   // the PC's clock, a few seconds later: follow it
    }

    private void setTarget(Intent i) {
        String t = i.getStringExtra(EXTRA_TITLE);
        customTitle = t != null && !t.trim().isEmpty() ? t.trim() : null;
        long in = i.getLongExtra(EXTRA_IN_MS, -1);
        if (in < 0) in = NewYear.msToMidnight(System.currentTimeMillis());
        long cap = customTitle != null ? EventCountdown.MAX_MS : 3_600_000L;
        long clamped = Math.max(0, Math.min(in, cap));
        targetAt = SystemClock.elapsedRealtime() + clamped;
        totalSec = Math.max(60f, clamped / 1000f);
        year = yearAt(System.currentTimeMillis() + clamped);
    }

    /** The year that starts at this midnight: on 1 January it is that year; before (a test), the next one. */
    static int yearAt(long midnight) {
        Calendar cal = Calendar.getInstance();
        cal.setTimeInMillis(midnight);
        int y = cal.get(Calendar.YEAR);
        boolean newYearsDay = cal.get(Calendar.MONTH) == Calendar.JANUARY && cal.get(Calendar.DAY_OF_MONTH) == 1;
        return newYearsDay ? y : y + 1;
    }

    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            long leftMs = targetAt - SystemClock.elapsedRealtime();
            float left = leftMs / 1000f;
            skyView.left = left;
            front.left = left;
            front.year = year;
            front.totalSec = totalSec;
            if (customTitle != null) {
                front.bigLabel = customTitle;
                front.to = customTitle;
                front.happy = getString(R.string.countdown_done);
            } else {
                front.bigLabel = "";
                front.to = getString(R.string.newyear_to, year);
                front.happy = getString(R.string.newyear_happy, year);
            }
            if (leftMs > 0) {
                int s = (int) Math.ceil(leftMs / 1000.0);
                if (s <= 10 && s != lastSpoken && ttsReady) {
                    lastSpoken = s;
                    tts.speak(String.valueOf(s), TextToSpeech.QUEUE_FLUSH, null, "ny" + s);
                }
                h.postDelayed(this, 100);
                return;
            }
            if (!celebrated) celebrate();
            if (SystemClock.elapsedRealtime() - targetAt > 120_000) finish();   // two minutes of party, then back
            else h.postDelayed(this, 1000);
        }
    };

    private void celebrate() {
        celebrated = true;
        front.celebrate();
        fx.rate = 2.5f;
        if (!LightMode.active(this)) fx.start();   // automatic light mode on a 1 GB TV
        if (ttsReady) tts.speak(customTitle != null ? customTitle : getString(R.string.newyear_happy, year), TextToSpeech.QUEUE_FLUSH, null, "ny0");
        NewYear.flashLights(this);
        h.postDelayed(() -> fx.rate = 1.2f, 30_000);
    }

    @Override
    public boolean onKeyDown(int k, KeyEvent e) {
        finish();
        return true;
    }

    @Override
    protected void onDestroy() {
        h.removeCallbacksAndMessages(null);
        fx.stop();
        if (tts != null) tts.shutdown();
        super.onDestroy();
    }
}
