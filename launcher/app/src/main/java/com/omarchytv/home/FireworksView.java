package com.omarchytv.home;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.os.SystemClock;
import android.view.View;

import java.util.Random;

/**
 * v2.24 fireworks for New Year's midnight, in the theme's colours. A fixed pool of particles (no allocation while it
 * runs), drawn as short trails; about 30 fps, so it stays light on 1-2 GB TVs. Also used, quietly, by the winter saver.
 */
final class FireworksView extends View {
    private static final int MAX = 900;
    private final float[] x = new float[MAX], y = new float[MAX], vx = new float[MAX], vy = new float[MAX], life = new float[MAX];
    private final int[] color = new int[MAX];
    private final boolean[] rocket = new boolean[MAX];
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Random rnd = new Random();
    private int[] palette = {0xFF7AA2F7, 0xFFBB9AF7, 0xFFF7768E, 0xFFE0AF68, 0xFF9ECE6A, 0xFF7DCFFF};
    private long last;
    private float nextRocket;
    private boolean running;
    /** Rockets per second; 0 stops new ones (the sky empties by itself). */
    float rate = 2.2f;

    FireworksView(Context c) {
        super(c);
        p.setStrokeCap(Paint.Cap.ROUND);
    }

    void setPalette(int... colors) {
        if (colors == null || colors.length == 0) return;
        palette = new int[colors.length];
        for (int i = 0; i < colors.length; i++) palette[i] = bright(colors[i]);
    }

    /** Theme colours can be muted: lift each toward white a little, so a burst reads on a dark screen. */
    static int bright(int c) {
        int r = (c >> 16) & 255, g = (c >> 8) & 255, b = c & 255;
        int max = Math.max(r, Math.max(g, b));
        float k = max < 1 ? 1f : Math.min(2.2f, 255f / max);   // full brightness, same hue
        r = Math.min(255, (int) (r * k));
        g = Math.min(255, (int) (g * k));
        b = Math.min(255, (int) (b * k));
        return 0xFF000000 | (r << 16) | (g << 8) | b;
    }

    void start() {
        running = true;
        last = SystemClock.uptimeMillis();
        postInvalidateOnAnimation();
    }

    void stop() {
        running = false;
    }

    private int free() {
        for (int i = 0; i < MAX; i++) if (life[i] <= 0) return i;
        return -1;
    }

    private void launch() {
        int i = free();
        if (i < 0) return;
        float w = Math.max(1, getWidth()), h = Math.max(1, getHeight());
        x[i] = w * (0.15f + 0.7f * rnd.nextFloat());
        y[i] = h;
        vx[i] = (rnd.nextFloat() - 0.5f) * w * 0.08f;
        vy[i] = -h * (0.75f + 0.35f * rnd.nextFloat());
        life[i] = 0.9f + 0.5f * rnd.nextFloat();
        color[i] = 0xFFFFF4DE;
        rocket[i] = true;
    }

    private void burst(float bx, float by) {
        int c = palette[rnd.nextInt(palette.length)];
        int c2 = palette[rnd.nextInt(palette.length)];
        int n = 90 + rnd.nextInt(60);
        float speed = Math.max(getWidth(), 1) * (0.16f + 0.10f * rnd.nextFloat());
        for (int k = 0; k < n; k++) {
            int i = free();
            if (i < 0) return;
            double a = Math.PI * 2 * k / n + rnd.nextFloat() * 0.1;
            float s = speed * (0.55f + 0.45f * rnd.nextFloat());
            x[i] = bx;
            y[i] = by;
            vx[i] = (float) Math.cos(a) * s;
            vy[i] = (float) Math.sin(a) * s;
            life[i] = 1.2f + 0.8f * rnd.nextFloat();
            color[i] = k % 3 == 0 ? c2 : c;
            rocket[i] = false;
        }
    }

    /** One step of the simulation (dt in seconds); public for tests. */
    int step(float dt) {
        float g = Math.max(getHeight(), 1) * 0.35f;
        nextRocket -= dt;
        if (rate > 0 && nextRocket <= 0) {
            launch();
            nextRocket = (0.4f + rnd.nextFloat() * 0.8f) / rate;
        }
        int alive = 0;
        for (int i = 0; i < MAX; i++) {
            if (life[i] <= 0) continue;
            x[i] += vx[i] * dt;
            y[i] += vy[i] * dt;
            vy[i] += g * dt;
            if (rocket[i]) {
                life[i] -= dt;
                if (vy[i] >= -getHeight() * 0.05f || life[i] <= 0) {
                    life[i] = 0;
                    burst(x[i], y[i]);
                    continue;
                }
            } else {
                vx[i] *= 1 - 1.2f * dt;
                vy[i] *= 1 - 1.2f * dt;
                life[i] -= dt * 0.8f;
            }
            alive++;
        }
        return alive;
    }

    @Override
    protected void onDraw(Canvas cv) {
        long now = SystemClock.uptimeMillis();
        float dt = Math.min(0.05f, (now - last) / 1000f);
        last = now;
        int alive = step(dt);
        float w = Math.max(3f, getWidth() / 480f);
        for (int i = 0; i < MAX; i++) {
            if (life[i] <= 0) continue;
            float a = Math.min(1f, life[i]);
            p.setColor(color[i]);
            p.setAlpha((int) (70 * a));   // a soft glow under each spark
            p.setStrokeWidth((rocket[i] ? w * 1.5f : w) * 3f);
            cv.drawLine(x[i], y[i], x[i] - vx[i] * 0.05f, y[i] - vy[i] * 0.05f, p);
            p.setAlpha((int) (255 * a));
            p.setStrokeWidth(rocket[i] ? w * 1.5f : w);
            cv.drawLine(x[i], y[i], x[i] - vx[i] * 0.05f, y[i] - vy[i] * 0.05f, p);
        }
        if (running || alive > 0) postInvalidateOnAnimation();
    }
}
