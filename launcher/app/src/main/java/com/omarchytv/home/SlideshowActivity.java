package com.omarchytv.home;

import android.animation.AnimatorSet;
import android.animation.ObjectAnimator;
import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.media.MediaPlayer;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.VideoView;

import java.io.File;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Locale;

/**
 * v2.27 Omarchy-style Photo & Video Slideshow (tiled Hyprland-like frame, theme colors, clock/date overlay,
 * no Mac traffic-light dots). Works both as a screensaver ("screensaver": {"mode": "slideshow"}) and as a
 * direct Home/Menu launch. Off by default; weak TVs (<2.5 GB RAM) run light mode (downsampled images,
 * no Ken Burns, videos skipped by default with a note).
 */
public class SlideshowActivity extends Activity {

    static final String EXTRA_SAVER = "omarchytv.slideshow_saver";

    private final Handler handler = new Handler(Looper.getMainLooper());
    private final List<SlideshowStore.MediaItem> items = new ArrayList<>();
    private LauncherConfig cfg;
    private Theme t;
    private boolean asSaver, weakTv, muted, paused;
    private int idx = -1;
    private ImageView imgA, imgB;
    private boolean useA = true;
    private VideoView video;
    private TextView clockView, metaView, emptyView;
    private AnimatorSet activeAnim;
    private MediaPlayer activePlayer;
    private boolean pendingEnable;

    private final Runnable nextTick = this::advance;
    private final Runnable clockTick = new Runnable() {
        @Override public void run() {
            updateClock();
            handler.postDelayed(this, 15_000L);
        }
    };

    static Intent intent(Context c, boolean asSaver) {
        return new Intent(c, SlideshowActivity.class).putExtra(EXTRA_SAVER, asSaver);
    }

    @Override
    protected void attachBaseContext(Context base) {
        super.attachBaseContext(LauncherConfig.wrap(base));
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN);
        asSaver = getIntent() != null && getIntent().getBooleanExtra(EXTRA_SAVER, false);
        cfg = LauncherConfig.get(this);
        if (cfg == null || !cfg.slideshowEnabled) {
            if (asSaver || cfg == null) {
                finish();
                overridePendingTransition(0, 0);
            } else {
                pendingEnable = true;
                SlideshowQrDialog.confirmEnable(this, () -> recreate(), this::finish);
            }
            return;
        }
        t = Theme.cur();
        weakTv = SlideshowStore.isWeakTv(this);
        muted = cfg.slideshowVideoMuted;

        buildUi();
        reloadMedia();
        if (items.isEmpty() && asSaver) {
            // Offline or empty cache in screensaver mode: silently fall back to still wallpaper / Home with no error
            finish();
            overridePendingTransition(0, 0);
            return;
        }
        // Background sync of optional LAN manifest or Google Photos shared album (best-effort, non-blocking)
        if (!cfg.slideshowLanUrl.isEmpty() || !cfg.slideshowSharedAlbumUrl.isEmpty()) {
            new Thread(() -> {
                int added = 0;
                File cd = SlideshowStore.cacheDir(this);
                if (!cfg.slideshowLanUrl.isEmpty()) added += SlideshowStore.syncLanManifest(cd, cfg.slideshowLanUrl, SlideshowStore.currentApi());
                if (!cfg.slideshowSharedAlbumUrl.isEmpty()) added += SlideshowStore.syncSharedAlbum(cd, cfg.slideshowSharedAlbumUrl, weakTv, SlideshowStore.currentApi());
                if (added > 0 && !isFinishing()) {
                    runOnUiThread(() -> {
                        boolean wasEmpty = items.isEmpty();
                        reloadMedia();
                        if (wasEmpty && !items.isEmpty()) advance();
                    });
                }
            }, "slideshow-sync").start();
        }
        updateClock();
        handler.postDelayed(clockTick, 15_000L);
        if (!items.isEmpty()) advance();
    }

    private void buildUi() {
        Typeface tf = Typeface.MONOSPACE;
        FrameLayout outer = new FrameLayout(this);
        outer.setBackgroundColor(t.bg);
        int pad = 20;
        outer.setPadding(pad, pad, pad, pad);

        // Hyprland-like tiled outer frame (2px crisp border, zero Mac dots)
        LinearLayout tile = new LinearLayout(this);
        tile.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable frameBg = new GradientDrawable();
        frameBg.setColor(t.bg);
        frameBg.setStroke(3, t.accent);
        tile.setBackground(frameBg);

        // Top minimal Waybar-style header strip
        LinearLayout bar = new LinearLayout(this);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setPadding(20, 10, 20, 10);
        bar.setBackgroundColor(Color.argb(235, Color.red(t.bg), Color.green(t.bg), Color.blue(t.bg)));

        float density = getResources().getDisplayMetrics().density;
        boolean narrowHeader = isNarrowHeader(getResources().getConfiguration().screenWidthDp);

        TextView brand = new TextView(this);
        brand.setText(narrowHeader ? "OMARCHY TV" : "OMARCHY TV  //  SLIDESHOW");
        brand.setTypeface(tf, Typeface.BOLD);
        brand.setTextColor(t.accent);
        brand.setTextSize(TypedValue.COMPLEX_UNIT_SP, narrowHeader ? 13 : 15);
        brand.setPadding(0, 0, Math.round((narrowHeader ? 8 : 16) * density), 0);
        bar.addView(brand, new LinearLayout.LayoutParams(-2, -2));

        metaView = new TextView(this);
        metaView.setTypeface(tf);
        metaView.setTextColor(t.fgDim);
        metaView.setTextSize(TypedValue.COMPLEX_UNIT_SP, narrowHeader ? 11 : 14);
        metaView.setGravity(Gravity.END | Gravity.CENTER_VERTICAL);
        metaView.setPadding(0, 0, Math.round((narrowHeader ? 12 : 24) * density), 0);
        bar.addView(metaView, new LinearLayout.LayoutParams(0, -2, 1f));

        clockView = new TextView(this);
        clockView.setTypeface(tf, Typeface.BOLD);
        clockView.setTextColor(t.fgBright);
        clockView.setTextSize(TypedValue.COMPLEX_UNIT_SP, narrowHeader ? 12 : 16);
        bar.addView(clockView);

        for (TextView v : new TextView[]{brand, metaView, clockView}) {
            v.setSingleLine(true);
            v.setEllipsize(android.text.TextUtils.TruncateAt.END);
        }

        tile.addView(bar, new LinearLayout.LayoutParams(-1, -2));

        // Media stage
        FrameLayout stage = new FrameLayout(this);
        stage.setBackgroundColor(Color.BLACK);

        imgA = makeImageView();
        imgB = makeImageView();
        imgB.setAlpha(0f);
        stage.addView(imgA, new FrameLayout.LayoutParams(-1, -1));
        stage.addView(imgB, new FrameLayout.LayoutParams(-1, -1));

        video = new VideoView(this);
        video.setVisibility(View.GONE);
        FrameLayout.LayoutParams vlp = new FrameLayout.LayoutParams(-1, -1, Gravity.CENTER);
        stage.addView(video, vlp);

        emptyView = new TextView(this);
        emptyView.setText("No photos or videos yet.\nTo upload from your phone, open the main omarchytv menu\n-> Screensaver -> Upload photos & videos (QR)");
        emptyView.setTypeface(tf);
        emptyView.setTextColor(t.fg);
        emptyView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 18);
        emptyView.setGravity(Gravity.CENTER);
        emptyView.setVisibility(View.GONE);
        stage.addView(emptyView, new FrameLayout.LayoutParams(-1, -1));

        tile.addView(stage, new LinearLayout.LayoutParams(-1, 0, 1f));
        outer.addView(tile, new FrameLayout.LayoutParams(-1, -1));
        setContentView(outer);
    }

    static boolean isNarrowHeader(int screenWidthDp) {
        return screenWidthDp > 0 && screenWidthDp < 800;
    }

    private ImageView makeImageView() {
        ImageView iv = new ImageView(this);
        iv.setScaleType(ImageView.ScaleType.CENTER_CROP);
        return iv;
    }

    private void reloadMedia() {
        items.clear();
        List<SlideshowStore.MediaItem> all = SlideshowStore.listMedia(
                SlideshowStore.storeDir(this), cfg.slideshowFolder, SlideshowStore.currentApi());
        boolean allowVideo = !weakTv || cfg.slideshowVideoOnWeak;
        for (SlideshowStore.MediaItem m : all) {
            if (m.type.kind == SlideshowStore.MediaKind.VIDEO && !allowVideo) continue;
            items.add(m);
        }
        emptyView.setVisibility(items.isEmpty() ? View.VISIBLE : View.GONE);
    }

    private void updateClock() {
        Locale loc = Locale.getDefault();
        String d = new SimpleDateFormat("EEE d MMM", loc).format(new Date()).replace(".", "");
        String h = new SimpleDateFormat(android.text.format.DateFormat.is24HourFormat(this) ? "HH:mm" : "h:mm a", loc).format(new Date());
        clockView.setText(d + "  " + h);
    }

    private void advance() {
        handler.removeCallbacks(nextTick);
        if (items.isEmpty()) return;
        idx = (idx + 1) % items.size();
        showCurrent();
    }

    private void prev() {
        handler.removeCallbacks(nextTick);
        if (items.isEmpty()) return;
        idx = (idx - 1 + items.size()) % items.size();
        showCurrent();
    }

    private void showCurrent() {
        stopVideo();
        cancelAnim();
        SlideshowStore.MediaItem item = items.get(idx);
        String tag = String.format(Locale.ROOT, "%02d / %02d  ·  %s", idx + 1, items.size(),
                item.type.kind == SlideshowStore.MediaKind.VIDEO ? (muted ? "VIDEO (MUTED)" : "VIDEO") : "PHOTO");
        if (weakTv) tag += "  ·  LIGHT";
        metaView.setText(tag);

        if (item.type.kind == SlideshowStore.MediaKind.VIDEO) {
            showVideo(item);
        } else {
            showPhoto(item);
        }
    }

    private void showPhoto(SlideshowStore.MediaItem item) {
        video.setVisibility(View.GONE);
        imgA.setVisibility(View.VISIBLE);
        imgB.setVisibility(View.VISIBLE);
        int maxW = weakTv ? 1280 : 1920, maxH = weakTv ? 720 : 1080;
        Bitmap bmp = decodeSampled(item.file, maxW, maxH);
        if (bmp == null) {
            if (items.size() > 1) handler.postDelayed(nextTick, 300L);
            return;
        }
        ImageView front = useA ? imgA : imgB;
        ImageView back = useA ? imgB : imgA;
        useA = !useA;
        front.setImageBitmap(bmp);
        front.setScaleX(1f);
        front.setScaleY(1f);
        front.setAlpha(0f);
        front.bringToFront();

        long fadeMs = (cfg.slideshowReducedMotion || weakTv) ? 250L : 800L;
        ObjectAnimator fadeIn = ObjectAnimator.ofFloat(front, "alpha", 0f, 1f).setDuration(fadeMs);
        ObjectAnimator fadeOut = ObjectAnimator.ofFloat(back, "alpha", back.getAlpha(), 0f).setDuration(fadeMs);
        AnimatorSet set = new AnimatorSet();
        if (!cfg.slideshowReducedMotion && !weakTv) {
            long dur = cfg.slideshowIntervalSec * 1000L;
            ObjectAnimator sx = ObjectAnimator.ofFloat(front, "scaleX", 1.0f, 1.06f).setDuration(dur);
            ObjectAnimator sy = ObjectAnimator.ofFloat(front, "scaleY", 1.0f, 1.06f).setDuration(dur);
            set.playTogether(fadeIn, fadeOut, sx, sy);
        } else {
            set.playTogether(fadeIn, fadeOut);
        }
        activeAnim = set;
        set.start();

        if (!paused) handler.postDelayed(nextTick, cfg.slideshowIntervalSec * 1000L);
    }

    private void showVideo(SlideshowStore.MediaItem item) {
        // Hide previous photos so the letterbox around a video is black.
        for (ImageView img : new ImageView[]{imgA, imgB}) {
            img.setAlpha(0f);
            img.setImageDrawable(null);
            img.setVisibility(View.INVISIBLE);
        }
        video.setVisibility(View.VISIBLE);
        video.bringToFront();
        video.setVideoURI(Uri.fromFile(item.file));
        video.setOnPreparedListener(mp -> {
            activePlayer = mp;
            float vol = muted ? 0f : 1f;
            mp.setVolume(vol, vol);
            video.start();
            if (!paused && cfg.slideshowVideoMaxSec > 0) {
                handler.postDelayed(nextTick, cfg.slideshowVideoMaxSec * 1000L);
            }
        });
        video.setOnCompletionListener(mp -> {
            activePlayer = null;
            if (!paused) advance();
        });
        video.setOnErrorListener((mp, what, extra) -> {
            // Gracefully skip unsupported codecs without freezing
            activePlayer = null;
            if (items.size() > 1) handler.postDelayed(nextTick, 300L);
            return true;
        });
    }

    private void stopVideo() {
        activePlayer = null;
        if (video != null && video.isPlaying()) video.stopPlayback();
    }

    private void cancelAnim() {
        if (activeAnim != null) {
            activeAnim.cancel();
            activeAnim = null;
        }
    }

    private static Bitmap decodeSampled(File f, int maxW, int maxH) {
        try {
            BitmapFactory.Options o = new BitmapFactory.Options();
            o.inJustDecodeBounds = true;
            BitmapFactory.decodeFile(f.getAbsolutePath(), o);
            if (o.outWidth <= 0 || o.outHeight <= 0) return null;
            int sample = 1;
            while (o.outWidth / (sample * 2) >= maxW && o.outHeight / (sample * 2) >= maxH) sample *= 2;
            BitmapFactory.Options d = new BitmapFactory.Options();
            d.inSampleSize = sample;
            d.inPreferredConfig = Bitmap.Config.RGB_565;
            return BitmapFactory.decodeFile(f.getAbsolutePath(), d);
        } catch (Throwable e) {
            return null;
        }
    }

    @Override
    public boolean dispatchKeyEvent(KeyEvent e) {
        if (e.getAction() != KeyEvent.ACTION_DOWN) return true;
        int kc = e.getKeyCode();
        if (asSaver) {
            if (kc == KeyEvent.KEYCODE_M || kc == KeyEvent.KEYCODE_MUTE || kc == KeyEvent.KEYCODE_VOLUME_MUTE) {
                toggleMute();
                return true;
            }
            finish();
            overridePendingTransition(0, 0);
            return true;
        }
        if (kc == KeyEvent.KEYCODE_DPAD_RIGHT) { advance(); return true; }
        if (kc == KeyEvent.KEYCODE_DPAD_LEFT) { prev(); return true; }
        if (kc == KeyEvent.KEYCODE_M || kc == KeyEvent.KEYCODE_MUTE || kc == KeyEvent.KEYCODE_VOLUME_MUTE) { toggleMute(); return true; }
        if (kc == KeyEvent.KEYCODE_DPAD_CENTER || kc == KeyEvent.KEYCODE_ENTER || kc == KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE) {
            paused = !paused;
            if (paused) handler.removeCallbacks(nextTick);
            else handler.postDelayed(nextTick, cfg.slideshowIntervalSec * 1000L);
            return true;
        }
        if (kc == KeyEvent.KEYCODE_BACK || kc == KeyEvent.KEYCODE_ESCAPE) {
            finish();
            return true;
        }
        return super.dispatchKeyEvent(e);
    }

    private void toggleMute() {
        muted = !muted;
        if (activePlayer != null) {
            float v = muted ? 0f : 1f;
            try { activePlayer.setVolume(v, v); } catch (Exception ignored) {}
        }
    }

    @Override
    protected void onPause() {
        if (pendingEnable) {
            super.onPause();
            return;
        }
        handler.removeCallbacks(nextTick);
        handler.removeCallbacks(clockTick);
        cancelAnim();
        stopVideo();
        super.onPause();
        if (asSaver) finish();
    }
}
