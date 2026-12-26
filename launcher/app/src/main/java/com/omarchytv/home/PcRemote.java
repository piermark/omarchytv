package com.omarchytv.home;

import android.view.KeyEvent;

import java.util.ArrayDeque;

/**
 * v2.26 the TV remote controls the PC (opt-in, omarchytv.json "pcRemote": true, OFF by default).
 * The toggle sequence Up, Up, Down on the D-pad (within 2.5 s) enters or leaves "PC control" mode.
 * In that mode the D-pad, OK, Back, Play/Pause and media keys are forwarded to the paired PC over Omarchy Link
 * as a "pc_remote_key" event; the PC acts only on keys in its own allowlist. Pure logic, no Android views.
 */
final class PcRemote {
    static final long WINDOW_MS = 2500;
    private static final int[] TOGGLE = {KeyEvent.KEYCODE_DPAD_UP, KeyEvent.KEYCODE_DPAD_UP, KeyEvent.KEYCODE_DPAD_DOWN};

    private final ArrayDeque<Integer> recent = new ArrayDeque<>();
    private final ArrayDeque<Long> times = new ArrayDeque<>();
    private boolean active;

    boolean active() {
        return active;
    }

    void leave() {
        active = false;
        recent.clear();
        times.clear();
    }

    /** Feeds a key DOWN (repeat 0). Returns true when the toggle sequence just completed (mode flipped). */
    boolean feedToggle(int keyCode, long now) {
        while (!times.isEmpty() && now - times.peekFirst() > WINDOW_MS) {
            times.pollFirst();
            recent.pollFirst();
        }
        recent.addLast(keyCode);
        times.addLast(now);
        while (recent.size() > TOGGLE.length) {
            recent.pollFirst();
            times.pollFirst();
        }
        if (recent.size() == TOGGLE.length) {
            int i = 0;
            for (int k : recent) if (k != TOGGLE[i++]) return false;
            active = !active;
            recent.clear();
            times.clear();
            return true;
        }
        return false;
    }

    /** Remote key name sent to the PC, or null when the key is not forwarded. */
    static String remoteKey(int kc) {
        switch (kc) {
            case KeyEvent.KEYCODE_DPAD_UP: return "up";
            case KeyEvent.KEYCODE_DPAD_DOWN: return "down";
            case KeyEvent.KEYCODE_DPAD_LEFT: return "left";
            case KeyEvent.KEYCODE_DPAD_RIGHT: return "right";
            case KeyEvent.KEYCODE_DPAD_CENTER:
            case KeyEvent.KEYCODE_ENTER:
            case KeyEvent.KEYCODE_NUMPAD_ENTER: return "select";
            case KeyEvent.KEYCODE_BACK: return "back";
            case KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE: return "play_pause";
            case KeyEvent.KEYCODE_MEDIA_PLAY: return "play";
            case KeyEvent.KEYCODE_MEDIA_PAUSE: return "pause";
            case KeyEvent.KEYCODE_MEDIA_STOP: return "stop";
            case KeyEvent.KEYCODE_MEDIA_NEXT: return "next";
            case KeyEvent.KEYCODE_MEDIA_PREVIOUS: return "previous";
            case KeyEvent.KEYCODE_MEDIA_REWIND: return "rewind";
            case KeyEvent.KEYCODE_MEDIA_FAST_FORWARD: return "fast_forward";
            default: return null;
        }
    }
}
