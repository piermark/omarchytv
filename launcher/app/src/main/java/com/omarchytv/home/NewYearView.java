package com.omarchytv.home;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.os.SystemClock;
import android.view.View;

import java.util.Locale;
import java.util.Random;

/**
 * v2.24 the New Year screen, drawn natively in the theme's colours, in two layers around {@link FireworksView}:
 * the sky (gradient, twinkling stars, a city skyline with lit windows) under the fireworks, and the countdown over
 * them (the last minute on a ring, the last ten seconds as one big glowing digit that beats every second, then a
 * flash and the new year in the theme's gradient). About 30 fps.
 */
final class NewYearView extends View {
    private final boolean sky;
    private final Theme t;
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG), txt = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Random rnd = new Random(2027);
    private float[] stars = new float[0];
    private Path skyline;
    private float[][] windows = new float[0][];
    /** Seconds to midnight (negative after it). */
    float left = 60;
    float totalSec = 60;
    int year;
    String to = "", happy = "", bigLabel = "";
    private long celebratedAt;
    private Shader skyShader, yearShader;   // made once per size: a low-end TV draws this 30 times a second
    private final RectF ring = new RectF();

    NewYearView(Context c, boolean sky) {
        super(c);
        this.sky = sky;
        this.t = Theme.cur();
        txt.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
        txt.setTextAlign(Paint.Align.CENTER);
    }

    void celebrate() {
        celebratedAt = SystemClock.uptimeMillis();
    }

    private static int mix(int a, int b, float f) {
        f = Math.max(0, Math.min(1, f));
        int ar = (a >> 16) & 255, ag = (a >> 8) & 255, ab = a & 255, br = (b >> 16) & 255, bg = (b >> 8) & 255, bb = b & 255;
        return 0xFF000000 | ((int) (ar + (br - ar) * f) << 16) | ((int) (ag + (bg - ag) * f) << 8) | (int) (ab + (bb - ab) * f);
    }

    @Override
    protected void onSizeChanged(int w, int h, int ow, int oh) {
        stars = new float[3 * 160];
        for (int i = 0; i < 160; i++) {
            stars[3 * i] = rnd.nextFloat() * w;
            stars[3 * i + 1] = rnd.nextFloat() * h * 0.62f;
            stars[3 * i + 2] = rnd.nextFloat() * 6.28f;
        }
        skyShader = new LinearGradient(0, 0, 0, h, mix(t.bg, 0xFF000000, 0.55f), mix(t.bg, t.accent2, 0.35f), Shader.TileMode.CLAMP);
        yearShader = new LinearGradient(w * 0.25f, 0, w * 0.75f, 0, new int[]{t.accent, t.accent2, t.yellow}, null, Shader.TileMode.CLAMP);
        skyline = new Path();   // a city along the bottom: blocks of different heights, a few towers
        skyline.moveTo(0, h);
        java.util.List<float[]> wins = new java.util.ArrayList<>();
        float x = 0;
        while (x < w) {
            float bw = w * (0.03f + rnd.nextFloat() * 0.05f), bh = h * (0.08f + rnd.nextFloat() * (rnd.nextFloat() < 0.15f ? 0.22f : 0.12f));
            skyline.lineTo(x, h - bh);
            skyline.lineTo(x + bw, h - bh);
            for (int k = 0; k < (int) (bw * bh / (w * h) * 900); k++) {
                wins.add(new float[]{x + bw * (0.1f + 0.8f * rnd.nextFloat()), h - bh * (0.1f + 0.8f * rnd.nextFloat()), rnd.nextFloat() * 6.28f});
            }
            x += bw;
        }
        skyline.lineTo(w, h);
        skyline.close();
        windows = wins.toArray(new float[0][]);
    }

    @Override
    protected void onDraw(Canvas c) {
        int w = getWidth(), h = getHeight();
        if (w == 0) return;
        float now = SystemClock.uptimeMillis() / 1000f;
        if (sky) drawSky(c, w, h, now);
        else drawCountdown(c, w, h, now);
        postInvalidateDelayed(33);
    }

    private void drawSky(Canvas c, int w, int h, float now) {
        p.setShader(skyShader);
        c.drawRect(0, 0, w, h, p);
        p.setShader(null);
        for (int i = 0; i < stars.length / 3; i++) {
            float tw = 0.45f + 0.55f * (0.5f + 0.5f * (float) Math.sin(now * 1.7f + stars[3 * i + 2]));
            p.setColor(mix(t.bg, 0xFFFFFFFF, 0.35f + 0.6f * tw));
            c.drawCircle(stars[3 * i], stars[3 * i + 1], i % 9 == 0 ? 2.4f : 1.3f, p);
        }
        p.setColor(mix(t.bg, 0xFF000000, 0.7f));
        c.drawPath(skyline, p);
        float s = Math.max(2f, w / 640f);
        boolean party = left <= 0;
        for (float[] wi : windows) {
            float glow = 0.6f + 0.4f * (float) Math.sin(now * (party ? 6 : 0.8f) + wi[2]);
            int col = party ? (((int) (wi[2] * 10)) % 2 == 0 ? t.accent : t.accent2) : mix(t.yellow, 0xFFFFC870, 0.6f);
            p.setColor(mix(t.bg, col, glow));
            c.drawRect(wi[0], wi[1], wi[0] + 2 * s, wi[1] + 2.4f * s, p);
        }
    }

    private void drawCountdown(Canvas c, int w, int h, float now) {
        float cx = w / 2f, cy = h * 0.44f;
        if (left > 10) {   // the last minute: MM:SS inside a ring that empties
            float r = h * 0.27f;
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(h * 0.012f);
            p.setColor(mix(t.bg, t.fg, 0.25f));
            c.drawCircle(cx, cy, r, p);
            p.setColor(t.accent2);
            p.setStrokeCap(Paint.Cap.ROUND);
            float sweep = 360f * Math.min(1f, left / Math.max(60f, totalSec));
            ring.set(cx - r, cy - r, cx + r, cy + r);
            c.drawArc(ring, -90, sweep, false, p);
            p.setStyle(Paint.Style.FILL);
            int sec = (int) Math.ceil(left);
            String clockText = EventCountdown.formatRemaining(sec);
            txt.setTextSize(h * (clockText.length() > 5 ? 0.095f : 0.15f));
            txt.setShader(null);
            txt.setColor(t.accent);
            txt.setShadowLayer(h * 0.025f, 0, 0, t.accent);
            c.drawText(clockText, cx, cy + h * (clockText.length() > 5 ? 0.035f : 0.05f), txt);
            txt.setShadowLayer(0, 0, 0, 0);
            txt.setTextSize(h * 0.045f);
            txt.setColor(t.fgBright);
            c.drawText(to, cx, cy + r + h * 0.1f, txt);
            return;
        }
        if (left > 0) {   // the last ten seconds: one digit that beats
            int sec = (int) Math.ceil(left);
            float frac = sec - left;              // 0 at the start of the second, -> 1
            float scale = 1.35f - 0.35f * (float) Math.min(1, frac * 3);
            int alpha = (int) (255 * (1 - Math.max(0, frac - 0.7f) / 0.3f));
            txt.setTextSize(h * 0.5f * scale);
            txt.setShader(null);
            txt.setColor(t.accent);
            txt.setAlpha(alpha);
            txt.setShadowLayer(h * 0.05f, 0, 0, t.accent);
            c.drawText(String.valueOf(sec), cx, cy + h * 0.17f * scale, txt);
            txt.setShadowLayer(0, 0, 0, 0);
            txt.setAlpha(255);
            return;
        }
        float since = celebratedAt == 0 ? 1 : (SystemClock.uptimeMillis() - celebratedAt) / 1000f;
        if (since < 0.6f) {   // the flash
            p.setColor(0xFFFFFFFF);
            p.setAlpha((int) (200 * (1 - since / 0.6f)));
            c.drawRect(0, 0, w, h, p);
            p.setAlpha(255);
        }
        float scale = 0.85f + 0.15f * Math.min(1f, since * 2.5f);
        String headline = bigLabel != null && !bigLabel.isEmpty() ? bigLabel : String.valueOf(year);
        float headlineSize = headline.length() <= 5 ? 0.3f : headline.length() <= 12 ? 0.15f : 0.095f;
        txt.setTextSize(h * headlineSize * scale);
        txt.setColor(0xFFFFFFFF);
        txt.setShader(yearShader);
        txt.setShadowLayer(h * 0.04f, 0, 0, t.accent);
        c.drawText(headline, cx, cy + h * 0.08f, txt);
        txt.setShader(null);
        txt.setShadowLayer(0, 0, 0, 0);
        txt.setTextSize(h * 0.07f);
        txt.setColor(t.fgBright);
        c.drawText(happy, cx, cy + h * 0.25f, txt);
    }
}
