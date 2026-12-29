package com.omarchytv.home;

import android.app.Activity;
import android.app.Dialog;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.wifi.WifiManager;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.Window;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.NetworkInterface;
import java.util.Collections;
import java.util.Locale;

/**
 * v2.27: Opens a temporary LAN-only QR upload modal so any phone on the same Wi-Fi can upload photos & videos
 * to the TV with a one-time 6-digit PIN. The HTTP server stops automatically as soon as the dialog closes.
 */
final class SlideshowQrDialog {

    private SlideshowQrDialog() {
    }

    static void show(Activity act) {
        InetAddress lan = findLanIpv4();
        if (lan == null) {
            SafeToast.show(act, "Connect the TV to Wi-Fi or Ethernet first", Toast.LENGTH_LONG);
            return;
        }
        Theme t = Theme.cur();
        Typeface tf = Typeface.MONOSPACE;
        Dialog dlg = new Dialog(act);
        dlg.requestWindowFeature(Window.FEATURE_NO_TITLE);

        LinearLayout root = new LinearLayout(act);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setGravity(Gravity.CENTER_HORIZONTAL);
        root.setPadding(40, 32, 40, 32);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(t.bg);
        bg.setStroke(3, t.accent);
        root.setBackground(bg);

        TextView title = new TextView(act);
        title.setText("SLIDESHOW · PHONE UPLOAD (LAN ONLY)");
        title.setTypeface(tf, Typeface.BOLD);
        title.setTextColor(t.accent);
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 20);
        root.addView(title);

        TextView status = new TextView(act);
        status.setTypeface(tf);
        status.setTextColor(t.fg);
        status.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
        status.setGravity(Gravity.CENTER);
        status.setPadding(0, 12, 0, 16);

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
        root.addView(status);

        QrView qr = new QrView(act, url);
        LinearLayout.LayoutParams ql = new LinearLayout.LayoutParams(260, 260);
        ql.bottomMargin = 16;
        root.addView(qr, ql);

        TextView info = new TextView(act);
        info.setText("URL: http://" + lan.getHostAddress() + ":" + srv.port() + "\nPIN: " + srv.pin());
        info.setTypeface(tf, Typeface.BOLD);
        info.setTextColor(t.fgBright);
        info.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        info.setGravity(Gravity.CENTER);
        root.addView(info);

        Button done = new Button(act);
        done.setText("Done (stop upload server)");
        done.setTypeface(tf, Typeface.BOLD);
        done.setTextColor(t.bg);
        done.setBackgroundColor(t.accent);
        done.setOnClickListener(v -> dlg.dismiss());
        LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(-2, -2);
        bl.topMargin = 18;
        root.addView(done, bl);

        dlg.setContentView(root);
        dlg.setOnDismissListener(d -> srv.close());
        dlg.show();
        done.requestFocus();
    }

    private static InetAddress findLanIpv4() {
        try {
            for (NetworkInterface ni : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!ni.isUp() || ni.isLoopback()) continue;
                for (InetAddress a : Collections.list(ni.getInetAddresses())) {
                    if (a instanceof Inet4Address && !a.isLoopbackAddress() && !a.isLinkLocalAddress()) {
                        return a;
                    }
                }
            }
        } catch (Exception ignored) {
        }
        return null;
    }
}
