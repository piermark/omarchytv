package com.omarchytv.home;

import android.graphics.Canvas;
import android.graphics.ColorFilter;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;

import androidx.annotation.NonNull;
import androidx.annotation.Nullable;

import java.util.Locale;

/**
 * Fallback tile icon for apps, web apps and shortcuts without a logo: a rounded badge with the item's initial
 * in the active theme's colours. Reads {@link Theme#cur()} on draw so theme changes apply immediately.
 */
final class InitialTileDrawable extends Drawable {
    private final String label;
    private final String glyph;
    private final Paint fillPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint strokePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint textPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF box = new RectF();

    InitialTileDrawable(String label) {
        this.label = label == null ? "" : label;
        this.glyph = initial(this.label);
        fillPaint.setStyle(Paint.Style.FILL);
        strokePaint.setStyle(Paint.Style.STROKE);
        textPaint.setTypeface(Typeface.MONOSPACE);
        textPaint.setFakeBoldText(true);
        textPaint.setTextAlign(Paint.Align.CENTER);
    }

    /** First letter or digit of the label in uppercase, or "?" when none is present. */
    static String initial(String label) {
        if (label == null) return "?";
        String trimmed = label.trim();
        for (int i = 0; i < trimmed.length(); ) {
            int cp = trimmed.codePointAt(i);
            if (Character.isLetterOrDigit(cp)) {
                return new String(Character.toChars(cp)).toUpperCase(Locale.ROOT);
            }
            i += Character.charCount(cp);
        }
        return "?";
    }

    /** Deterministically picks a harmonious colour from the theme palette for a given label. */
    static int accentFor(String label, Theme t) {
        int[] palette = {t.accent, t.cyan, t.blue, t.magenta, t.green, t.yellow};
        String key = label == null ? "" : label.trim().toLowerCase(Locale.ROOT);
        int h = 0;
        for (int i = 0; i < key.length(); i++) h = 31 * h + key.charAt(i);
        return palette[Math.floorMod(h, palette.length)];
    }

    /** Relative luminance (0..1) of an RGB colour, for choosing readable foreground text. */
    static double luminance(int rgb) {
        double r = ((rgb >> 16) & 0xFF) / 255.0;
        double g = ((rgb >> 8) & 0xFF) / 255.0;
        double b = (rgb & 0xFF) / 255.0;
        return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    }

    /** High-contrast glyph colour for the given badge fill and theme. */
    static int glyphColorFor(int fill, Theme t) {
        boolean lightFill = luminance(fill) > 0.55;
        if (lightFill) return luminance(t.bg) < 0.35 ? t.bg : 0xFF141418;
        return luminance(t.fgBright) > 0.65 ? t.fgBright : 0xFFF8F8FA;
    }

    @Override
    public void draw(@NonNull Canvas canvas) {
        Rect b = getBounds();
        int w = b.width(), h = b.height();
        if (w <= 0 || h <= 0) return;
        Theme t = Theme.cur();
        int accent = accentFor(label, t);
        float side = Math.min(w, h);
        float pad = side * 0.06f;
        float left = b.left + (w - side) * 0.5f + pad;
        float top = b.top + (h - side) * 0.5f + pad;
        float s = side - 2f * pad;
        box.set(left, top, left + s, top + s);
        float radius = s * 0.18f;

        int fill = Theme.withAlpha(accent, 0.24f);
        fillPaint.setColor(t.bgLight);
        canvas.drawRoundRect(box, radius, radius, fillPaint);
        fillPaint.setColor(fill);
        canvas.drawRoundRect(box, radius, radius, fillPaint);

        strokePaint.setStrokeWidth(Math.max(1.5f, s * 0.045f));
        int ink = t.readableText(accent);
        strokePaint.setColor(Theme.withAlpha(ink, 0.85f));
        canvas.drawRoundRect(box, radius, radius, strokePaint);

        textPaint.setColor(ink);
        textPaint.setTextSize(s * 0.56f);
        Paint.FontMetrics fm = textPaint.getFontMetrics();
        float cy = box.centerY() - (fm.ascent + fm.descent) * 0.5f;
        canvas.drawText(glyph, box.centerX(), cy, textPaint);
    }

    @Override
    public int getIntrinsicWidth() {
        return 96;
    }

    @Override
    public int getIntrinsicHeight() {
        return 96;
    }

    @Override
    public void setAlpha(int alpha) {
        fillPaint.setAlpha(alpha);
        strokePaint.setAlpha(alpha);
        textPaint.setAlpha(alpha);
    }

    @Override
    public void setColorFilter(@Nullable ColorFilter colorFilter) {
        fillPaint.setColorFilter(colorFilter);
        strokePaint.setColorFilter(colorFilter);
        textPaint.setColorFilter(colorFilter);
    }

    @Override
    public int getOpacity() {
        return PixelFormat.TRANSLUCENT;
    }
}
