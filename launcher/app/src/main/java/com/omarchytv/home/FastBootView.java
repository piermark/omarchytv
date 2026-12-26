package com.omarchytv.home;

import android.app.Activity;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Typeface;
import android.os.SystemClock;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;

/**
 * v2.26: Opt-in fast Omarchy-style boot animation (< 2 s).
 * Scrolls crisp monospace terminal lines, then builds up the unified pointed-V OmarchyTV logo
 * and fades cleanly into Home. Automatically skipped in light mode and on weak 1-2 GB TVs.
 */
final class FastBootView extends View {
    static final int LINES_MS = 850;
    static final int LOGO_MS = 1450;
    static final int TOTAL_MS = 1750;

    static final String[] BOOT_LINES = new String[]{
            "[ OK ] omarchy-tv 2.26",
            "[ OK ] waybar: top bar ready",
            "[ OK ] hyprland-style tiled home",
            "[ OK ] theme: active palette loaded",
            "[ OK ] omarchy-link: encrypted bridge ready",
    };

    private static FastBootView showing;

    private final long startMs;
    private final float density;
    private final int bg, fg, fgDim, accent, green;
    private final Paint textPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint logoPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path vPath = new Path();
    private boolean done;

    private FastBootView(Context c) {
        super(c);
        this.startMs = SystemClock.uptimeMillis();
        this.density = c.getResources().getDisplayMetrics().density;
        Theme t = Theme.cur();
        this.bg = t.bgDarker | 0xFF000000;
        this.fg = t.fgBright;
        this.fgDim = t.fgDim;
        this.accent = t.accent;
        this.green = t.green;

        Typeface tf = CastUi.font(c);
        textPaint.setTypeface(tf);
        textPaint.setTextSize(15f * density);

        logoPaint.setStyle(Paint.Style.STROKE);
        logoPaint.setStrokeCap(Paint.Cap.SQUARE);
        logoPaint.setStrokeJoin(Paint.Join.MITER);
        logoPaint.setStrokeWidth(7f * density);
        logoPaint.setColor(accent);

        setFocusable(false);
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
    }

    /** Pure decision helper: opt-in, off in light mode, off on weak 1-2 GB TVs. */
    static boolean shouldRun(boolean enabled, boolean lightMode, boolean weakTv) {
        return enabled && !lightMode && !weakTv;
    }

    /** Number of terminal lines visible at elapsedMs (0..BOOT_LINES.length). */
    static int visibleLineCount(long elapsedMs) {
        if (elapsedMs <= 0) return 1;
        int n = (int) ((elapsedMs * BOOT_LINES.length) / LINES_MS) + 1;
        return Math.max(1, Math.min(BOOT_LINES.length, n));
    }

    /** Logo build progress in [0f, 1f] during LINES_MS..LOGO_MS. */
    static float logoProgress(long elapsedMs) {
        if (elapsedMs < LINES_MS) return 0f;
        if (elapsedMs >= LOGO_MS) return 1f;
        return (elapsedMs - LINES_MS) / (float) (LOGO_MS - LINES_MS);
    }

    /** Overlay alpha in [0f, 1f], fading out during LOGO_MS..TOTAL_MS. */
    static float overlayAlpha(long elapsedMs) {
        if (elapsedMs <= LOGO_MS) return 1f;
        if (elapsedMs >= TOTAL_MS) return 0f;
        return 1f - ((elapsedMs - LOGO_MS) / (float) (TOTAL_MS - LOGO_MS));
    }

    static boolean attachIfEnabled(Activity a, FrameLayout root) {
        if (a == null || root == null) return false;
        LauncherConfig cfg = LauncherConfig.get(a);
        if (!shouldRun(cfg.fastBootAnim, cfg.lightMode, FractalView.preferPlain(a))) return false;
        dismiss();
        FastBootView v = new FastBootView(a);
        showing = v;
        root.addView(v, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        return true;
    }

    static boolean onKey(int keyCode, KeyEvent e) {
        if (showing == null) return false;
        if (e != null && e.getAction() == KeyEvent.ACTION_DOWN) {
            dismiss();
        }
        return true;
    }

    static void dismiss() {
        FastBootView v = showing;
        showing = null;
        if (v != null) {
            v.done = true;
            if (v.getParent() instanceof ViewGroup) {
                ((ViewGroup) v.getParent()).removeView(v);
            }
        }
    }

    @Override
    protected void onDraw(Canvas canvas) {
        if (done) return;
        long elapsed = SystemClock.uptimeMillis() - startMs;
        if (elapsed >= TOTAL_MS) {
            dismiss();
            return;
        }
        int w = getWidth(), h = getHeight();
        float alpha = overlayAlpha(elapsed);
        int aByte = Math.max(0, Math.min(255, Math.round(alpha * 255f)));

        canvas.drawColor((aByte << 24) | (bg & 0x00FFFFFF));

        // 1. Terminal lines scrolling in top-left Omarchy tiled frame
        int count = visibleLineCount(elapsed);
        float left = 48f * density;
        float y = 56f * density;
        float step = 24f * density;
        for (int i = 0; i < count; i++) {
            String ln = BOOT_LINES[i];
            textPaint.setColor((aByte << 24) | (green & 0x00FFFFFF));
            canvas.drawText("[ OK ]", left, y, textPaint);
            textPaint.setColor((aByte << 24) | ((i == count - 1 ? fg : fgDim) & 0x00FFFFFF));
            canvas.drawText(ln.substring(6), left + 64f * density, y, textPaint);
            y += step;
        }

        // 2. Unified pointed-V logo building up in center
        float lp = logoProgress(elapsed);
        if (lp > 0f) {
            float cx = w * 0.5f;
            float cy = h * 0.54f;
            float halfW = 46f * density;
            float halfH = 52f * density;
            vPath.reset();
            // Left arm of pointed V
            float p1 = Math.min(1f, lp * 2f);
            float lx = cx - halfW;
            float ly = cy - halfH;
            vPath.moveTo(lx, ly);
            vPath.lineTo(lx + (cx - lx) * p1, ly + ((cy + halfH) - ly) * p1);
            // Right arm of pointed V
            if (lp > 0.5f) {
                float p2 = (lp - 0.5f) * 2f;
                vPath.lineTo(cx + halfW * p2, (cy + halfH) - (2f * halfH) * p2);
            }
            logoPaint.setAlpha(aByte);
            canvas.drawPath(vPath, logoPaint);

            if (lp > 0.7f) {
                textPaint.setColor((aByte << 24) | (fg & 0x00FFFFFF));
                textPaint.setTextSize(18f * density);
                String label = "OMARCHY TV";
                float tw = textPaint.measureText(label);
                canvas.drawText(label, cx - tw * 0.5f, cy + halfH + 34f * density, textPaint);
                textPaint.setTextSize(15f * density);
            }
        }

        postInvalidateOnAnimation();
    }
}
