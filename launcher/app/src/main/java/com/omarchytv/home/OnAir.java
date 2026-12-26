package com.omarchytv.home;

import org.json.JSONObject;

/**
 * Opt-in "On air" state from a paired Omarchy PC (mic / webcam active via PipeWire).
 * Off by default ("onAir": false, "onAirHue": false).
 */
final class OnAir {
    private static volatile boolean active;
    private static volatile boolean mic;
    private static volatile boolean camera;

    private OnAir() {
    }

    /** Updates state from an "on_air" Link event; returns true if the active flag changed. */
    static boolean update(JSONObject data) {
        boolean prev = active;
        if (data == null) {
            active = mic = camera = false;
            return prev != active;
        }
        mic = data.optBoolean("mic", false);
        camera = data.optBoolean("camera", false);
        active = data.optBoolean("active", mic || camera);
        return prev != active;
    }

    static boolean isActive() {
        return active;
    }

    static boolean isMic() {
        return mic;
    }

    static boolean isCamera() {
        return camera;
    }

    static void clear() {
        active = mic = camera = false;
    }

    /** Human-readable banner label, or empty string when not active. */
    static String bannerText(boolean isActive, boolean hasMic, boolean hasCam, String baseLabel) {
        if (!isActive) return "";
        String lbl = baseLabel == null || baseLabel.isEmpty() ? "IN CALL" : baseLabel;
        if (hasMic && hasCam) return "● " + lbl + " · MIC + CAM";
        if (hasMic) return "● " + lbl + " · MIC";
        if (hasCam) return "● " + lbl + " · CAM";
        return "● " + lbl;
    }
}
