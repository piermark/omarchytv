package com.omarchytv.home;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.text.InputType;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.GridLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.List;

/**
 * v2.26 guest / kids profile screen: only the allowed apps, no Settings, no menu. Back does not leave the profile.
 * Exit: the PIN when one is configured, otherwise Left Right Left Right. Shown by MainActivity while the profile is on.
 */
public class GuestProfileActivity extends Activity {
    private static volatile boolean unlocked;
    private static final int[] COMBO = {KeyEvent.KEYCODE_DPAD_LEFT, KeyEvent.KEYCODE_DPAD_RIGHT,
            KeyEvent.KEYCODE_DPAD_LEFT, KeyEvent.KEYCODE_DPAD_RIGHT};
    private final List<Integer> recent = new ArrayList<>();
    private GuestProfile profile;
    private int wrongPins;

    static GuestProfile current(Context c) {
        return GuestProfile.parse(LauncherConfig.readJson(c));
    }

    /** True when the profile is enabled and nobody unlocked it since. */
    static boolean shouldShow(Context c) {
        return !unlocked && current(c).enabled;
    }

    static void lock() {
        unlocked = false;
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        profile = current(this);
        if (!profile.enabled) {
            finish();
            return;
        }
        render();
    }

    private void render() {
        Theme t = Theme.cur();
        float d = getResources().getDisplayMetrics().density;
        int pad = Math.round(36 * d);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(t.bg);
        root.setPadding(pad, Math.round(24 * d), pad, pad);

        TextView head = new TextView(this);
        head.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        head.setTextSize(26f);
        head.setTextColor(t.accent);
        head.setText(profile.title() + " PROFILE");
        root.addView(head);

        TextView sub = new TextView(this);
        sub.setTypeface(Typeface.MONOSPACE);
        sub.setTextSize(14f);
        sub.setTextColor(t.fgDim);
        sub.setText("Only the apps chosen by the owner · Settings locked · "
                + (profile.hasPin() ? "hold OK on the exit tile and enter the PIN to leave" : "Left Right Left Right to leave"));
        sub.setPadding(0, Math.round(4 * d), 0, Math.round(18 * d));
        root.addView(sub);

        GridLayout grid = new GridLayout(this);
        grid.setColumnCount(4);
        PackageManager pm = getPackageManager();
        int shown = 0;
        View first = null;
        for (String pkg : profile.allowedApps) {
            Intent li = pm.getLeanbackLaunchIntentForPackage(pkg);
            if (li == null) li = pm.getLaunchIntentForPackage(pkg);
            CharSequence label;
            try {
                label = pm.getApplicationLabel(pm.getApplicationInfo(pkg, 0));
            } catch (PackageManager.NameNotFoundException e) {
                continue;
            }
            if (li == null) continue;
            final Intent launch = li;
            TextView tile = tile(label.toString(), t, d);
            tile.setOnClickListener(v -> {
                if (!profile.allows(pkg)) return;
                try {
                    startActivity(launch);
                } catch (RuntimeException ignored) {
                }
            });
            grid.addView(tile);
            if (first == null) first = tile;
            shown++;
        }
        TextView exit = tile(profile.hasPin() ? "Leave (PIN)" : "Leave", t, d);
        exit.setOnClickListener(v -> askExit());
        grid.addView(exit);
        if (first == null) first = exit;
        if (shown == 0) {
            TextView none = new TextView(this);
            none.setText("No apps allowed in this profile.");
            none.setTextColor(t.fg);
            none.setTypeface(Typeface.MONOSPACE);
            root.addView(none);
        }
        ScrollView sv = new ScrollView(this);
        sv.addView(grid, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        root.addView(sv, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));
        setContentView(root);
        first.requestFocus();
    }

    private TextView tile(String text, Theme t, float d) {
        TextView v = new TextView(this);
        v.setText(text);
        v.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        v.setTextSize(18f);
        v.setTextColor(t.fgBright);
        v.setGravity(Gravity.CENTER);
        v.setFocusable(true);
        v.setClickable(true);
        int w = Math.round(200 * d), h = Math.round(96 * d), m = Math.round(8 * d);
        GridLayout.LayoutParams lp = new GridLayout.LayoutParams();
        lp.width = w;
        lp.height = h;
        lp.setMargins(m, m, m, m);
        v.setLayoutParams(lp);
        paint(v, false, t);
        v.setOnFocusChangeListener((view, f) -> paint((TextView) view, f, t));
        return v;
    }

    private void paint(TextView v, boolean focused, Theme t) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(focused ? t.selection : t.bgDark);
        g.setStroke(Math.round((focused ? 3 : 1) * getResources().getDisplayMetrics().density), focused ? t.accent : t.muted);
        v.setBackground(g);
    }

    private void askExit() {
        if (!profile.hasPin()) {
            SafeToast.show(this, "Left Right Left Right to leave", android.widget.Toast.LENGTH_SHORT);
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
                    if (profile.checkPin(in.getText().toString())) leave();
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
        if (kc == KeyEvent.KEYCODE_MENU || kc == KeyEvent.KEYCODE_SETTINGS) return true;   // no settings access
        if (kc == KeyEvent.KEYCODE_BACK) {
            if (e.getAction() == KeyEvent.ACTION_UP) askExit();
            return true;
        }
        if (!profile.hasPin() && e.getAction() == KeyEvent.ACTION_DOWN && e.getRepeatCount() == 0) {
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
        return super.dispatchKeyEvent(e);
    }
}
