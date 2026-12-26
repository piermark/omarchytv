package com.omarchytv.home;

import android.graphics.Bitmap;

/**
 * v2.26: Pure-Java, zero-library once-per-theme-change wallpaper blur for behind tiled panels.
 * Downscales the wallpaper to 1/8 resolution (~240x135 at 1080p, ~64 KB) and runs a 2-pass
 * separable box blur ONCE when the theme/wallpaper changes. Never runs per frame; disabled
 * by default and automatically off in light mode.
 */
final class WallpaperBlur {
    static final int SCALE_DIV = 8;
    static final int RADIUS = 4;

    private WallpaperBlur() {}

    static boolean shouldBlur(boolean enabled, boolean lightMode) {
        return enabled && !lightMode;
    }

    static int[] downscaleDims(int w, int h) {
        int sw = Math.max(8, w / SCALE_DIV);
        int sh = Math.max(8, h / SCALE_DIV);
        return new int[]{sw, sh};
    }

    /** Builds a small pre-blurred copy of {@code src} once (never call per frame). */
    static Bitmap blurOnce(Bitmap src) {
        if (src == null || src.isRecycled() || src.getWidth() < 8 || src.getHeight() < 8) return null;
        int[] dims = downscaleDims(src.getWidth(), src.getHeight());
        int sw = dims[0], sh = dims[1];
        Bitmap small = Bitmap.createScaledBitmap(src, sw, sh, true);
        Bitmap argb = (small.getConfig() == Bitmap.Config.ARGB_8888)
                ? small
                : small.copy(Bitmap.Config.ARGB_8888, true);
        if (argb != small) small.recycle();
        if (argb == null) return null;
        int[] pix = new int[sw * sh];
        argb.getPixels(pix, 0, sw, 0, 0, sw, sh);
        boxBlur(pix, sw, sh, RADIUS);
        boxBlur(pix, sw, sh, RADIUS);
        argb.setPixels(pix, 0, sw, 0, 0, sw, sh);
        return argb;
    }

    /** In-place O(w*h) separable box blur (horizontal then vertical pass). */
    static void boxBlur(int[] pixels, int w, int h, int radius) {
        if (pixels == null || w <= 1 || h <= 1 || radius <= 0) return;
        int r = Math.min(radius, Math.min(w - 1, h - 1));
        int div = 2 * r + 1;
        int[] tmp = new int[w * h];

        // Horizontal pass
        for (int y = 0; y < h; y++) {
            int row = y * w;
            int sr = 0, sg = 0, sb = 0;
            for (int i = -r; i <= r; i++) {
                int c = pixels[row + clamp(i, 0, w - 1)];
                sr += (c >> 16) & 0xFF;
                sg += (c >> 8) & 0xFF;
                sb += c & 0xFF;
            }
            for (int x = 0; x < w; x++) {
                tmp[row + x] = 0xFF000000 | ((sr / div) << 16) | ((sg / div) << 8) | (sb / div);
                int outC = pixels[row + clamp(x - r, 0, w - 1)];
                int inC = pixels[row + clamp(x + r + 1, 0, w - 1)];
                sr += ((inC >> 16) & 0xFF) - ((outC >> 16) & 0xFF);
                sg += ((inC >> 8) & 0xFF) - ((outC >> 8) & 0xFF);
                sb += (inC & 0xFF) - (outC & 0xFF);
            }
        }

        // Vertical pass
        for (int x = 0; x < w; x++) {
            int sr = 0, sg = 0, sb = 0;
            for (int i = -r; i <= r; i++) {
                int c = tmp[clamp(i, 0, h - 1) * w + x];
                sr += (c >> 16) & 0xFF;
                sg += (c >> 8) & 0xFF;
                sb += c & 0xFF;
            }
            for (int y = 0; y < h; y++) {
                pixels[y * w + x] = 0xFF000000 | ((sr / div) << 16) | ((sg / div) << 8) | (sb / div);
                int outC = tmp[clamp(y - r, 0, h - 1) * w + x];
                int inC = tmp[clamp(y + r + 1, 0, h - 1) * w + x];
                sr += ((inC >> 16) & 0xFF) - ((outC >> 16) & 0xFF);
                sg += ((inC >> 8) & 0xFF) - ((outC >> 8) & 0xFF);
                sb += (inC & 0xFF) - (outC & 0xFF);
            }
        }
    }

    private static int clamp(int v, int lo, int hi) {
        return v < lo ? lo : Math.min(v, hi);
    }
}
