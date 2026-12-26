package com.omarchytv.home;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.KeyEvent;
import android.view.WindowManager;
import android.widget.FrameLayout;

import org.json.JSONArray;
import org.json.JSONObject;

/**
 * v2.24 OmarchyTV Wrapped: the year in a few slides ({@link WrappedView}), in the theme's colours. Right / OK: next,
 * Left: back, BACK: close; each slide also moves on by itself after 7 s. The numbers come from
 * {@link Wrapped#summary}, all on the TV. The last slide, with fireworks, is made to be photographed and shared.
 */
public final class WrappedActivity extends Activity {
    private final Handler h = new Handler(Looper.getMainLooper());
    private WrappedView view;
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
        view = new WrappedView(this);
        root.addView(view, new FrameLayout.LayoutParams(-1, -1));
        fx = new FireworksView(this);
        fx.setPalette(t.accent, t.accent2, t.yellow, t.cyan);
        fx.rate = 0;
        fx.setAlpha(0.55f);   // over the last card: festive, the text still reads
        root.addView(fx, new FrameLayout.LayoutParams(-1, -1));
        setContentView(root);
        build(Wrapped.summary(this));
        show(0);
    }

    private WrappedView.Slide slide(int kind, String top, String big, String bottom) {
        WrappedView.Slide s = new WrappedView.Slide(kind);
        s.top = top == null ? "" : top;
        s.big = big == null ? "" : big;
        s.bottom = bottom == null ? "" : bottom;
        view.slides.add(s);
        return s;
    }

    private void build(JSONObject s) {
        int year = s.optInt("year");
        slide(WrappedView.TITLE, "OmarchyTV", String.valueOf(year), getString(R.string.wrapped_title, year));
        long tvHours = s.optLong("appHours");
        if (tvHours > 0) slide(WrappedView.NUMBER, getString(R.string.wrapped_tv), "", getString(R.string.wrapped_tv_sub)).value = tvHours;
        JSONArray apps = s.optJSONArray("apps");
        if (apps != null && apps.length() > 0) {
            JSONObject first = apps.optJSONObject(0);
            slide(WrappedView.TITLE, getString(R.string.wrapped_top_app), first.optString("label"),
                    getString(R.string.wrapped_hours, first.optInt("hours")));
            if (apps.length() > 1) {
                WrappedView.Slide bars = slide(WrappedView.BARS, getString(R.string.wrapped_top5), "", "");
                for (int i = 0; i < apps.length() && i < 5; i++) {
                    JSONObject a = apps.optJSONObject(i);
                    bars.labels.add(a.optString("label"));
                    bars.values.add((long) a.optInt("hours"));
                }
            }
        }
        if (s.has("pulseHours")) slide(WrappedView.NUMBER, "Omarchy Pulse", "", getString(R.string.wrapped_pulse)).value = s.optLong("pulseHours");
        else if (s.has("saverHours")) slide(WrappedView.NUMBER, getString(R.string.menu_screensaver), "", getString(R.string.wrapped_pulse)).value = s.optLong("saverHours");
        JSONObject th = s.optJSONObject("theme");
        if (th != null) slide(WrappedView.THEME, getString(R.string.wrapped_theme), th.optString("name"), getString(R.string.wrapped_days, th.optInt("days")));
        WrappedView.Slide trio = new WrappedView.Slide(WrappedView.TRIO);
        String[][] keys = {{"casts", String.valueOf(R.string.wrapped_casts)}, {"radio", String.valueOf(R.string.wrapped_radio)},
                {"questions", String.valueOf(R.string.wrapped_questions)}};
        for (String[] k : keys) {
            if (!s.has(k[0])) continue;
            String n = String.valueOf(s.optInt(k[0]));
            String label = getString(Integer.parseInt(k[1]), s.optInt(k[0])).replace(n, "").replaceAll("\\s+", " ").trim();   // the number is drawn big
            trio.labels.add(label);
            trio.values.add(s.optLong(k[0]));
        }
        if (!trio.values.isEmpty()) view.slides.add(trio);
        if (view.slides.size() == 1) slide(WrappedView.TEXT, "", "", getString(R.string.wrapped_empty));
        WrappedView.Slide end = slide(WrappedView.END, getString(R.string.wrapped_title, year), "#OmarchyTV", getString(R.string.wrapped_end));
        if (tvHours > 0) end.labels.add(tvHours + " · " + getString(R.string.wrapped_tv_sub));
        if (apps != null && apps.length() > 0) end.labels.add("★ " + apps.optJSONObject(0).optString("label"));
        if (th != null) end.labels.add("◆ " + th.optString("name"));
        String since = s.optString("since");
        if (s.optBoolean("recording") && !since.isEmpty()) end.labels.add(getString(R.string.wrapped_since, since));
        end.qr = com.omarchytv.home.link.QrEncoder.encode(shareUrl(s, year, apps, th));
        end.qrLabel = getString(R.string.wrapped_scan);
    }

    /** An X "post" link with the summary as text: the phone that scans it opens X with the post ready to edit. */
    String shareUrl(JSONObject s, int year, JSONArray apps, JSONObject th) {
        StringBuilder t = new StringBuilder(getString(R.string.wrapped_share, year));
        if (s.optLong("appHours") > 0) t.append(" · ").append(s.optLong("appHours")).append(" h");
        if (apps != null && apps.length() > 0) t.append(" · ★ ").append(apps.optJSONObject(0).optString("label"));
        if (th != null) t.append(" · ◆ ").append(th.optString("name"));
        if (s.has("pulseHours")) t.append(" · Pulse ").append(s.optLong("pulseHours")).append(" h");
        if (s.has("casts")) t.append(" · ").append(s.optLong("casts")).append(" casts");
        t.append("\n#OmarchyTV github.com/piermark/omarchytv");
        try {
            return "https://x.com/intent/tweet?text=" + java.net.URLEncoder.encode(t.toString(), "UTF-8").replace("+", "%20");
        } catch (java.io.UnsupportedEncodingException e) {
            return "https://x.com/intent/tweet?text=%23OmarchyTV";
        }
    }

    private void show(int i) {
        view.show(i);
        boolean last = view.at == view.slides.size() - 1;
        fx.rate = last ? 1.0f : 0;
        if (last && !LightMode.active(this)) fx.start();   // automatic light mode on a 1 GB TV
        h.removeCallbacksAndMessages(null);
        if (!last) h.postDelayed(() -> show(view.at + 1), WrappedView.SLIDE_MS);
    }

    @Override
    public boolean onKeyDown(int k, KeyEvent e) {
        switch (k) {
            case KeyEvent.KEYCODE_DPAD_RIGHT:
            case KeyEvent.KEYCODE_DPAD_CENTER:
            case KeyEvent.KEYCODE_ENTER:
            case KeyEvent.KEYCODE_MEDIA_NEXT:
                if (view.at < view.slides.size() - 1) show(view.at + 1);
                return true;
            case KeyEvent.KEYCODE_DPAD_LEFT:
            case KeyEvent.KEYCODE_MEDIA_PREVIOUS:
                show(view.at - 1);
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
