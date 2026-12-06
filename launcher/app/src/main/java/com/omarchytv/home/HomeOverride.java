package com.omarchytv.home;

import android.accessibilityservice.AccessibilityService;
import android.accessibilityservice.AccessibilityServiceInfo;
import android.Manifest;
import android.app.ActivityManager;
import android.content.ComponentName;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.accessibility.AccessibilityEvent;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.util.HashSet;
import java.util.Set;

/**
 * Optional "OmarchyTV home button" accessibility service, for TVs where no app can be the default home.
 * On Google TV (Google TV Streamer, Philips/TPV Android 14, issue #22) launcherx keeps the HOME intent at
 * priority 2, and with it disabled setupwraith's RecoveryActivity (priority 1) takes Home instead: a sideloaded
 * app stays at priority 0, so set-home-activity prints Success and changes nothing. The Home key itself can't be
 * captured either. This lets Home open the stock launcher as usual, notices its home screen coming to the front
 * and opens OmarchyTV over it.
 *
 * It receives only window changes from the stock launchers in home_accessibility.xml, reads no window content
 * and changes no setting. Off until the user enables it (Settings > Accessibility), or over adb:
 *   adb shell settings put secure enabled_accessibility_services com.omarchytv.home/.HomeOverride
 *   adb shell settings put secure accessibility_enabled 1
 * It stands down while OmarchyTV is the real default home, in "Originale" mode, and after the crash watchdog
 * gave the home screen back.
 */
public class HomeOverride extends AccessibilityService {

    /** Ignore the stock home for this long after OmarchyTV sent the user there on purpose. */
    private static final long PASS_MS = 4_000L;

    private static volatile HomeOverride instance;
    private static volatile long passUntil;

    /** After a Home press seen in the log, the stock home's own window event for that press is not a new one. */
    private static final long LOG_COVERS_MS = 3_000L;

    private final Set<String> homes = new HashSet<>();
    private final Handler main = new Handler(Looper.getMainLooper());
    /** The stock home app's package, for the log watch (null: nothing to override). */
    private volatile String stockPkg;
    private volatile Thread logWatch;
    private volatile Process logcat;
    private long logTakeoverAt = Long.MIN_VALUE / 2;
    /** When the log last showed a Fire OS partner button (its App Store launcher start); read on the log thread only. */
    private long partnerAt = Long.MIN_VALUE / 2;
    /** A partner button's own start comes within this of the App Store launcher's. */
    private static final long PARTNER_MS = 2_000L;
    /** Open the binding this long after the button's app started: Amazon Music starts a second screen ~0.5 s in. */
    private static final long PARTNER_DELAY_MS = 1_000L;
    /** Double events per Home press (Fire OS) count once; loop guard of 4 takeovers in 15 s (issue #58). */
    private final TakeoverGuard guard = new TakeoverGuard();

    static boolean enabled() {
        return instance != null;
    }

    /** OmarchyTV itself is opening the stock home (Back, "Not now", Originale): let it through. */
    static void pass() {
        passUntil = SystemClock.elapsedRealtime() + PASS_MS;
    }

    /**
     * OmarchyTV is opening a system settings screen. On Fire OS that is a page of Amazon's home screen (the
     * android.settings.* intents go to a stub that starts the launcher's home activity), so without the pass the
     * settings would be covered by OmarchyTV at once.
     */
    static void passIfSettings(Intent i) {
        String a = i != null ? i.getAction() : null;
        if (a != null && a.startsWith("android.settings.")) pass();
    }

    @Override
    protected void onServiceConnected() {
        instance = this;
        loadHomes();
        if (checkSelfPermission(Manifest.permission.READ_LOGS) == PackageManager.PERMISSION_GRANTED) startLogWatch();
    }

    @Override
    public boolean onUnbind(Intent intent) {
        instance = null;
        stopLogWatch();
        return super.onUnbind(intent);
    }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent e) {
        if (e == null || e.getEventType() != AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED) return;
        CharSequence pkg = e.getPackageName(), cls = e.getClassName();
        if (pkg == null || cls == null || !homes.contains(pkg + "/" + cls)) return;
        long now = SystemClock.elapsedRealtime();
        if (now - logTakeoverAt < LOG_COVERS_MS) return;   // the press the log watch already answered
        takeOver(pkg + "/" + cls, now);
    }

    /** Brings OmarchyTV over the stock home, unless told to let it be. True if it did. */
    private boolean takeOver(String key, long now) {
        if (now < passUntil || standDown() || !guard.allow(key, now)) return false;
        if (moveOwnTaskToFront()) {
            guard.started(now);
            return true;
        }
        Intent i = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME).setClass(this, MainActivity.class)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED);
        try {
            startActivity(i);
            guard.started(now);
            return true;
        } catch (RuntimeException ignored) {   // the system refused the start: the stock home stays, nothing else
            return false;
        }
    }

    /**
     * Opt-in, where READ_LOGS was granted over adb (adb shell pm grant com.omarchytv.home android.permission.READ_LOGS):
     * watches ActivityManager's "START ... cat=[HOME] ... from uid 1000" lines, which the system logs for each Home
     * press. On Fire OS the system settings are a page of Amazon's home screen, and Home from there only changes
     * that page: no window event comes, so without this Home leaves the user on Amazon's home. Only ActivityManager
     * lines are read, and nothing is kept.
     */
    private void startLogWatch() {
        if (logWatch != null) return;
        Thread t = new Thread(() -> {
            while (logWatch == Thread.currentThread()) {
                try {
                    Process p = new ProcessBuilder("logcat", "-T", "1", "-v", "brief", "ActivityManager:I", "*:S")
                            .redirectErrorStream(true).start();
                    logcat = p;
                    BufferedReader r = new BufferedReader(new InputStreamReader(p.getInputStream()));
                    for (String line; (line = r.readLine()) != null; ) {
                        if (isHomeKeyStart(line, stockPkg)) main.post(this::onHomeKeyLogged);
                        else onPartnerLine(line);
                    }
                } catch (IOException ignored) {   // logcat could not run: try again below
                }
                SystemClock.sleep(5_000L);   // logcat ended (unbind, or it was killed): restart unless stopped
            }
        }, "HomeOverride-log");
        t.setDaemon(true);
        logWatch = t;
        t.start();
    }

    private void stopLogWatch() {
        logWatch = null;
        Process p = logcat;
        if (p != null) p.destroy();
    }

    private void onHomeKeyLogged() {
        long now = SystemClock.elapsedRealtime();
        if (takeOver("logged home", now)) logTakeoverAt = now;
    }

    /** Fire OS partner buttons: runs the "fireButtons" binding for the app the button just opened, if there is one. */
    private void onPartnerLine(String line) {
        String t = fireButtonTarget(line);
        if (t == null) return;
        long now = SystemClock.elapsedRealtime();
        if (t.equals(PARTNER)) {
            partnerAt = now;
            return;
        }
        if (now - partnerAt > PARTNER_MS) return;
        partnerAt = Long.MIN_VALUE / 2;
        main.postDelayed(() -> {
            if (standDown()) return;
            LauncherConfig.KeyBinding kb = LauncherConfig.get(this).fireButtons.get(t);
            if (kb != null) KeyMapService.run(this, kb);
        }, PARTNER_DELAY_MS);
    }

    static final String PARTNER = "partner", STORE = "store";

    /**
     * Reads one ActivityManager line for a Fire OS partner button (Prime Video, Netflix, Disney+, Music...): PARTNER
     * for the system's start of the App Store's launcher that every such press makes, then the package the system
     * started, or STORE for the App Store page shown when that app isn't installed. Null for anything else. Pure.
     */
    static String fireButtonTarget(String line) {
        if (!line.contains(" START u")) return null;
        boolean system = line.trim().endsWith(" from uid 1000");
        if (system && line.contains(" cmp=com.amazon.venezia/.pdi.AppLaunchActivity")) return PARTNER;
        if (line.contains(" cmp=com.amazon.venezia/.details.AppDetailsActivity")) return STORE;
        int p = line.indexOf(" pkg=");
        if (!system || p < 0 || !line.contains("category.LEANBACK_LAUNCHER") && !line.contains("category.LAUNCHER")) return null;
        int end = line.indexOf(' ', p + 5);
        return end < 0 ? null : line.substring(p + 5, end);
    }

    /** A logged start of the stock home by the system (uid 1000), as a Home press makes. Pure, unit-tested. */
    static boolean isHomeKeyStart(String line, String stockPkg) {
        return stockPkg != null && line.contains(" START u") && line.contains("cat=[android.intent.category.HOME]")
                && line.contains(" cmp=" + stockPkg + "/") && line.trim().endsWith(" from uid 1000");
    }

    /**
     * Brings OmarchyTV's existing home task back instead of starting it. After Home, Android holds activity starts
     * from background apps for 5 s (Fire OS 7, AFTSSS: "Activity start request from ... stopped"), so a start shows
     * the stock home that long; moving a task the app owns is not an activity start and is immediate.
     * False when there is no home task yet (first takeover after boot): the caller starts one.
     */
    private boolean moveOwnTaskToFront() {
        try {
            ActivityManager am = (ActivityManager) getSystemService(ACTIVITY_SERVICE);
            if (am == null) return false;
            for (ActivityManager.AppTask task : am.getAppTasks()) {
                ActivityManager.RecentTaskInfo info = task.getTaskInfo();
                ComponentName base = info.baseActivity != null ? info.baseActivity : info.baseIntent.getComponent();
                if (info.id < 0 || base == null || !MainActivity.class.getName().equals(base.getClassName())) continue;
                task.moveToFront();
                return true;
            }
        } catch (RuntimeException ignored) {   // a task that went away meanwhile: start one instead
        }
        return false;
    }

    @Override
    public void onInterrupt() {
    }

    /**
     * The HOME activities of the TV's default home app (launcherx on Google TV), as "package/class" (the event's
     * package and class name), and events from that package only: the service never hears about any other app.
     * Only the default home: setupwraith's RecoveryActivity (Wi-Fi/setup recovery) and Settings' FallbackHome are
     * HOME activities too and must never be covered.
     */
    private void loadHomes() {
        homes.clear();
        PackageManager pm = getPackageManager();
        Intent home = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME);
        ResolveInfo def = pm.resolveActivity(home, PackageManager.MATCH_DEFAULT_ONLY);
        String stock = def != null && def.activityInfo != null ? def.activityInfo.packageName : null;
        // "android" is the chooser (no default yet); our own package means there is nothing to override.
        if ("android".equals(stock) || getPackageName().equals(stock)) stock = null;
        stockPkg = stock;
        if (stock != null) {
            for (ResolveInfo r : pm.queryIntentActivities(home, PackageManager.MATCH_DEFAULT_ONLY)) {
                if (r.activityInfo != null && stock.equals(r.activityInfo.packageName)) {
                    homes.add(stock + "/" + r.activityInfo.name);
                }
            }
        }
        AccessibilityServiceInfo info = getServiceInfo();
        if (info == null) return;
        // Never empty: no filter would mean every app. With no stock home there is nothing to watch but ourselves.
        info.packageNames = new String[] {stock != null ? stock : getPackageName()};
        setServiceInfo(info);
    }

    private boolean standDown() {
        return HomeCheck.isDefaultHome(this) || Originale.isOriginal(this) || Watchdog.crashedTooOften(this);
    }
}
