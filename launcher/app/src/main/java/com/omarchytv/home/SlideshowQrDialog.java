package com.omarchytv.home;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.Application;
import android.app.Dialog;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.util.DisplayMetrics;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.Window;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONObject;

import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.NetworkInterface;
import java.util.Collections;

/**
 * v2.27: Opens a temporary LAN-only QR upload modal so any phone on the same Wi-Fi can upload photos & videos
 * to the TV with a one-time 6-digit PIN. The HTTP server stops automatically as soon as the dialog closes.
 */
final class SlideshowQrDialog {

    private SlideshowQrDialog() {
    }

    static void setEnabled(JSONObject j, boolean on) throws org.json.JSONException {
        JSONObject sl = j.optJSONObject("slideshow");
        if (sl == null) {
            sl = new JSONObject();
            j.put("slideshow", sl);
        }
        sl.put("enabled", on);
    }

    /** Asks before enabling the opt-in slideshow; runs {@code then} only once it is enabled. */
    static AlertDialog confirmEnable(Activity act, Runnable then, Runnable cancelled) {
        final boolean[] enabled = {false};
        AlertDialog d = new AlertDialog.Builder(act)
                .setTitle("Turn on Photo & Video Slideshow?")
                .setMessage("The slideshow is off. Turn it on to show your photos and videos and upload them from your phone. "
                        + "The upload page is only available on your local network while the QR code is open.")
                .setPositiveButton("Turn on", (dlg, w) -> {
                    LauncherConfig c = LauncherConfig.update(act, j -> setEnabled(j, true));
                    if (c != null && c.slideshowEnabled) {
                        enabled[0] = true;
                        then.run();
                    } else {
                        SafeToast.show(act, "Could not turn on the slideshow", Toast.LENGTH_LONG);
                        if (cancelled != null) cancelled.run();
                    }
                })
                .setNegativeButton("Cancel", null)
                .create();
        d.setOnDismissListener(dlg -> {
            if (!enabled[0] && cancelled != null) cancelled.run();
        });
        d.show();
        d.getButton(AlertDialog.BUTTON_NEGATIVE).requestFocus();
        return d;
    }

    static void show(Activity act) {
        LauncherConfig c = LauncherConfig.get(act);
        if (c == null || !c.slideshowEnabled) {
            confirmEnable(act, () -> show(act), null);
            return;
        }
        InetAddress lan = findLanIpv4();
        if (lan == null) {
            SafeToast.show(act, "Connect the TV to Wi-Fi or Ethernet first", Toast.LENGTH_LONG);
            return;
        }
        Theme t = Theme.cur();
        Typeface tf = Typeface.MONOSPACE;
        Dialog dlg = new Dialog(act);
        dlg.requestWindowFeature(Window.FEATURE_NO_TITLE);
        DisplayMetrics dm = act.getResources().getDisplayMetrics();
        float scale = Math.min(dm.widthPixels / 960f, dm.heightPixels / 540f);

        LinearLayout root = new LinearLayout(act);
        root.setOrientation(LinearLayout.HORIZONTAL);
        root.setGravity(Gravity.CENTER_VERTICAL);
        int pad = Math.round(28 * scale);
        root.setPadding(pad, pad, pad, pad);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(t.bg);
        bg.setStroke(3, t.accent);
        root.setBackground(bg);

        LinearLayout infoCol = new LinearLayout(act);
        infoCol.setOrientation(LinearLayout.VERTICAL);

        TextView title = new TextView(act);
        title.setText("SLIDESHOW · PHONE UPLOAD (LAN ONLY)");
        title.setTypeface(tf, Typeface.BOLD);
        title.setTextColor(t.accent);
        title.setTextSize(TypedValue.COMPLEX_UNIT_PX, 17 * scale);
        infoCol.addView(title);

        TextView status = new TextView(act);
        status.setTypeface(tf);
        status.setTextColor(t.fg);
        status.setTextSize(TypedValue.COMPLEX_UNIT_PX, 14 * scale);
        status.setPadding(0, Math.round(12 * scale), 0, Math.round(12 * scale));

        int existing = SlideshowStore.listMedia(SlideshowStore.storeDir(act), "", SlideshowStore.currentApi()).size();
        SlideshowUploadServer srv = new SlideshowUploadServer(
                SlideshowStore.storeDir(act),
                SlideshowStore.currentApi(),
                count -> act.runOnUiThread(() -> status.setText("Uploaded on TV: " + count + " items · Scan QR or open URL below")));
        try {
            srv.start(lan, 0);
        } catch (Exception e) {
            SafeToast.show(act, "Could not start upload server", Toast.LENGTH_LONG);
            return;
        }
        String url = "http://" + lan.getHostAddress() + ":" + srv.port() + "/?pin=" + srv.pin();
        status.setText("Items on TV: " + existing + " · Scan QR from your phone on the same Wi-Fi");
        infoCol.addView(status);

        QrView qr = new QrView(act, url);
        int qrSize = Math.round(280 * scale);
        LinearLayout.LayoutParams ql = new LinearLayout.LayoutParams(qrSize, qrSize);
        ql.rightMargin = Math.round(28 * scale);
        root.addView(qr, ql);
        root.addView(infoCol, new LinearLayout.LayoutParams(0, -2, 1f));

        TextView info = new TextView(act);
        info.setText("URL: http://" + lan.getHostAddress() + ":" + srv.port() + "\nPIN: " + srv.pin());
        info.setTypeface(tf, Typeface.BOLD);
        info.setTextColor(t.fgBright);
        info.setTextSize(TypedValue.COMPLEX_UNIT_PX, 20 * scale);
        info.setLineSpacing(8 * scale, 1f);
        infoCol.addView(info, new LinearLayout.LayoutParams(-1, -2));

        Button done = new Button(act);
        done.setText("Done (stop upload server)");
        done.setTypeface(tf, Typeface.BOLD);
        done.setTextColor(t.bg);
        done.setBackgroundColor(t.accent);
        done.setOnClickListener(v -> dlg.dismiss());
        LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(-2, -2);
        bl.topMargin = Math.round(18 * scale);
        infoCol.addView(done, bl);

        ScrollView scroll = new ScrollView(act);
        scroll.addView(root, new ScrollView.LayoutParams(-1, -2));
        dlg.setContentView(scroll);
        Window win = dlg.getWindow();
        if (win != null) win.setBackgroundDrawable(new ColorDrawable(Color.TRANSPARENT));

        // Stop serving as soon as the user leaves this screen, not only when Done is pressed.
        Application app = act.getApplication();
        Application.ActivityLifecycleCallbacks life = new Application.ActivityLifecycleCallbacks() {
            @Override public void onActivityCreated(Activity a, Bundle b) {}
            @Override public void onActivityStarted(Activity a) {}
            @Override public void onActivityResumed(Activity a) {}
            @Override public void onActivityPaused(Activity a) {}
            @Override public void onActivityStopped(Activity a) {
                if (a == act) {
                    srv.close();
                    dlg.dismiss();
                }
            }
            @Override public void onActivitySaveInstanceState(Activity a, Bundle b) {}
            @Override public void onActivityDestroyed(Activity a) {
                if (a == act) {
                    srv.close();
                    try { dlg.dismiss(); } catch (RuntimeException ignored) {}
                    app.unregisterActivityLifecycleCallbacks(this);
                }
            }
        };
        dlg.setOnDismissListener(d -> {
            srv.close();
            app.unregisterActivityLifecycleCallbacks(life);
        });
        try {
            dlg.show();
        } catch (RuntimeException e) {
            srv.close();
            throw e;
        }
        app.registerActivityLifecycleCallbacks(life);
        if (win != null) win.setLayout(Math.round(dm.widthPixels * .82f), android.view.WindowManager.LayoutParams.WRAP_CONTENT);
        done.requestFocus();
    }

    static boolean usableLan(InetAddress a) {
        if (!(a instanceof Inet4Address) || a.isLoopbackAddress() || a.isLinkLocalAddress()) return false;
        return com.omarchytv.home.link.NetPolicy.localHost(a.getHostAddress());
    }

    private static InetAddress findLanIpv4() {
        try {
            String preferred = OmarchyLink.lanIp();
            if (preferred != null) {
                for (NetworkInterface ni : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                    if (!ni.isUp() || ni.isLoopback()) continue;
                    for (InetAddress a : Collections.list(ni.getInetAddresses())) {
                        if (usableLan(a) && preferred.equals(a.getHostAddress())) return a;
                    }
                }
            }
            InetAddress fallback = null;
            for (NetworkInterface ni : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!ni.isUp() || ni.isLoopback()) continue;
                for (InetAddress a : Collections.list(ni.getInetAddresses())) {
                    if (!usableLan(a)) continue;
                    String name = ni.getName();
                    if (name.startsWith("wlan") || name.startsWith("eth")) return a;
                    if (fallback == null) fallback = a;
                }
            }
            return fallback;
        } catch (Exception ignored) {
        }
        return null;
    }
}
