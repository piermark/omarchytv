package com.omarchytv.home;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.widget.FrameLayout;
import android.widget.TextView;

import com.omarchytv.home.link.RtcCall;

/**
 * v2.23 the PC's camera and microphone on the TV, inside this screen only (WebRTC in a WebView, receive only).
 * Every call asks the owner first (Don't allow has the focus, Allow waits 1.5 s); while it runs a red "camera and mic from the PC" badge stays on screen. Back
 * ends the call. The TV never captures anything and nothing is recorded; other TV apps do not see this feed.
 */
public class RtcActivity extends Activity {
    static final String EXTRA_ID = "rtc_id";
    static final String ORIGIN = "https://com.omarchytv.home";
    private final Handler handler = new Handler(Looper.getMainLooper());
    private String callId;
    private WebView web;
    private TextView badge;
    private boolean allowed, closing;

    @Override
    protected void attachBaseContext(Context base) {
        super.attachBaseContext(LauncherConfig.wrap(base));
    }

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        callId = getIntent().getStringExtra(EXTRA_ID);
        if (RtcCall.offerFor(callId) == null) {
            finish();
            return;
        }
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);
        setContentView(root);
        float d = getResources().getDisplayMetrics().density;
        badge = new TextView(this);
        badge.setText("● " + getString(R.string.rtc_badge));
        badge.setTextColor(Color.WHITE);
        badge.setTypeface(Typeface.DEFAULT_BOLD);
        badge.setTextSize(15);
        badge.setPadding((int) (14 * d), (int) (6 * d), (int) (14 * d), (int) (6 * d));
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(0xE6F7768E);
        bg.setCornerRadius(20 * d);
        badge.setBackground(bg);
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(FrameLayout.LayoutParams.WRAP_CONTENT, FrameLayout.LayoutParams.WRAP_CONTENT, Gravity.TOP | Gravity.START);
        lp.setMargins((int) (24 * d), (int) (20 * d), 0, 0);
        root.addView(badge, lp);
        ask(root);
    }

    /** The owner says yes for this call only; no answer in two minutes is a no (RtcCall.view). */
    private void ask(FrameLayout root) {
        AlertDialog dlg = new AlertDialog.Builder(this)
                .setTitle(R.string.rtc_title)
                .setMessage(R.string.rtc_ask)
                .setPositiveButton(R.string.rtc_allow, (x, y) -> start(root))
                .setNegativeButton(R.string.rtc_deny, (x, y) -> decline("declined on the TV"))
                .setOnCancelListener(x -> decline("declined on the TV"))
                .create();
        dlg.setOnShowListener(x -> {   // Don't allow has the focus; Allow waits 1.5 s, so a reflex OK cannot say yes
            android.widget.Button no = dlg.getButton(AlertDialog.BUTTON_NEGATIVE), yes = dlg.getButton(AlertDialog.BUTTON_POSITIVE);
            yes.setEnabled(false);
            no.requestFocus();
            handler.postDelayed(() -> yes.setEnabled(true), AgentQuestionActivity.OK_GUARD_MS);
        });
        dlg.show();
    }

    private void decline(String why) {
        if (allowed) return;
        RtcCall.declined(callId, why);
        finish();
    }

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    private void start(FrameLayout root) {
        allowed = true;
        web = new WebView(this);
        WebSettings ws = web.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setMediaPlaybackRequiresUserGesture(false);
        ws.setAllowFileAccess(false);
        ws.setAllowContentAccess(false);
        web.setBackgroundColor(Color.BLACK);
        web.addJavascriptInterface(new Bridge(), "OTV");
        web.setWebViewClient(new android.webkit.WebViewClient() {
            @Override
            public android.webkit.WebResourceResponse shouldInterceptRequest(WebView w, android.webkit.WebResourceRequest r) {
                return Offline.block(r);   // v2.24 offline mode
            }

            @Override
            public boolean onRenderProcessGone(WebView v, android.webkit.RenderProcessGoneDetail d) {
                // The renderer crashed or was killed for memory: end the call, keep the app alive.
                if (web == v) {
                    ((FrameLayout) v.getParent()).removeView(v);
                    v.destroy();
                    web = null;
                }
                RtcCall.end(callId);
                finish();
                return true;
            }
        });
        root.addView(web, 0, new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));
        web.loadDataWithBaseURL(ORIGIN + "/", page(), "text/html", "utf-8", null);
        handler.postDelayed(watch, 1000);
    }

    /** The PC hung up (POST /v1/rtc/hangup or a new call): close. */
    private final Runnable watch = new Runnable() {
        @Override
        public void run() {
            if (closing) return;
            if (!RtcCall.live(callId)) {
                finish();
                return;
            }
            handler.postDelayed(this, 1000);
        }
    };

    static String page() {
        return "<!doctype html><html><head><meta name=viewport content='width=device-width,initial-scale=1'>"
                + "<style>html,body{margin:0;height:100%;background:#000}video{width:100%;height:100%;object-fit:contain}</style></head>"
                + "<body><video id=v autoplay playsinline></video><script>"
                + "(async function(){var v=document.getElementById('v');"
                + "try{var pc=new RTCPeerConnection({iceServers:[]});"
                + "pc.ontrack=function(e){if(v.srcObject!==e.streams[0]){v.srcObject=e.streams[0];v.play().catch(function(){});}};"
                + "pc.onconnectionstatechange=function(){OTV.state(pc.connectionState)};"
                + "await pc.setRemoteDescription({type:'offer',sdp:OTV.offer()});"
                + "await pc.setLocalDescription(await pc.createAnswer());"
                + "await new Promise(function(r){if(pc.iceGatheringState==='complete')return r();"
                + "pc.onicegatheringstatechange=function(){if(pc.iceGatheringState==='complete')r()};setTimeout(r,3000)});"
                + "OTV.answer(pc.localDescription.sdp);"
                + "}catch(e){OTV.failed(String(e&&e.message||e).slice(0,80))}})();"
                + "</script></body></html>";
    }

    private final class Bridge {
        @JavascriptInterface
        public String offer() {
            String o = RtcCall.offerFor(callId);
            return o == null ? "" : o;
        }

        @JavascriptInterface
        public void answer(String sdp) {
            if (!RtcCall.answered(callId, sdp)) handler.post(RtcActivity.this::finish);
        }

        @JavascriptInterface
        public void failed(String why) {
            RtcCall.declined(callId, "the TV could not start the call: " + why);
            handler.post(RtcActivity.this::finish);
        }

        @JavascriptInterface
        public void state(String s) {
            if ("failed".equals(s) || "closed".equals(s)) handler.post(RtcActivity.this::finish);
        }
    }

    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        if (keyCode == KeyEvent.KEYCODE_BACK) {
            finish();
            return true;
        }
        return super.onKeyDown(keyCode, event);
    }

    @Override
    protected void onStop() {
        super.onStop();
        if (!isChangingConfigurations()) finish();   // leaving the screen ends the call: no feed in the background
    }

    @Override
    protected void onDestroy() {
        closing = true;
        handler.removeCallbacksAndMessages(null);
        if (allowed) RtcCall.end(callId);
        else RtcCall.declined(callId, "declined on the TV");
        if (web != null) {
            web.loadUrl("about:blank");
            web.destroy();
        }
        super.onDestroy();
    }
}
