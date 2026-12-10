package com.omarchytv.home;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.graphics.Typeface;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.speech.tts.TextToSpeech;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.util.Calendar;
import java.util.Locale;

/**
 * v2.24 New Year on the TV: the last minute counted down (the last ten seconds read aloud), then fireworks in the
 * theme's colours, "Happy 2027!" and, when Ambilight / lights are on, the room's lights flash with it. Opened by
 * {@link NewYear} at 23:59 (setting on) or by the PC (omarchy-link newyear, synced to the PC's clock). Any key closes it.
 */
public final class NewYearActivity extends Activity {
    static final String EXTRA_IN_MS = "in_ms";
    private final Handler h = new Handler(Looper.getMainLooper());
    private long targetAt;   // SystemClock.elapsedRealtime() of midnight
    private TextView big, small;
    private FireworksView fx;
    private TextToSpeech tts;
    private boolean ttsReady, celebrated;
    private int lastSpoken = -1;
    private int year;

    static Intent intent(Context c, long inMs) {
        return new Intent(c, NewYearActivity.class).putExtra(EXTRA_IN_MS, inMs)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        Theme t = Theme.cur();
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(t.bg);
        fx = new FireworksView(this);
        fx.setPalette(t.accent, t.accent2, t.red, t.yellow, t.green, t.cyan);
        fx.rate = 0;
        root.addView(fx, new FrameLayout.LayoutParams(-1, -1));
        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        col.setGravity(Gravity.CENTER);
        big = new TextView(this);
        big.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
        big.setTextColor(t.accent);
        big.setGravity(Gravity.CENTER);
        small = new TextView(this);
        small.setTypeface(Typeface.MONOSPACE);
        small.setTextColor(t.fgBright);
        small.setGravity(Gravity.CENTER);
        small.setTextSize(28);
        col.addView(big);
        col.addView(small);
        root.addView(col, new FrameLayout.LayoutParams(-1, -1, Gravity.CENTER));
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
        long in = i.getLongExtra(EXTRA_IN_MS, -1);
        if (in < 0) in = NewYear.msToMidnight(System.currentTimeMillis());
        targetAt = SystemClock.elapsedRealtime() + Math.max(0, Math.min(in, 3_600_000L));
        year = yearAt(System.currentTimeMillis() + in);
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
            long left = targetAt - SystemClock.elapsedRealtime();
            if (left > 0) {
                int s = (int) Math.ceil(left / 1000.0);
                if (s <= 10) {
                    big.setTextSize(220);
                    big.setText(String.valueOf(s));
                    small.setText("");
                    if (s != lastSpoken && ttsReady) {
                        lastSpoken = s;
                        tts.speak(String.valueOf(s), TextToSpeech.QUEUE_FLUSH, null, "ny" + s);
                    }
                } else {
                    big.setTextSize(140);
                    big.setText(String.format(Locale.ROOT, "%02d:%02d", s / 60, s % 60));
                    small.setText(getString(R.string.newyear_to, year));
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
        big.setTextSize(200);
        big.setText(String.valueOf(year));
        small.setText(getString(R.string.newyear_happy, year));
        fx.rate = 2.5f;
        fx.start();
        if (ttsReady) tts.speak(getString(R.string.newyear_happy, year), TextToSpeech.QUEUE_FLUSH, null, "ny0");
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
