package com.omarchytv.home;

import android.content.Context;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;

import com.omarchytv.home.link.NetPolicy;

/** v2.24 offline mode in the WebViews and screens that need the internet (the rules are in link/NetPolicy). */
final class Offline {
    private Offline() {
    }

    /** For shouldInterceptRequest: a 403 for an internet request while offline, else null (load as usual). */
    static WebResourceResponse block(WebResourceRequest r) {
        if (r == null || !NetPolicy.blocked(r.getUrl().toString())) return null;
        return new WebResourceResponse("text/plain", "utf-8", 403, "Offline", null,
                new java.io.ByteArrayInputStream("offline mode".getBytes(java.nio.charset.StandardCharsets.UTF_8)));
    }

    /** Says so once on a screen that lives on the internet (a web app, YouTube) while offline. */
    static boolean note(Context c) {
        if (!NetPolicy.offline) return false;
        android.widget.Toast.makeText(c, R.string.offline_toast, android.widget.Toast.LENGTH_LONG).show();
        return true;
    }
}
