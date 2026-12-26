package com.omarchytv.home;

import android.app.AlertDialog;
import android.content.Context;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.widget.Button;
import android.widget.EditText;
import android.widget.TextView;
import android.widget.Toast;

/**
 * Applies the active Omarchy {@link Theme} to app-controlled dialogs, text input fields and in-app toast notices
 * so menus, notifications and input dialogs match the TV's theme instead of Android's stock palette.
 */
final class ThemedUi {
    private ThemedUi() {
    }

    /** Palette tuple {surface, border, text, hint, accent} resolved for the active theme. */
    static int[] dialogPalette(Theme t) {
        if (t == null) t = Theme.cur();
        return new int[]{t.bgDark, t.activeBorder, t.fgBright, t.fgDim, t.readableText(t.accent)};
    }

    /** Styles an already-shown AlertDialog window, its buttons, and any EditText children in theme colours. */
    static void styleDialog(AlertDialog dlg) {
        if (dlg == null) return;
        Theme t = Theme.cur();
        int[] pal = dialogPalette(t);
        Window w = dlg.getWindow();
        if (w != null) {
            GradientDrawable bg = new GradientDrawable();
            bg.setColor(pal[0]);
            bg.setStroke(2, pal[1]);
            bg.setCornerRadius(6f);
            w.setBackgroundDrawable(bg);
            View decor = w.getDecorView();
            if (decor != null) styleTree(decor, pal);
        }
        Button pos = dlg.getButton(AlertDialog.BUTTON_POSITIVE);
        Button neg = dlg.getButton(AlertDialog.BUTTON_NEGATIVE);
        if (pos != null) {
            pos.setTextColor(pal[4]);
            pos.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        }
        if (neg != null) {
            neg.setTextColor(pal[3]);
            neg.setTypeface(Typeface.MONOSPACE);
        }
    }

    private static void styleTree(View v, int[] pal) {
        if (v instanceof EditText) {
            EditText e = (EditText) v;
            e.setTextColor(pal[2]);
            e.setHintTextColor(pal[3]);
            e.setTypeface(Typeface.MONOSPACE);
            GradientDrawable fieldBg = new GradientDrawable();
            fieldBg.setColor(Theme.withAlpha(pal[2], 0.08f));
            fieldBg.setStroke(2, Theme.withAlpha(pal[4], 0.65f));
            fieldBg.setCornerRadius(4f);
            e.setBackground(fieldBg);
            int p = Math.round(10 * e.getResources().getDisplayMetrics().density);
            e.setPadding(p, p, p, p);
        } else if (v instanceof TextView && !(v instanceof Button)) {
            TextView tv = (TextView) v;
            tv.setTextColor(pal[2]);
            tv.setTypeface(Typeface.MONOSPACE);
        }
        if (v instanceof ViewGroup) {
            ViewGroup g = (ViewGroup) v;
            for (int i = 0; i < g.getChildCount(); i++) styleTree(g.getChildAt(i), pal);
        }
    }

    /** Shows a themed toast notification pill matching the active Omarchy theme. */
    @SuppressWarnings("deprecation")
    static void toast(Context c, CharSequence msg, int duration) {
        if (c == null || msg == null) return;
        Theme t = Theme.cur();
        int[] pal = dialogPalette(t);
        float d = c.getResources().getDisplayMetrics().density;
        TextView tv = new TextView(c);
        tv.setText(msg);
        tv.setTextColor(pal[2]);
        tv.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        tv.setTextSize(15f);
        tv.setGravity(Gravity.CENTER);
        int px = Math.round(18 * d), py = Math.round(10 * d);
        tv.setPadding(px, py, px, py);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(pal[0]);
        bg.setStroke(Math.max(2, Math.round(2 * d)), pal[1]);
        bg.setCornerRadius(6f * d);
        tv.setBackground(bg);
        Toast toast = new Toast(c.getApplicationContext());
        toast.setDuration(duration);
        toast.setView(tv);
        SafeToast.showCustom(c, toast, msg, duration);
    }
}
