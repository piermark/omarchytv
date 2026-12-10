package com.omarchytv.home;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Rect;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.os.SystemClock;
import android.view.View;

import java.util.Calendar;
import java.util.Random;

/**
 * v2.24 the winter pack: three animated screensaver scenes drawn natively in the theme's colours (so they follow the
 * PC's Omarchy theme through the usual sync): "winter-snow" (snowfall over hills and pines), "winter-aurora" (an
 * aurora over mountains) and "winter-village" (a night village with lit windows). The still part is drawn once into a
 * half-size RGB_565 bitmap; only the snow, the aurora and the windows move, at about 30 fps: light on 1-2 GB TVs.
 */
final class WinterView extends View {
    static final String[] SCENES = {"winter-snow", "winter-aurora", "winter-village"};
    private static final int FLAKES = 260;

    static boolean isWinter(String art) {
        for (String s : SCENES) if (s.equals(art)) return true;
        return false;
    }

    static String label(String art) {
        if ("winter-aurora".equals(art)) return "Winter · Aurora";
        if ("winter-village".equals(art)) return "Winter · Village";
        return "Winter · Snowfall";
    }

    private final String scene;
    private final Theme t;
    private final boolean clock;
    private final Random rnd = new Random(2024);
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG), text = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final float[] fx = new float[FLAKES], fy = new float[FLAKES], fs = new float[FLAKES], fw = new float[FLAKES];
    private final Path ribbon = new Path();
    private Bitmap still;
    private final Rect src = new Rect(), dst = new Rect();
    private float[][] windows = new float[0][];
    private long start, lastFrame;
    private boolean running;

    WinterView(Context c, String scene, boolean clock) {
        super(c);
        this.scene = isWinter(scene) ? scene : "winter-snow";
        this.t = Theme.cur();
        this.clock = clock;
        text.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
        text.setTextAlign(Paint.Align.CENTER);
    }

    void start() {
        running = true;
        start = lastFrame = SystemClock.uptimeMillis();
        invalidate();
    }

    void stop() {
        running = false;
        if (still != null) {
            still.recycle();
            still = null;
        }
    }

    @Override
    protected void onSizeChanged(int w, int h, int ow, int oh) {
        if (still != null) still.recycle();
        still = null;
        for (int i = 0; i < FLAKES; i++) {
            fx[i] = rnd.nextFloat() * w;
            fy[i] = rnd.nextFloat() * h;
            fs[i] = 0.4f + rnd.nextFloat() * (i % 5 == 0 ? 2.2f : 1.0f);   // a few big, near flakes
            fw[i] = rnd.nextFloat() * 6.28f;
        }
    }

    private static int mix(int a, int b, float f) {
        int ar = (a >> 16) & 255, ag = (a >> 8) & 255, ab = a & 255, br = (b >> 16) & 255, bg = (b >> 8) & 255, bb = b & 255;
        return 0xFF000000 | ((int) (ar + (br - ar) * f) << 16) | ((int) (ag + (bg - ag) * f) << 8) | (int) (ab + (bb - ab) * f);
    }

    /** The still part (sky, mountains or hills, trees, houses), at half size. */
    private void drawStill(int w, int h) {
        int bw = Math.max(1, w / 2), bh = Math.max(1, h / 2);
        still = Bitmap.createBitmap(bw, bh, Bitmap.Config.RGB_565);
        Canvas c = new Canvas(still);
        Paint q = new Paint(Paint.ANTI_ALIAS_FLAG);
        int top = mix(t.bg, 0xFF000000, 0.5f), bottom = mix(t.bg, t.accent2, 0.25f);
        q.setShader(new LinearGradient(0, 0, 0, bh, top, bottom, Shader.TileMode.CLAMP));
        c.drawRect(0, 0, bw, bh, q);
        q.setShader(null);
        Random r = new Random(7);
        for (int i = 0; i < 160; i++) {   // stars
            q.setColor(mix(t.bg, 0xFFFFFFFF, 0.3f + r.nextFloat() * 0.6f));
            c.drawCircle(r.nextFloat() * bw, r.nextFloat() * bh * 0.55f, r.nextFloat() < 0.1f ? 1.2f : 0.6f, q);
        }
        if ("winter-aurora".equals(scene)) {   // mountains
            for (int layer = 0; layer < 2; layer++) {
                Path m = new Path();
                m.moveTo(0, bh);
                float base = bh * (0.62f + layer * 0.12f);
                for (int x = 0; x <= bw; x += bw / 9) m.lineTo(x, base - r.nextFloat() * bh * (0.22f - layer * 0.08f));
                m.lineTo(bw, bh);
                m.close();
                q.setColor(mix(mix(t.bg, t.accent2, 0.18f), 0xFF000000, 0.15f + layer * 0.25f));
                c.drawPath(m, q);
            }
        }
        // snowy ground
        Path hill = new Path();
        hill.moveTo(0, bh);
        hill.lineTo(0, bh * 0.82f);
        hill.quadTo(bw * 0.3f, bh * 0.74f, bw * 0.55f, bh * 0.82f);
        hill.quadTo(bw * 0.8f, bh * 0.9f, bw, bh * 0.8f);
        hill.lineTo(bw, bh);
        hill.close();
        q.setColor(mix(t.fgBright, t.bg, 0.15f));
        c.drawPath(hill, q);
        if (!"winter-aurora".equals(scene)) {   // pines
            for (int i = 0; i < 14; i++) {
                float x = r.nextFloat() * bw, s = bh * (0.08f + r.nextFloat() * 0.1f), y = bh * (0.8f + r.nextFloat() * 0.05f);
                Path pine = new Path();
                pine.moveTo(x, y - s);
                pine.lineTo(x - s * 0.35f, y);
                pine.lineTo(x + s * 0.35f, y);
                pine.close();
                q.setColor(mix(t.green, 0xFF000000, 0.55f));
                c.drawPath(pine, q);
                q.setColor(mix(t.fgBright, t.bg, 0.1f));
                c.drawCircle(x, y - s, s * 0.06f, q);
            }
        }
        if ("winter-village".equals(scene)) {   // houses; their windows are drawn live
            java.util.List<float[]> wins = new java.util.ArrayList<>();
            float x = bw * 0.08f;
            while (x < bw * 0.92f) {
                float hw = bw * (0.05f + r.nextFloat() * 0.04f), hh = bh * (0.08f + r.nextFloat() * 0.06f), y = bh * 0.83f;
                q.setColor(mix(t.bg, 0xFF000000, 0.45f));
                c.drawRect(x, y - hh, x + hw, y, q);
                Path roof = new Path();
                roof.moveTo(x - hw * 0.1f, y - hh);
                roof.lineTo(x + hw / 2, y - hh - hh * 0.6f);
                roof.lineTo(x + hw * 1.1f, y - hh);
                roof.close();
                q.setColor(mix(t.fgBright, t.bg, 0.2f));
                c.drawPath(roof, q);
                for (int k = 0; k < 2; k++) {
                    wins.add(new float[]{(x + hw * (0.2f + k * 0.45f)) * 2, (y - hh * 0.7f) * 2, hw * 0.35f * 2, hh * 0.3f * 2, r.nextFloat() * 6f});
                }
                x += hw + bw * (0.02f + r.nextFloat() * 0.05f);
            }
            windows = wins.toArray(new float[0][]);
        }
    }

    @Override
    protected void onDraw(Canvas c) {
        int w = getWidth(), h = getHeight();
        if (w == 0 || h == 0) return;
        long now = SystemClock.uptimeMillis();
        float dt = Math.min(0.1f, (now - lastFrame) / 1000f);
        lastFrame = now;
        float time = (now - start) / 1000f;
        if (still == null) drawStill(w, h);
        src.set(0, 0, still.getWidth(), still.getHeight());
        dst.set(0, 0, w, h);
        c.drawBitmap(still, src, dst, null);
        if ("winter-aurora".equals(scene)) {
            int[] cols = {t.green, t.accent, t.accent2};
            for (int b = 0; b < 3; b++) {
                ribbon.reset();
                float base = h * (0.2f + b * 0.08f);
                for (int i = 0; i <= 48; i++) {
                    float x = w * i / 48f;
                    float y = base + (float) (Math.sin(x / (w * 0.18f) + time * 0.25f + b) * h * 0.05f
                            + Math.sin(x / (w * 0.07f) - time * 0.4f + b * 2) * h * 0.015f);
                    if (i == 0) ribbon.moveTo(x, y);
                    else ribbon.lineTo(x, y);
                }
                p.setStyle(Paint.Style.STROKE);
                p.setColor(cols[b]);
                for (int k = 0; k < 16; k++) {   // a soft curtain hanging from the line, fading downwards
                    p.setStrokeWidth(h * 0.012f);
                    p.setAlpha(Math.max(2, 46 - k * 3));
                    c.save();
                    c.translate(0, k * h * 0.007f);
                    c.drawPath(ribbon, p);
                    c.restore();
                }
                p.setStrokeWidth(h * 0.004f);   // the bright edge on top
                p.setAlpha(150);
                c.drawPath(ribbon, p);
                p.setStyle(Paint.Style.FILL);
            }
        }
        for (float[] wi : windows) {   // lit windows, flickering a little
            float glow = 0.75f + 0.25f * (float) Math.sin(time * 1.3f + wi[4]);
            p.setColor(mix(t.bg, mix(t.yellow, 0xFFFFC870, 0.6f), glow));   // warm light, whatever the theme
            c.drawRect(wi[0], wi[1], wi[0] + wi[2], wi[1] + wi[3], p);
        }
        p.setColor(0xFFFFFFFF);
        for (int i = 0; i < FLAKES; i++) {   // snow
            fy[i] += (h * 0.035f) * fs[i] * dt;
            fx[i] += (float) Math.sin(time * 0.8f + fw[i]) * 12f * fs[i] * dt;
            if (fy[i] > h) {
                fy[i] = -4;
                fx[i] = rnd.nextFloat() * w;
            }
            p.setAlpha((int) (110 + 90 * Math.min(1f, fs[i] / 2f)));
            c.drawCircle(fx[i], fy[i], 1.2f + fs[i] * 1.6f, p);
        }
        if (clock) {
            Calendar cal = Calendar.getInstance();
            text.setTextSize(h * 0.09f);
            text.setColor(t.fgBright);
            c.drawText(String.format(java.util.Locale.ROOT, "%02d:%02d", cal.get(Calendar.HOUR_OF_DAY), cal.get(Calendar.MINUTE)),
                    w / 2f, h * 0.16f, text);
        }
        if (running) postInvalidateDelayed(33);   // about 30 fps
    }
}
