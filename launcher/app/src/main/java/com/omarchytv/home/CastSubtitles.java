package com.omarchytv.home;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

import com.omarchytv.home.CastSubtitleStyle.Field;

import java.text.NumberFormat;
import java.util.Locale;

/** A single text layer for playback and live preview. The editor never touches the player. */
final class CastSubtitles {
    private static final int WRAP = ViewGroup.LayoutParams.WRAP_CONTENT;
    private static final int MATCH = ViewGroup.LayoutParams.MATCH_PARENT;
    private static final Field[] FIELDS = Field.values();
    private static final int[] LABELS = {R.string.set_text, R.string.cast_sub_color, R.string.cast_sub_background,
            R.string.cast_sub_opacity, R.string.cast_sub_position};
    private static final int[] INKS = {R.string.cast_sub_white, R.string.cast_sub_yellow, R.string.cast_sub_cyan,
            R.string.cast_sub_green, R.string.cast_sub_black};
    private static final int[] BACKGROUNDS = {R.string.cast_sub_black, R.string.cast_sub_navy, R.string.cast_sub_white};
    private static final int[] POSITIONS = {R.string.cast_sub_bottom, R.string.cast_sub_center, R.string.cast_sub_top};
    private static final int[] GRAVITIES = {Gravity.BOTTOM, Gravity.CENTER_VERTICAL, Gravity.TOP};

    private final FrameLayout root;
    private final Context context;
    private final SharedPreferences prefs;
    private final TextView text;
    private final FrameLayout layer;
    private final int panelWidth;
    private final int gap;
    private final Runnable onClose;
    private CastSubtitleStyle style;
    private CharSequence cue = "";
    private LinearLayout panel;
    private int selected;

    CastSubtitles(FrameLayout root, Runnable onClose) {
        this.root = root;
        this.onClose = onClose;
        context = root.getContext();
        prefs = context.getSharedPreferences("cast_subtitles", Context.MODE_PRIVATE);
        style = new CastSubtitleStyle(prefs.getAll());
        text = new TextView(context);
        text.setGravity(Gravity.CENTER);
        // Preserve the original pixel insets and shadow at the default size.
        text.setPadding(48, 8, 48, 8);
        text.setVisibility(View.GONE);
        panelWidth = CastUi.dp(context, 356);
        gap = CastUi.dp(context, 20);
        layer = new FrameLayout(context);
        layer.addView(text);
        root.addView(layer);
        apply();
    }

    private void apply() {
        int color = style.value(Field.TEXT);
        text.setTextSize(style.value(Field.SIZE));
        text.setTextColor(color);
        text.setShadowLayer(6, 0, 0, color == 0xFF000000 ? 0xFFFFFFFF : 0xFF000000);
        text.setBackgroundColor(style.background());
        int gravity = GRAVITIES[style.value(Field.POSITION)];
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(WRAP, WRAP, gravity | Gravity.CENTER_HORIZONTAL);
        if (gravity == Gravity.BOTTOM) lp.bottomMargin = 64;
        if (gravity == Gravity.TOP) lp.topMargin = 64;
        // Reserve space for the editor even when the current cue wraps onto several lines.
        FrameLayout.LayoutParams area = new FrameLayout.LayoutParams(MATCH, MATCH);
        if (editing()) area.setMarginEnd(panelWidth + 2 * gap);
        layer.setLayoutParams(area);
        text.setLayoutParams(lp);
    }

    void cue(CharSequence next) {
        cue = next;
        text.setText(editing() && next.length() == 0 ? context.getString(R.string.cast_sub_preview) : next);
        text.setVisibility(editing() || next.length() > 0 ? View.VISIBLE : View.GONE);
    }

    boolean atBottom() {
        return GRAVITIES[style.value(Field.POSITION)] == Gravity.BOTTOM;
    }

    boolean editing() {
        return panel != null;
    }

    void open() {
        if (editing()) return;
        Theme t = Theme.cur();
        panel = new LinearLayout(context);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setBackground(CastUi.pane(context));
        int p = CastUi.dp(context, 14);
        panel.setPadding(p, p, p, p);
        TextView title = CastUi.label(context, context.getString(R.string.cast_sub_title), 20, t.accent);
        title.setPadding(p / 2, 0, 0, p);
        panel.addView(title);
        for (int i = 0; i <= FIELDS.length; i++) {
            final int index = i;
            LinearLayout row = new LinearLayout(context);
            row.setGravity(Gravity.CENTER_VERTICAL);
            row.setPadding(p / 2, p * 3 / 4, p / 2, p * 3 / 4);
            row.setFocusable(true);
            row.setOnClickListener(v -> confirm(index));
            row.setOnFocusChangeListener((v, focused) -> {
                if (focused) selected = index;
                v.setBackgroundColor(focused ? t.accent : 0);
                for (int child = 0; child < row.getChildCount(); child++) {
                    ((TextView) row.getChildAt(child)).setTextColor(focused ? t.bg : t.fgBright);
                }
            });
            int label = i == FIELDS.length ? R.string.cast_sub_reset : LABELS[i];
            row.addView(CastUi.label(context, context.getString(label), 14, t.fgBright),
                    new LinearLayout.LayoutParams(0, WRAP, 1));
            if (i < FIELDS.length) {
                TextView value = CastUi.label(context, "", 14, t.fg);
                value.setGravity(Gravity.CENTER_VERTICAL);
                value.setCompoundDrawablePadding(CastUi.dp(context, 6));
                row.addView(value);
                updateValue(value, FIELDS[i]);
            }
            panel.addView(row, new LinearLayout.LayoutParams(MATCH, WRAP));
        }
        TextView hint = CastUi.label(context, context.getString(R.string.cast_sub_keys), 13, t.fg);
        hint.setPadding(p / 2, p, 0, 0);
        panel.addView(hint);
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(panelWidth, WRAP, Gravity.END | Gravity.CENTER_VERTICAL);
        lp.setMarginEnd(gap);
        root.addView(panel, lp);
        selected = 0;
        row(0).requestFocus();
        apply();
        cue(cue);
    }

    private LinearLayout row(int i) {
        return (LinearLayout) panel.getChildAt(i + 1);
    }

    private void updateValue(TextView view, Field field) {
        Locale locale = context.getResources().getConfiguration().getLocales().get(0);
        String label = switch (field) {
            case SIZE -> NumberFormat.getIntegerInstance(locale).format(style.value(field));
            case TEXT -> context.getString(INKS[style.index(field)]);
            case BACKGROUND -> context.getString(BACKGROUNDS[style.index(field)]);
            case OPACITY -> NumberFormat.getPercentInstance(locale).format(style.value(field) / 100.0);
            case POSITION -> context.getString(POSITIONS[style.index(field)]);
        };
        view.setText(context.getString(R.string.cast_sub_value, label));
        if (field == Field.TEXT || field == Field.BACKGROUND) {
            GradientDrawable swatch = new GradientDrawable();
            int size = CastUi.dp(context, 12);
            swatch.setBounds(0, 0, size, size);
            swatch.setColor(style.value(field));
            swatch.setStroke(1, Theme.cur().fgDim);
            view.setCompoundDrawablesRelative(swatch, null, null, null);
        }
    }

    boolean key(KeyEvent event) {
        int code = event.getKeyCode();
        switch (code) {
            case KeyEvent.KEYCODE_DPAD_UP:
            case KeyEvent.KEYCODE_DPAD_DOWN:
                int next = selected + (code == KeyEvent.KEYCODE_DPAD_DOWN ? 1 : -1);
                if (next >= 0 && next <= FIELDS.length) row(next).requestFocus();
                return true;
            case KeyEvent.KEYCODE_DPAD_LEFT:
            case KeyEvent.KEYCODE_DPAD_RIGHT:
                if (selected < FIELDS.length) {
                    Field field = FIELDS[selected];
                    style.step(field, code == KeyEvent.KEYCODE_DPAD_RIGHT ? 1 : -1);
                    updateValue((TextView) row(selected).getChildAt(1), field);
                    apply();
                }
                return true;
            case KeyEvent.KEYCODE_DPAD_CENTER:
            case KeyEvent.KEYCODE_ENTER:
                if (event.getRepeatCount() == 0) confirm(selected);
                return true;
            case KeyEvent.KEYCODE_BACK:
            case KeyEvent.KEYCODE_CAPTIONS:
                if (event.getRepeatCount() == 0) close(false);
                return true;
            default:
                return false;
        }
    }

    private void confirm(int index) {
        if (index == FIELDS.length) {
            style.reset();
            for (int i = 0; i < FIELDS.length; i++) updateValue((TextView) row(i).getChildAt(1), FIELDS[i]);
            row(0).requestFocus();
            apply();
        } else {
            close(true);
        }
    }

    void close(boolean save) {
        if (!editing()) return;
        if (save) {
            SharedPreferences.Editor editor = prefs.edit();
            for (Field field : FIELDS) editor.putInt(field.name(), style.index(field));
            editor.apply();
        } else {
            style = new CastSubtitleStyle(prefs.getAll());
        }
        root.removeView(panel);
        panel = null;
        apply();
        cue(cue);
        onClose.run();
    }
}
