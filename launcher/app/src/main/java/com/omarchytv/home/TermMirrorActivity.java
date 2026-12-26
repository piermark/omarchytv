package com.omarchytv.home;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.graphics.Typeface;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.lang.ref.WeakReference;

/**
 * v2.26: Read-only PC terminal mirror on the TV (omarchy-link tv term).
 * Displays streamed text lines in large monospace type using the active Omarchy theme colours.
 * Never accepts text input or forwards keys back to the PC; closes automatically when the PC command exits.
 */
public class TermMirrorActivity extends Activity {
    static final int MAX_LINES = 80;
    static final int MAX_CHARS = 16_000;

    private static final Handler MAIN = new Handler(Looper.getMainLooper());
    private static volatile WeakReference<TermMirrorActivity> live = new WeakReference<>(null);
    private static volatile String latestTitle = "PC TERMINAL";
    private static volatile String latestBody = "";
    private static volatile boolean active;

    private TextView headerView;
    private TextView bodyView;
    private ScrollView scrollView;

    /** Strips ANSI escape codes and caps payload size for low-RAM TVs. */
    static String sanitizeText(String raw) {
        if (raw == null) return "";
        // Strip CSI / OSC ANSI escape sequences
        String clean = raw.replaceAll("\u001B\\[[0-9;?]*[ -/]*[@-~]", "")
                          .replaceAll("\u001B\\][^\u0007]*\u0007", "");
        if (clean.length() > MAX_CHARS) {
            clean = clean.substring(clean.length() - MAX_CHARS);
        }
        String[] lines = clean.split("\r?\n", -1);
        if (lines.length <= MAX_LINES) return clean;
        StringBuilder sb = new StringBuilder();
        for (int i = lines.length - MAX_LINES; i < lines.length; i++) {
            if (sb.length() > 0) sb.append('\n');
            sb.append(lines[i]);
        }
        return sb.toString();
    }

    static void updateFromLink(Context app, String title, String text) {
        latestTitle = (title == null || title.trim().isEmpty()) ? "PC TERMINAL" : title.trim();
        latestBody = sanitizeText(text);
        active = true;
        MAIN.post(() -> {
            TermMirrorActivity a = live.get();
            if (a != null && !a.isFinishing() && !a.isDestroyed()) {
                a.render();
            } else if (app != null) {
                try {
                    app.startActivity(new Intent(app, TermMirrorActivity.class)
                            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP));
                } catch (RuntimeException ignored) {
                }
            }
        });
    }

    static void stopFromLink() {
        active = false;
        latestBody = "";
        MAIN.post(() -> {
            TermMirrorActivity a = live.get();
            if (a != null && !a.isFinishing() && !a.isDestroyed()) {
                a.finish();
            }
        });
    }

    static boolean isActive() {
        return active;
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        Theme t = Theme.cur();
        int[] pal = ThemedUi.dialogPalette(t);
        float d = getResources().getDisplayMetrics().density;
        int pad = Math.round(28 * d);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(t.bg);
        root.setPadding(pad, Math.round(20 * d), pad, Math.round(20 * d));

        headerView = new TextView(this);
        headerView.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        headerView.setTextSize(18f);
        headerView.setTextColor(pal[4]);
        headerView.setPadding(0, 0, 0, Math.round(12 * d));
        headerView.setFocusable(false);
        root.addView(headerView, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        scrollView = new ScrollView(this);
        scrollView.setFocusable(false);
        bodyView = new TextView(this);
        bodyView.setTypeface(Typeface.MONOSPACE);
        bodyView.setTextSize(22f);
        bodyView.setTextColor(t.fgBright);
        bodyView.setLineSpacing(Math.round(4 * d), 1.08f);
        bodyView.setGravity(Gravity.TOP | Gravity.START);
        bodyView.setFocusable(false);
        scrollView.addView(bodyView, new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        root.addView(scrollView, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        setContentView(root);
        live = new WeakReference<>(this);
        render();
    }

    private void render() {
        if (headerView != null) {
            headerView.setText("READ-ONLY · " + latestTitle);
        }
        if (bodyView != null) {
            bodyView.setText(latestBody);
        }
        if (scrollView != null) {
            scrollView.post(() -> scrollView.fullScroll(ScrollView.FOCUS_DOWN));
        }
    }

    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        if (keyCode == KeyEvent.KEYCODE_BACK || keyCode == KeyEvent.KEYCODE_ESCAPE) {
            finish();
            return true;
        }
        // Strictly read-only: never forwards any remote key back to the PC.
        return true;
    }

    @Override
    protected void onDestroy() {
        if (live.get() == this) live = new WeakReference<>(null);
        super.onDestroy();
    }
}
