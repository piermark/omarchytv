package com.omarchytv.home;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.view.View;

import com.omarchytv.home.link.QrEncoder;

/**
 * Draws a QR code encoded with {@link QrEncoder} on a white rounded plate with dark modules so any phone scans it
 * regardless of the active theme. Plain Canvas view, no WebView and no extra dependencies.
 */
final class QrView extends View {
    private boolean[][] modules;
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF plate = new RectF();

    QrView(Context c) {
        super(c);
    }

    QrView(Context c, String text) {
        super(c);
        setText(text);
    }

    void setText(String text) {
        this.modules = text == null || text.isEmpty() ? null : QrEncoder.encode(text);
        invalidate();
    }

    boolean hasCode() {
        return modules != null && modules.length > 0;
    }

    @Override
    protected void onDraw(Canvas c) {
        super.onDraw(c);
        boolean[][] qr = modules;
        if (qr == null || qr.length == 0) return;
        int w = getWidth(), h = getHeight();
        float size = Math.min(w, h);
        if (size <= 0) return;
        int n = qr.length;
        int quiet = 2;
        float cell = size / (n + 2f * quiet);
        float ox = (w - size) * 0.5f;
        float oy = (h - size) * 0.5f;
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(0xFFFFFFFF);
        plate.set(ox, oy, ox + size, oy + size);
        c.drawRoundRect(plate, cell * 1.5f, cell * 1.5f, paint);
        Theme t = Theme.cur();
        if (t.light) {
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(Math.max(1f, cell * 0.45f));
            paint.setColor(Theme.withAlpha(t.fgDim, 0.45f));
            c.drawRoundRect(plate, cell * 1.5f, cell * 1.5f, paint);
            paint.setStyle(Paint.Style.FILL);
        }
        paint.setColor(0xFF000000);
        for (int y = 0; y < n; y++) {
            for (int x = 0; x < n; x++) {
                if (qr[y][x]) {
                    float px = ox + (x + quiet) * cell;
                    float py = oy + (y + quiet) * cell;
                    c.drawRect(px, py, px + cell + 0.5f, py + cell + 0.5f, paint);
                }
            }
        }
    }
}
