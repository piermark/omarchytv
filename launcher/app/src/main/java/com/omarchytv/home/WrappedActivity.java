package com.omarchytv.home;

import android.animation.ObjectAnimator;
import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.graphics.Typeface;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

/**
 * v2.24 OmarchyTV Wrapped: the year in a few slides, in the theme's colours. Right / OK: next, Left: back,
 * BACK: close; each slide also moves on by itself after 7 s. The numbers come from {@link Wrapped#summary}, all on
 * the TV. The last slide is made to be photographed and shared.
 */
public final class WrappedActivity extends Activity {
    private final Handler h = new Handler(Looper.getMainLooper());
    private final List<String[]> slides = new ArrayList<>();   // {top, big, bottom}
    private int at;
    private TextView top, big, bottom, dots;
    private LinearLayout col;
    private FireworksView fx;

    static Intent intent(Context c) {
        return new Intent(c, WrappedActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        Theme t = Theme.cur();
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(t.bg);
        fx = new FireworksView(this);
        fx.setPalette(t.accent, t.accent2, t.yellow, t.cyan);
        fx.rate = 0;
        root.addView(fx, new FrameLayout.LayoutParams(-1, -1));
        col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        col.setGravity(Gravity.CENTER);
        top = text(30, t.fg, false);
        big = text(110, t.accent, true);
        bottom = text(30, t.fgBright, false);
        col.addView(top);
        col.addView(big);
        col.addView(bottom);
        root.addView(col, new FrameLayout.LayoutParams(-1, -1, Gravity.CENTER));
        dots = text(22, t.accent2, false);
        FrameLayout.LayoutParams dl = new FrameLayout.LayoutParams(-2, -2, Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL);
        dl.bottomMargin = 48;
        root.addView(dots, dl);
        setContentView(root);
        build(Wrapped.summary(this), t);
        show(0);
    }

    private TextView text(int sp, int color, boolean bold) {
        TextView v = new TextView(this);
        v.setTextSize(sp);
        v.setTextColor(color);
        v.setGravity(Gravity.CENTER);
        v.setTypeface(Typeface.create(Typeface.MONOSPACE, bold ? Typeface.BOLD : Typeface.NORMAL));
        v.setPadding(64, 8, 64, 8);
        return v;
    }

    private void add(String a, String b, String c) {
        slides.add(new String[]{a == null ? "" : a, b == null ? "" : b, c == null ? "" : c});
    }

    private void build(JSONObject s, Theme t) {
        int year = s.optInt("year");
        add("OmarchyTV", String.valueOf(year), getString(R.string.wrapped_title, year));
        JSONArray apps = s.optJSONArray("apps");
        if (s.optLong("appHours") > 0) add(getString(R.string.wrapped_tv), String.valueOf(s.optLong("appHours")), getString(R.string.wrapped_tv_sub));
        if (apps != null && apps.length() > 0) {
            JSONObject first = apps.optJSONObject(0);
            add(getString(R.string.wrapped_top_app), first.optString("label"), getString(R.string.wrapped_hours, first.optInt("hours")));
            if (apps.length() > 1) {
                StringBuilder list = new StringBuilder();
                for (int i = 0; i < apps.length(); i++) {
                    JSONObject a = apps.optJSONObject(i);
                    list.append(i + 1).append(". ").append(a.optString("label")).append("  ").append(a.optInt("hours")).append(" h\n");
                }
                add(getString(R.string.wrapped_top5), "", list.toString().trim());
            }
        }
        if (s.has("pulseHours")) add("Omarchy Pulse", String.valueOf(s.optLong("pulseHours")), getString(R.string.wrapped_pulse));
        else if (s.has("saverHours")) add(getString(R.string.menu_screensaver), String.valueOf(s.optLong("saverHours")), getString(R.string.wrapped_pulse));
        JSONObject th = s.optJSONObject("theme");
        if (th != null) add(getString(R.string.wrapped_theme), th.optString("name"), getString(R.string.wrapped_days, th.optInt("days")));
        StringBuilder more = new StringBuilder();
        if (s.has("casts")) more.append(getString(R.string.wrapped_casts, s.optInt("casts"))).append('\n');
        if (s.has("radio")) more.append(getString(R.string.wrapped_radio, s.optInt("radio"))).append('\n');
        if (s.has("questions")) more.append(getString(R.string.wrapped_questions, s.optInt("questions"))).append('\n');
        if (more.length() > 0) add("", "", more.toString().trim());
        if (slides.size() == 1) add("", "", getString(R.string.wrapped_empty));
        String since = s.optString("since");
        String foot = s.optBoolean("recording") && !since.isEmpty() ? getString(R.string.wrapped_since, since) : "";
        add(getString(R.string.wrapped_title, year), "#OmarchyTV", getString(R.string.wrapped_end) + (foot.isEmpty() ? "" : "\n" + foot));
    }

    private void show(int i) {
        at = Math.max(0, Math.min(i, slides.size() - 1));
        String[] s = slides.get(at);
        top.setText(s[0]);
        big.setText(s[1]);
        big.setTextSize(s[1].length() > 10 ? 72 : 110);
        bottom.setText(s[2]);
        top.setVisibility(s[0].isEmpty() ? android.view.View.GONE : android.view.View.VISIBLE);
        big.setVisibility(s[1].isEmpty() ? android.view.View.GONE : android.view.View.VISIBLE);
        StringBuilder d = new StringBuilder();
        for (int k = 0; k < slides.size(); k++) d.append(k == at ? "● " : "○ ");
        dots.setText(d.toString().trim());
        col.setAlpha(0f);
        col.setTranslationY(40f);
        ObjectAnimator.ofFloat(col, "alpha", 0f, 1f).setDuration(500).start();
        ObjectAnimator.ofFloat(col, "translationY", 40f, 0f).setDuration(500).start();
        boolean last = at == slides.size() - 1;
        fx.rate = last ? 1.5f : 0;
        if (last) fx.start();
        h.removeCallbacksAndMessages(null);
        if (!last) h.postDelayed(() -> show(at + 1), 7000);
    }

    @Override
    public boolean onKeyDown(int k, KeyEvent e) {
        switch (k) {
            case KeyEvent.KEYCODE_DPAD_RIGHT:
            case KeyEvent.KEYCODE_DPAD_CENTER:
            case KeyEvent.KEYCODE_ENTER:
            case KeyEvent.KEYCODE_MEDIA_NEXT:
                if (at < slides.size() - 1) show(at + 1);
                return true;
            case KeyEvent.KEYCODE_DPAD_LEFT:
            case KeyEvent.KEYCODE_MEDIA_PREVIOUS:
                show(at - 1);
                return true;
            default:
                return super.onKeyDown(k, e);
        }
    }

    @Override
    protected void onDestroy() {
        h.removeCallbacksAndMessages(null);
        fx.stop();
        super.onDestroy();
    }
}
