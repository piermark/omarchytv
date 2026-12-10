package com.omarchytv.home;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.RadialGradient;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.Typeface;
import android.os.SystemClock;
import android.view.View;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * v2.24 OmarchyTV Wrapped, drawn natively in the theme's colours: a moving gradient background, story-style
 * progress at the top, numbers that count up, the top five as growing bars, the theme as swatches, and a last
 * card made to be photographed. About 30 fps while shown.
 */
final class WrappedView extends View {
    static final int TITLE = 0, NUMBER = 1, BARS = 2, THEME = 3, TRIO = 4, END = 5, TEXT = 6;
    static final long SLIDE_MS = 7000;

    static final class Slide {
        final int kind;
        String top = "", big = "", bottom = "";
        long value;
        final List<String> labels = new ArrayList<>();
        final List<Long> values = new ArrayList<>();
        /** END: a QR code to post the summary on X from a phone (null: none), and its label. */
        boolean[][] qr;
        String qrLabel = "";

        Slide(int kind) {
            this.kind = kind;
        }
    }

    private final Theme t;
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG), txt = new Paint(Paint.ANTI_ALIAS_FLAG);
    final List<Slide> slides = new ArrayList<>();
    int at;
    private long shownAt = SystemClock.uptimeMillis();
    private Shader bgShader, orbA, orbB;   // made once per size, moved with a matrix
    private final android.graphics.Matrix m = new android.graphics.Matrix();
    private final RectF r = new RectF();

    @Override
    protected void onSizeChanged(int w, int h, int ow, int oh) {
        bgShader = new LinearGradient(0, 0, w, h, mix(t.bg, 0xFF000000, 0.45f), mix(t.bg, t.accent2, 0.22f), Shader.TileMode.CLAMP);
        orbA = new RadialGradient(0, 0, h * 0.6f, mix(t.bg, t.accent, 0.35f) & 0x66FFFFFF, 0x00000000, Shader.TileMode.CLAMP);
        orbB = new RadialGradient(0, 0, h * 0.55f, mix(t.bg, t.accent2, 0.4f) & 0x55FFFFFF, 0x00000000, Shader.TileMode.CLAMP);
    }

    WrappedView(Context c) {
        super(c);
        t = Theme.cur();
        txt.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
        txt.setTextAlign(Paint.Align.CENTER);
    }

    void show(int i) {
        at = Math.max(0, Math.min(i, slides.size() - 1));
        shownAt = SystemClock.uptimeMillis();
        invalidate();
    }

    private static int mix(int a, int b, float f) {
        f = Math.max(0, Math.min(1, f));
        int ar = (a >> 16) & 255, ag = (a >> 8) & 255, ab = a & 255, br = (b >> 16) & 255, bg = (b >> 8) & 255, bb = b & 255;
        return 0xFF000000 | ((int) (ar + (br - ar) * f) << 16) | ((int) (ag + (bg - ag) * f) << 8) | (int) (ab + (bb - ab) * f);
    }

    private static float ease(float x) {
        x = Math.max(0, Math.min(1, x));
        return 1 - (1 - x) * (1 - x) * (1 - x);
    }

    private void text(Canvas c, String s, float x, float y, float size, int color, boolean bold, boolean glow) {
        txt.setTypeface(Typeface.create(Typeface.MONOSPACE, bold ? Typeface.BOLD : Typeface.NORMAL));
        txt.setTextSize(size);
        txt.setShader(null);
        txt.setColor(color);
        if (glow) txt.setShadowLayer(size * 0.12f, 0, 0, color);
        c.drawText(s, x, y, txt);
        txt.setShadowLayer(0, 0, 0, 0);
    }

    private void gradientText(Canvas c, String s, float x, float y, float size, int w) {
        txt.setTypeface(Typeface.create(Typeface.MONOSPACE, Typeface.BOLD));
        txt.setTextSize(size);
        float tw = txt.measureText(s);
        if (tw > w * 0.86f) {   // long names: smaller, so they never reach the QR code or the edge
            txt.setTextSize(size * w * 0.86f / tw);
            tw = txt.measureText(s);
        }
        txt.setShader(new LinearGradient(x - tw / 2, 0, x + tw / 2, 0, new int[]{t.accent, t.accent2, t.yellow}, null, Shader.TileMode.CLAMP));
        txt.setShadowLayer(size * 0.08f, 0, 0, mix(t.bg, t.accent, 0.6f));
        c.drawText(s, x, y, txt);
        txt.setShader(null);
        txt.setShadowLayer(0, 0, 0, 0);
    }

    @Override
    protected void onDraw(Canvas c) {
        int w = getWidth(), h = getHeight();
        if (w == 0 || slides.isEmpty()) return;
        float now = SystemClock.uptimeMillis() / 1000f;
        float since = (SystemClock.uptimeMillis() - shownAt) / 1000f;
        // background: a diagonal gradient and two slow orbs of light
        p.setShader(bgShader);
        c.drawRect(0, 0, w, h, p);
        m.setTranslate(w * (0.25f + 0.1f * (float) Math.sin(now * 0.3f)), h * (0.3f + 0.1f * (float) Math.cos(now * 0.25f)));
        orbA.setLocalMatrix(m);
        p.setShader(orbA);
        c.drawRect(0, 0, w, h, p);
        m.setTranslate(w * (0.75f + 0.1f * (float) Math.cos(now * 0.22f)), h * (0.72f + 0.08f * (float) Math.sin(now * 0.31f)));
        orbB.setLocalMatrix(m);
        p.setShader(orbB);
        c.drawRect(0, 0, w, h, p);
        p.setShader(null);
        // story-style progress at the top
        int n = slides.size();
        float gap = w * 0.006f, segW = (w * 0.9f - gap * (n - 1)) / n, sx = w * 0.05f, sy = h * 0.05f;
        for (int i = 0; i < n; i++) {
            float x0 = sx + i * (segW + gap);
            p.setColor(mix(t.bg, t.fg, 0.25f));
            r.set(x0, sy, x0 + segW, sy + h * 0.008f);
            c.drawRoundRect(r, h * 0.004f, h * 0.004f, p);
            float f = i < at ? 1 : i > at ? 0 : Math.min(1, since * 1000 / SLIDE_MS);
            p.setColor(t.accent);
            r.set(x0, sy, x0 + segW * f, sy + h * 0.008f);
            c.drawRoundRect(r, h * 0.004f, h * 0.004f, p);
        }
        text(c, "OmarchyTV · Wrapped", w / 2f, h * 0.11f, h * 0.03f, mix(t.bg, t.fg, 0.7f), false, false);

        Slide s = slides.get(at);
        float in = ease(since / 0.6f);   // slide-in: up and fade
        c.save();
        c.translate(0, (1 - in) * h * 0.05f);
        int fg = t.fgBright;
        float cx = w / 2f;
        switch (s.kind) {
            case TITLE:
                text(c, s.top, cx, h * 0.32f, h * 0.05f, fg, false, false);
                gradientText(c, s.big, cx, h * 0.62f, h * 0.3f, w);
                text(c, s.bottom, cx, h * 0.76f, h * 0.045f, fg, false, false);
                break;
            case NUMBER: {
                long v = (long) (s.value * ease(since / 1.4f));
                text(c, s.top, cx, h * 0.3f, h * 0.05f, fg, false, false);
                gradientText(c, String.format(Locale.US, "%,d", v), cx, h * 0.6f, h * 0.26f, w);
                text(c, s.bottom, cx, h * 0.74f, h * 0.045f, fg, false, false);
                break;
            }
            case BARS: {
                text(c, s.top, cx, h * 0.22f, h * 0.055f, fg, true, false);
                long max = 1;
                for (long v : s.values) max = Math.max(max, v);
                float y = h * 0.32f, bh = h * 0.085f, left = w * 0.18f, right = w * 0.82f;
                for (int i = 0; i < s.labels.size(); i++) {
                    float grow = ease((since - 0.2f - i * 0.15f) / 0.9f);
                    float bw = (right - left) * (s.values.get(i) / (float) max) * grow;
                    p.setShader(new LinearGradient(left, 0, right, 0, t.accent, t.accent2, Shader.TileMode.CLAMP));
                    r.set(left, y, left + Math.max(bh * 0.4f, bw), y + bh * 0.8f);
                    c.drawRoundRect(r, bh * 0.2f, bh * 0.2f, p);
                    p.setShader(null);
                    txt.setTextAlign(Paint.Align.LEFT);
                    text(c, (i + 1) + "  " + s.labels.get(i), left + h * 0.02f, y + bh * 0.55f, h * 0.035f, 0xFFFFFFFF, true, false);
                    txt.setTextAlign(Paint.Align.RIGHT);
                    text(c, s.values.get(i) + " h", right + w * 0.08f, y + bh * 0.55f, h * 0.035f, fg, false, false);
                    txt.setTextAlign(Paint.Align.CENTER);
                    y += bh * 1.15f;
                }
                break;
            }
            case THEME: {
                text(c, s.top, cx, h * 0.27f, h * 0.05f, fg, false, false);
                gradientText(c, s.big, cx, h * 0.47f, h * 0.15f, w);
                int[] sw = {t.accent, t.accent2, t.red, t.orange, t.yellow, t.green, t.cyan, t.blue};
                float r = h * 0.035f, total = sw.length * r * 2.8f, x = cx - total / 2 + r * 1.4f;
                for (int i = 0; i < sw.length; i++) {
                    float pop = ease((since - 0.3f - i * 0.07f) / 0.4f);
                    p.setColor(sw[i]);
                    c.drawCircle(x + i * r * 2.8f, h * 0.6f, r * pop, p);
                }
                text(c, s.bottom, cx, h * 0.74f, h * 0.045f, fg, false, false);
                break;
            }
            case TRIO: {
                float[] xs = {w * 0.2f, w * 0.5f, w * 0.8f};
                for (int i = 0; i < s.values.size() && i < 3; i++) {
                    long v = (long) (s.values.get(i) * ease((since - i * 0.2f) / 1.4f));
                    gradientText(c, String.format(Locale.US, "%,d", v), xs[i], h * 0.52f, h * 0.15f, (int) (w * 0.3f));
                    text(c, s.labels.get(i), xs[i], h * 0.62f, h * 0.034f, fg, false, false);
                }
                break;
            }
            case END: {
                float ex = s.qr != null ? w * 0.38f : cx;   // with a QR code, the text moves left
                text(c, s.top, ex, h * 0.24f, h * 0.05f, fg, false, false);
                gradientText(c, s.big, ex, h * 0.45f, h * 0.17f, s.qr != null ? (int) (w * 0.62f) : w);
                float y = h * 0.56f;
                for (String line : s.labels) {
                    text(c, line, ex, y, h * 0.038f, fg, false, false);
                    y += h * 0.055f;
                }
                if (s.qr != null) {
                    int qn = s.qr.length, quiet = 3;
                    float side = h * 0.38f, cell = side / (qn + 2 * quiet);
                    float qx = w * 0.88f - side, qy = h * 0.27f;
                    p.setColor(0xFFFFFFFF);   // a white plate and dark modules: every phone scans it, whatever the theme
                    r.set(qx - cell, qy - cell, qx + side + cell, qy + side + cell);
                    c.drawRoundRect(r, cell * 2, cell * 2, p);
                    p.setColor(0xFF000000);
                    for (int yy = 0; yy < qn; yy++) {
                        for (int xx = 0; xx < qn; xx++) {
                            if (s.qr[yy][xx]) {
                                float px = qx + (xx + quiet) * cell, py = qy + (yy + quiet) * cell;
                                c.drawRect(px, py, px + cell + 0.5f, py + cell + 0.5f, p);
                            }
                        }
                    }
                    text(c, s.qrLabel, qx + side / 2, qy + side + h * 0.07f, h * 0.034f, t.accent2, true, false);
                }
                text(c, s.bottom, cx, h * 0.9f, h * 0.032f, mix(t.bg, t.fg, 0.75f), false, false);
                break;
            }
            default:
                float yy = h * 0.42f;
                for (String line : s.bottom.split("\n")) {
                    text(c, line, cx, yy, h * 0.042f, fg, false, false);
                    yy += h * 0.065f;
                }
        }
        c.restore();
        postInvalidateDelayed(33);
    }
}
