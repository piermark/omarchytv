package com.omarchytv.home;

import android.app.Activity;
import android.app.AlertDialog;
import android.text.InputType;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.Window;
import android.view.WindowManager;
import android.view.inputmethod.EditorInfo;
import android.widget.EditText;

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
        AlertDialog dlg = new AlertDialog.Builder(activity)
                .setTitle("PIN")
                .setView(in)
                .setPositiveButton("OK", (d, w) -> {
                    if (!submitted[0]) {
                        submitted[0] = true;
                        onSubmit.onPin(in.getText().toString());
                    }
                })
                .setNegativeButton("Cancel", null)
                .create();

        Runnable submitNow = () -> {
            if (!submitted[0]) {
                submitted[0] = true;
                String pin = in.getText().toString();
                dlg.dismiss();
                onSubmit.onPin(pin);
            }
        };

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
            lp.y = Math.round(24 * activity.getResources().getDisplayMetrics().density);
            w.setAttributes(lp);
        }
        dlg.show();
        in.requestFocus();
        return dlg;
    }
}
