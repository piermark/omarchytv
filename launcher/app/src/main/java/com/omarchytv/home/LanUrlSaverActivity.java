package com.omarchytv.home;

import android.app.Activity;
import android.content.Context;
import android.graphics.Color;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.WindowManager;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import com.omarchytv.home.link.HomeWidgets;

/**
 * v2.27 (#208): Custom LAN / tailnet URL screensaver, in the dedicated ":saver" process so WebView memory is
 * reclaimed on exit. Strictly limited to private LAN / localhost / tailnet HTTP(S) URLs via {@link AppApi#lanUrl}.
 * Any remote keypress dismisses it back to Home.
 */
public class LanUrlSaverActivity extends Activity {

    static final String EXTRA_URL = "omarchytv.saver_url";
    private WebView web;

    @Override
    protected void attachBaseContext(Context base) {
        super.attachBaseContext(LauncherConfig.wrap(base));
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN);
        String url = getIntent() != null ? getIntent().getStringExtra(EXTRA_URL) : null;
        if (url == null || url.isEmpty()) url = LauncherConfig.get(this).screensaverUrl;
        if (!HomeWidgets.lanUrl(url)) {
            finish();
            return;
        }
        web = new WebView(this);
        web.setBackgroundColor(Color.BLACK);
        web.setFocusable(false);
        WebSettings ws = web.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setAllowFileAccess(false);
        ws.setAllowContentAccess(false);
        ws.setGeolocationEnabled(false);
        ws.setMediaPlaybackRequiresUserGesture(false);
        ws.setLoadWithOverviewMode(true);
        ws.setUseWideViewPort(true);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                String target = req != null && req.getUrl() != null ? req.getUrl().toString() : "";
                return !HomeWidgets.lanUrl(target);   // block leaving LAN/tailnet
            }
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, String target) {
                return !HomeWidgets.lanUrl(target);
            }
            @Override
            public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                if (web != null) { web.destroy(); web = null; }
                if (!isFinishing()) { finish(); overridePendingTransition(0, 0); }
                return true;
            }
        });
        setContentView(web);
        web.loadUrl(url);
    }

    @Override
    protected void onPause() {
        if (web != null) web.onPause();
        super.onPause();
        finish();
        overridePendingTransition(0, 0);
    }

    @Override
    public boolean dispatchKeyEvent(KeyEvent e) {
        if (e.getAction() == KeyEvent.ACTION_DOWN && !isFinishing()) {
            finish();
            overridePendingTransition(0, 0);
        }
        return true;
    }

    @Override
    protected void onDestroy() {
        if (web != null) {
            web.stopLoading();
            web.destroy();
            web = null;
        }
        super.onDestroy();
        if (isFinishing()) android.os.Process.killProcess(android.os.Process.myPid());
    }
}
