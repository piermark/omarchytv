package com.omarchytv.home;

import android.app.Activity;
import android.app.AlertDialog;
import android.text.InputType;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.Window;
import android.view.WindowManager;
import android.view.inputmethod.EditorInfo;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

/**
 * Shared PIN entry dialog for Guest/Kids profile and Kiosk/Show mode (v2.26.1).
 * Positions the dialog above the TV's numeric IME keyboard (top gravity + adjustResize + no extract UI)
 * and submits directly on remote Enter / Numpad Enter / IME Done so OK is always reachable.
 */
final class PinDialog {
    interface OnSubmit {
        void onPin(String pin);
    }

    private PinDialog() {}

    static int imeOptions() {
        return EditorInfo.IME_ACTION_DONE | EditorInfo.IME_FLAG_NO_EXTRACT_UI;
    }

    static int softInputMode() {
        return WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE
                | WindowManager.LayoutParams.SOFT_INPUT_STATE_VISIBLE;
    }

    static int dialogGravity() {
        return Gravity.TOP | Gravity.CENTER_HORIZONTAL;
    }

    /** Very short screens (e.g. 640x320 landscape) leave little room above the keyboard. */
    static boolean compactScreen(int screenHeightDp) {
        return screenHeightDp > 0 && screenHeightDp < 400;
    }

    static int topOffsetDp(boolean compact) {
        return compact ? 0 : 24;
    }

    static boolean isSubmitAction(int actionId, KeyEvent event) {
        if (actionId == EditorInfo.IME_ACTION_DONE
                || actionId == EditorInfo.IME_ACTION_GO
                || actionId == EditorInfo.IME_ACTION_SEND) {
            return true;
        }
        return actionId == EditorInfo.IME_NULL
                && event != null
                && isSubmitKey(event.getKeyCode(), event.getAction());
    }

    static boolean isSubmitKey(int keyCode, int action) {
        return action == KeyEvent.ACTION_UP
                && (keyCode == KeyEvent.KEYCODE_ENTER || keyCode == KeyEvent.KEYCODE_NUMPAD_ENTER);
    }

    static AlertDialog show(Activity activity, OnSubmit onSubmit) {
        EditText in = new EditText(activity);
        in.setSingleLine(true);
        in.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_VARIATION_PASSWORD);
        in.setImeOptions(imeOptions());

        final boolean[] submitted = {false};
        final float density = activity.getResources().getDisplayMetrics().density;
        final boolean compact = compactScreen(activity.getResources().getConfiguration().screenHeightDp);
        AlertDialog.Builder builder = new AlertDialog.Builder(activity);
        Button compactOk = null, compactCancel = null;
        if (compact) {
            // One row so the input field and both buttons stay above the keyboard.
            LinearLayout row = new LinearLayout(activity);
            row.setOrientation(LinearLayout.HORIZONTAL);
            row.setGravity(Gravity.CENTER_VERTICAL);
            int pad = Math.round(16 * density);
            row.setPadding(pad, Math.round(4 * density), pad, Math.round(4 * density));
            TextView label = new TextView(activity);
            label.setText("PIN");
            label.setTextSize(18);
            label.setPadding(0, 0, Math.round(12 * density), 0);
            row.addView(label);
            row.addView(in, new LinearLayout.LayoutParams(0, -2, 1f));
            compactCancel = new Button(activity);
            compactCancel.setText("Cancel");
            compactOk = new Button(activity);
            compactOk.setText("OK");
            row.addView(compactCancel);
            row.addView(compactOk);
            builder.setView(row);
        } else {
            builder.setTitle("PIN")
                    .setView(in)
                    .setPositiveButton("OK", (d, w) -> {
                        if (!submitted[0]) {
                            submitted[0] = true;
                            onSubmit.onPin(in.getText().toString());
                        }
                    })
                    .setNegativeButton("Cancel", null);
        }
        AlertDialog dlg = builder.create();

        Runnable submitNow = () -> {
            if (!submitted[0]) {
                submitted[0] = true;
                String pin = in.getText().toString();
                dlg.dismiss();
                onSubmit.onPin(pin);
            }
        };

        if (compact) {
            final Button okButton = compactOk;
            final Button cancelButton = compactCancel;
            okButton.setOnClickListener(v -> submitNow.run());
            cancelButton.setOnClickListener(v -> dlg.dismiss());
        }

        in.setOnEditorActionListener((v, actionId, event) -> {
            if (isSubmitAction(actionId, event)) {
                submitNow.run();
                return true;
            }
            return false;
        });
        in.setOnKeyListener((v, keyCode, event) -> {
            if (event != null && isSubmitKey(keyCode, event.getAction())) {
                submitNow.run();
                return true;
            }
            return false;
        });

        Window w = dlg.getWindow();
        if (w != null) {
            w.setSoftInputMode(softInputMode());
            WindowManager.LayoutParams lp = w.getAttributes();
            lp.gravity = dialogGravity();
            lp.y = Math.round(topOffsetDp(compact) * density);
            w.setAttributes(lp);
        }
        dlg.show();
        if (compact && dlg.getWindow() != null) {
            int width = activity.getResources().getDisplayMetrics().widthPixels;
            dlg.getWindow().setLayout(Math.round(width * 0.85f), WindowManager.LayoutParams.WRAP_CONTENT);
        }
        in.requestFocus();
        return dlg;
    }
}
