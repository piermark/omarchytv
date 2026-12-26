package com.omarchytv.home;

import android.app.Activity;
import android.app.Application;
import android.content.Context;
import android.content.ContextWrapper;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.lang.ref.WeakReference;

/**
 * Safe wrapper around Android {@link Toast}.
 * <p>
 * On Android 7.0/7.1 (API 24-25), a slow main-thread startup can let the system toast IPC token
 * expire before {@code Toast$TN.handleShow} runs, throwing {@link WindowManager.BadTokenException}
 * asynchronously on the main looper. Without proxying the global {@code WindowManager}, this helper
 * routes Android 7 notices to a non-focusable in-app banner on the active {@link Activity} and wraps
 * every {@link Toast#show()} call so any {@code BadTokenException} or {@code RuntimeException} falls
 * back to the in-app banner instead of crashing the launcher.
 */
final class SafeToast {
    static final int LENGTH_SHORT = Toast.LENGTH_SHORT;
    static final int LENGTH_LONG = Toast.LENGTH_LONG;

    private static final String BANNER_TAG = "omarchytv_safe_toast_banner";
    private static final long SHORT_MS = 2000L;
    private static final long LONG_MS = 3500L;

    private static final Handler MAIN = new Handler(Looper.getMainLooper());
    private static volatile WeakReference<Activity> topActivity = new WeakReference<>(null);
    private static volatile boolean lifecycleRegistered;

    interface Delivery {
        int sdkInt();
        boolean hasActiveActivity();
        void showSystemToast(CharSequence msg, int duration);
        boolean showInAppBanner(CharSequence msg, int duration);
    }

    private SafeToast() {
    }

    static void init(Application app) {
        if (app == null || lifecycleRegistered) return;
        lifecycleRegistered = true;
        app.registerActivityLifecycleCallbacks(new Application.ActivityLifecycleCallbacks() {
            @Override public void onActivityCreated(Activity a, Bundle b) {}
            @Override public void onActivityStarted(Activity a) { topActivity = new WeakReference<>(a); }
            @Override public void onActivityResumed(Activity a) { topActivity = new WeakReference<>(a); }
            @Override public void onActivityPaused(Activity a) {
                if (topActivity.get() == a) topActivity = new WeakReference<>(null);
            }
            @Override public void onActivityStopped(Activity a) {
                if (topActivity.get() == a) topActivity = new WeakReference<>(null);
            }
            @Override public void onActivitySaveInstanceState(Activity a, Bundle b) {}
            @Override public void onActivityDestroyed(Activity a) {
                if (topActivity.get() == a) topActivity = new WeakReference<>(null);
            }
        });
    }

    /** Core decision logic, testable on JVM without Android framework classes. */
    static void deliver(CharSequence msg, int duration, Delivery d) {
        if (msg == null || msg.length() == 0 || d == null) return;
        int sdk = d.sdkInt();
        // API 24-25 (Android 7.0/7.1): Toast$TN.handleShow can crash asynchronously with BadTokenException
        // when startup is slow. Prefer the in-app banner whenever an Activity window is live.
        if (sdk >= 24 && sdk <= 25 && d.hasActiveActivity()) {
            if (d.showInAppBanner(msg, duration)) return;
        }
        try {
            d.showSystemToast(msg, duration);
        } catch (RuntimeException badTokenOrWindowError) {
            try {
                d.showInAppBanner(msg, duration);
            } catch (RuntimeException ignored) {
                // Never crash the app over a transient notice.
            }
        }
    }

    static void show(Context c, int resId, int duration) {
        if (c == null) return;
        CharSequence msg;
        try {
            msg = c.getString(resId);
        } catch (RuntimeException e) {
            return;
        }
        show(c, msg, duration);
    }

    static void show(Context c, CharSequence msg, int duration) {
        if (c == null || msg == null || msg.length() == 0) return;
        Runnable r = () -> deliver(msg, duration, new Delivery() {
            @Override public int sdkInt() { return Build.VERSION.SDK_INT; }
            @Override public boolean hasActiveActivity() { return resolveActivity(c) != null; }
            @Override public void showSystemToast(CharSequence text, int dur) {
                Toast.makeText(c.getApplicationContext(), text, dur).show();
            }
            @Override public boolean showInAppBanner(CharSequence text, int dur) {
                return showBannerOnActivity(resolveActivity(c), text, dur);
            }
        });
        if (Looper.myLooper() == Looper.getMainLooper()) r.run();
        else MAIN.post(r);
    }

    /** Shows a pre-built custom Toast (e.g. from ThemedUi), falling back to the in-app banner on failure. */
    static void showCustom(Context c, Toast customToast, CharSequence fallbackMsg, int duration) {
        if (c == null || fallbackMsg == null || fallbackMsg.length() == 0) return;
        Runnable r = () -> deliver(fallbackMsg, duration, new Delivery() {
            @Override public int sdkInt() { return Build.VERSION.SDK_INT; }
            @Override public boolean hasActiveActivity() { return resolveActivity(c) != null; }
            @Override public void showSystemToast(CharSequence text, int dur) {
                if (customToast != null) customToast.show();
                else Toast.makeText(c.getApplicationContext(), text, dur).show();
            }
            @Override public boolean showInAppBanner(CharSequence text, int dur) {
                return showBannerOnActivity(resolveActivity(c), text, dur);
            }
        });
        if (Looper.myLooper() == Looper.getMainLooper()) r.run();
        else MAIN.post(r);
    }

    static Activity currentActivity() {
        Activity top = topActivity.get();
        return (top != null && !top.isFinishing() && !top.isDestroyed()) ? top : null;
    }

    private static Activity resolveActivity(Context c) {
        Context cur = c;
        while (cur instanceof ContextWrapper) {
            if (cur instanceof Activity) {
                Activity a = (Activity) cur;
                if (!a.isFinishing() && !a.isDestroyed()) return a;
                break;
            }
            cur = ((ContextWrapper) cur).getBaseContext();
        }
        Activity top = topActivity.get();
        if (top != null && !top.isFinishing() && !top.isDestroyed()) return top;
        return null;
    }

    static boolean showBannerOnActivity(Activity act, CharSequence msg, int duration) {
        if (act == null || act.isFinishing() || act.isDestroyed()) return false;
        View rootView = act.findViewById(android.R.id.content);
        if (!(rootView instanceof ViewGroup)) return false;
        ViewGroup parent = (ViewGroup) rootView;

        View prev = parent.findViewWithTag(BANNER_TAG);
        if (prev != null) parent.removeView(prev);

        Theme t = Theme.cur();
        int[] pal = ThemedUi.dialogPalette(t);
        float d = act.getResources().getDisplayMetrics().density;

        TextView tv = new TextView(act);
        tv.setTag(BANNER_TAG);
        tv.setText(msg);
        tv.setTextColor(pal[2]);
        tv.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        tv.setTextSize(15f);
        tv.setGravity(Gravity.CENTER);
        tv.setFocusable(false);
        tv.setFocusableInTouchMode(false);
        tv.setClickable(false);
        int px = Math.round(18 * d), py = Math.round(10 * d);
        tv.setPadding(px, py, px, py);

        GradientDrawable bg = new GradientDrawable();
        bg.setColor(pal[0]);
        bg.setStroke(Math.max(2, Math.round(2 * d)), pal[1]);
        bg.setCornerRadius(6f * d);
        tv.setBackground(bg);

        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT,
                Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL);
        lp.bottomMargin = Math.round(36 * d);
        lp.leftMargin = Math.round(32 * d);
        lp.rightMargin = Math.round(32 * d);
        parent.addView(tv, lp);

        long delayMs = (duration == LENGTH_LONG) ? LONG_MS : SHORT_MS;
        tv.postDelayed(() -> {
            if (tv.getParent() instanceof ViewGroup) {
                ((ViewGroup) tv.getParent()).removeView(tv);
            }
        }, delayMs);
        return true;
    }
}
