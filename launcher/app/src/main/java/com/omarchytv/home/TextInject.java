package com.omarchytv.home;

import android.app.Activity;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.widget.EditText;

import org.json.JSONObject;

import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * v2.26: Types text sent from the paired PC keyboard into the currently focused TV text field.
 * First checks OmarchyTV's own active Activity for a focused {@link EditText}, then falls back to
 * the opt-in {@link KeyMapService} accessibility input focus for other apps (YouTube search, Wi-Fi password).
 */
final class TextInject {
    static final int MAX_LEN = 512;
    private static final Handler MAIN = new Handler(Looper.getMainLooper());

    private TextInject() {}

    /** Strip unsafe control chars (keep printable + tab/space) and cap length. */
    static String sanitize(String raw) {
        if (raw == null) return "";
        StringBuilder sb = new StringBuilder(Math.min(raw.length(), MAX_LEN));
        for (int i = 0; i < raw.length() && sb.length() < MAX_LEN; i++) {
            char ch = raw.charAt(i);
            if (ch == '\r' || ch == '\n') continue;
            if (ch == '\t' || ch >= 0x20) sb.append(ch);
        }
        return sb.toString();
    }

    static JSONObject inject(String rawText, boolean submit, boolean append) {
        String text = sanitize(rawText);
        JSONObject out = new JSONObject();
        try {
            if (text.isEmpty()) {
                return out.put("ok", false).put("reason", "empty_text");
            }
            if (injectIntoActivity(SafeToast.currentActivity(), text, submit, append)) {
                return out.put("ok", true).put("via", "activity");
            }
            if (KeyMapService.injectText(text, submit, append)) {
                return out.put("ok", true).put("via", "accessibility");
            }
            return out.put("ok", false).put("reason", "no_focused_field");
        } catch (Exception e) {
            try { return out.put("ok", false).put("reason", "error"); } catch (Exception ignored) { return out; }
        }
    }

    private static boolean injectIntoActivity(Activity act, String text, boolean submit, boolean append) {
        if (act == null || act.isFinishing() || act.isDestroyed()) return false;
        AtomicBoolean done = new AtomicBoolean(false);
        CountDownLatch latch = new CountDownLatch(1);
        Runnable r = () -> {
            try {
                View focus = act.getCurrentFocus();
                if (focus instanceof EditText) {
                    EditText et = (EditText) focus;
                    if (append && et.getText() != null) {
                        et.append(text);
                    } else {
                        et.setText(text);
                        et.setSelection(text.length());
                    }
                    if (submit) et.onEditorAction(EditorInfo.IME_ACTION_DONE);
                    done.set(true);
                }
            } catch (RuntimeException ignored) {
            } finally {
                latch.countDown();
            }
        };
        if (Looper.myLooper() == Looper.getMainLooper()) r.run();
        else {
            MAIN.post(r);
            try { latch.await(1500, TimeUnit.MILLISECONDS); } catch (InterruptedException ignored) {}
        }
        return done.get();
    }
}
