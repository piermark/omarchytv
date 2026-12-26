package com.omarchytv.home;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Typeface;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.WebView;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.TextView;

import java.io.InputStream;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/** v2.26 show / kiosk mode screen (see {@link KioskMode}). Back never leaves it. */
public class KioskActivity extends Activity {
    private static volatile boolean unlocked;
    private static final int[] COMBO = {KeyEvent.KEYCODE_DPAD_UP, KeyEvent.KEYCODE_DPAD_DOWN,
            KeyEvent.KEYCODE_DPAD_UP, KeyEvent.KEYCODE_DPAD_DOWN};
    private final List<Integer> recent = new ArrayList<>();
    private final Handler handler = new Handler(Looper.getMainLooper());
    private KioskMode kiosk;
    private WebView web;
    private ImageView slide;
    private final List<String> slides = new ArrayList<>();
    private int slideAt;
    private int wrongPins;
    private boolean launchedApp;

    static boolean shouldShow(Context c) {
        return !unlocked && KioskMode.parse(LauncherConfig.readJson(c)).enabled;
    }

    private final Runnable nextSlide = new Runnable() {
        @Override
        public void run() {
            if (slides.isEmpty() || slide == null) return;
            slideAt = (slideAt + 1) % slides.size();
            showSlide();
            handler.postDelayed(this, kiosk.intervalSec * 1000L);
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        kiosk = KioskMode.parse(LauncherConfig.readJson(this));
        if (!kiosk.enabled) {
            finish();
            return;
        }
        Theme t = Theme.cur();
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(t.bg);
        if ("page".equals(kiosk.mode)) {
            web = new WebView(this);
            web.getSettings().setJavaScriptEnabled(true);
            web.getSettings().setDomStorageEnabled(true);
            web.getSettings().setMediaPlaybackRequiresUserGesture(false);
            web.setWebViewClient(new android.webkit.WebViewClient() {
                @Override
                public boolean onRenderProcessGone(WebView v, android.webkit.RenderProcessGoneDetail d) {
                    // renderer died (low-RAM TV): reload the page instead of letting the launcher die
                    ViewGroup parent = (ViewGroup) v.getParent();
                    if (parent != null) parent.removeView(v);
                    v.destroy();
                    web = null;
                    if (parent != null && !isFinishing()) recreate();
                    return true;
                }
            });
            web.loadUrl(kiosk.url);
            root.addView(web, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        } else if ("slideshow".equals(kiosk.mode)) {
            slide = new ImageView(this);
            slide.setScaleType(ImageView.ScaleType.CENTER_CROP);
            root.addView(slide, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
            listSlides();
            showSlide();
        } else {
            TextView msg = new TextView(this);
            msg.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
            msg.setTextSize(22f);
            msg.setTextColor(t.accent);
            msg.setGravity(Gravity.CENTER);
            msg.setText("SHOW MODE");
            root.addView(msg, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        }
        TextView badge = new TextView(this);
        badge.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        badge.setTextSize(12f);
        badge.setTextColor(t.bg);
        badge.setBackgroundColor(t.accent);
        int pad = Math.round(8 * getResources().getDisplayMetrics().density);
        badge.setPadding(pad, pad / 2, pad, pad / 2);
        badge.setText("SHOW MODE · " + kiosk.mode.toUpperCase() + " · " + (kiosk.hasPin() ? "Menu: PIN to exit" : "Up Down Up Down to exit"));
        FrameLayout.LayoutParams bl = new FrameLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.BOTTOM | Gravity.END);
        bl.rightMargin = pad * 2;
        bl.bottomMargin = pad * 2;
        root.addView(badge, bl);
        setContentView(root);
    }

    private void listSlides() {
        try {
            String[] themes = getAssets().list("wallpapers");
            if (themes == null) return;
            Arrays.sort(themes);
            String cur = Theme.cur().name;
            List<String> order = new ArrayList<>(Arrays.asList(themes));
            if (order.remove(cur)) order.add(0, cur);
            for (String th : order) {
                String[] files = getAssets().list("wallpapers/" + th);
                if (files == null) continue;
                Arrays.sort(files);
                for (String f : files) if (f.endsWith(".webp") || f.endsWith(".jpg") || f.endsWith(".png")) slides.add("wallpapers/" + th + "/" + f);
                if (!th.equals(cur) && slides.size() > 12) break;
            }
        } catch (Exception ignored) {
        }
    }

    private void showSlide() {
        if (slides.isEmpty() || slide == null) return;
        try (InputStream in = getAssets().open(slides.get(slideAt))) {
            BitmapFactory.Options o = new BitmapFactory.Options();
            o.inSampleSize = 1;
            Bitmap b = BitmapFactory.decodeStream(in, null, o);
            slide.setImageBitmap(b);
        } catch (Exception ignored) {
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (kiosk == null || !kiosk.enabled) return;
        if ("app".equals(kiosk.mode)) {
            Intent li = getPackageManager().getLeanbackLaunchIntentForPackage(kiosk.app);
            if (li == null) li = getPackageManager().getLaunchIntentForPackage(kiosk.app);
            if (li != null) {
                final Intent launch = li;
                // wait a moment so the exit combo / PIN can be entered on this screen after leaving the app
                handler.postDelayed(() -> {
                    if (isFinishing() || unlocked) return;
                    try {
                        startActivity(launch);
                        launchedApp = true;
                    } catch (RuntimeException ignored) {
                    }
                }, 4000);
            }
        } else if ("slideshow".equals(kiosk.mode)) {
            handler.removeCallbacks(nextSlide);
            handler.postDelayed(nextSlide, kiosk.intervalSec * 1000L);
        }
    }

    @Override
    protected void onPause() {
        handler.removeCallbacksAndMessages(null);
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        if (web != null) web.destroy();
        super.onDestroy();
    }

    private void askExit() {
        if (!kiosk.hasPin()) {
            SafeToast.show(this, "Up Down Up Down to exit show mode", android.widget.Toast.LENGTH_SHORT);
            return;
        }
        if (wrongPins >= 5) {
            SafeToast.show(this, "Too many wrong PINs", android.widget.Toast.LENGTH_SHORT);
            return;
        }
        EditText in = new EditText(this);
        in.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_VARIATION_PASSWORD);
        new AlertDialog.Builder(this).setTitle("PIN").setView(in)
                .setPositiveButton("OK", (dlg, w) -> {
                    if (kiosk.checkPin(in.getText().toString())) leave();
                    else {
                        wrongPins++;
                        SafeToast.show(this, "Wrong PIN", android.widget.Toast.LENGTH_SHORT);
                    }
                })
                .setNegativeButton("Cancel", null).show();
    }

    private void leave() {
        unlocked = true;
        finish();
    }

    @Override
    public boolean dispatchKeyEvent(KeyEvent e) {
        int kc = e.getKeyCode();
        if (kc == KeyEvent.KEYCODE_BACK) return true;
        if (kc == KeyEvent.KEYCODE_MENU) {
            if (e.getAction() == KeyEvent.ACTION_UP) askExit();
            return true;
        }
        if (!kiosk.hasPin() && e.getAction() == KeyEvent.ACTION_DOWN && e.getRepeatCount() == 0) {
            recent.add(kc);
            while (recent.size() > COMBO.length) recent.remove(0);
            if (recent.size() == COMBO.length) {
                boolean ok = true;
                for (int i = 0; i < COMBO.length; i++) ok &= recent.get(i) == COMBO[i];
                if (ok) {
                    leave();
                    return true;
                }
            }
        }
        if ("page".equals(kiosk.mode)) return super.dispatchKeyEvent(e);
        return true;
    }

    @Override
    public void onBackPressed() {
        // locked
    }
}
