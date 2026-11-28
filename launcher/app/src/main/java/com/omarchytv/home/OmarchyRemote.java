package com.omarchytv.home;

import android.accessibilityservice.AccessibilityService;
import android.view.accessibility.AccessibilityEvent;

/**
 * Optional "OmarchyTV remote" accessibility service: lets a paired PC press Back, the arrows and OK (Android 13+),
 * and open the quick settings (PROTOCOL.md, Remote keys). It listens to no events and reads no window content; it
 * only performs global actions on request.
 * Enable in Settings > Accessibility, or over adb:
 *   adb shell settings put secure enabled_accessibility_services com.omarchytv.home/.OmarchyRemote
 *   adb shell settings put secure accessibility_enabled 1
 */
public class OmarchyRemote extends AccessibilityService {

    private static volatile OmarchyRemote instance;

    static boolean enabled() {
        return instance != null;
    }

    static boolean back() {
        OmarchyRemote s = instance;
        return s != null && s.performGlobalAction(GLOBAL_ACTION_BACK);
    }

    /** The D-pad as global actions: Android 13 (API 33) and later only; older TVs have no such action. */
    static boolean dpadAvailable() {
        return instance != null && android.os.Build.VERSION.SDK_INT >= 33;
    }

    static boolean dpad(String key) {
        OmarchyRemote s = instance;
        if (s == null || android.os.Build.VERSION.SDK_INT < 33) return false;
        int a;
        switch (key) {
            case "up": a = GLOBAL_ACTION_DPAD_UP; break;
            case "down": a = GLOBAL_ACTION_DPAD_DOWN; break;
            case "left": a = GLOBAL_ACTION_DPAD_LEFT; break;
            case "right": a = GLOBAL_ACTION_DPAD_RIGHT; break;
            case "select": a = GLOBAL_ACTION_DPAD_CENTER; break;
            default: return false;
        }
        return s.performGlobalAction(a);
    }

    /** Blank the TV (the lock screen, Android 9+): not real standby, which needs system privileges or HDMI-CEC. */
    static boolean lockAvailable() {
        return instance != null && android.os.Build.VERSION.SDK_INT >= 28;
    }

    static boolean lock() {
        OmarchyRemote s = instance;
        return s != null && android.os.Build.VERSION.SDK_INT >= 28 && s.performGlobalAction(GLOBAL_ACTION_LOCK_SCREEN);
    }

    static boolean notifications() {
        OmarchyRemote s = instance;
        return s != null && s.performGlobalAction(GLOBAL_ACTION_NOTIFICATIONS);
    }

    @Override
    protected void onServiceConnected() {
        instance = this;
        OmarchyLink.statusChanged();
    }

    @Override
    public boolean onUnbind(android.content.Intent intent) {
        instance = null;
        OmarchyLink.statusChanged();
        return super.onUnbind(intent);
    }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent event) {
    }

    @Override
    public void onInterrupt() {
    }
}
