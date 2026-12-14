package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

import org.junit.Test;

/**
 * The screensaver builds its WebView lazily: the native arts (winter, aquarium, forced native) must never initialise
 * Chromium in the launcher process, and every teardown detaches the WebView before destroying it. Plain JVM tests
 * (no Robolectric here), so these check the source order that guarantees it.
 */
public class TteSaverLazyWebViewTest {

    private static String src() throws Exception {
        File f = new File("src/main/java/com/omarchytv/home/TteSaver.java");
        return new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8);
    }

    private static String body(String s, String signature) {
        int i = s.indexOf(signature);
        assertTrue(signature + " exists", i >= 0);
        int open = s.indexOf('{', i), depth = 0, j = open;
        for (; j < s.length(); j++) {
            char c = s.charAt(j);
            if (c == '{') depth++;
            else if (c == '}' && --depth == 0) break;
        }
        return s.substring(open, j + 1);
    }

    @Test
    public void constructorDoesNotBuildAWebView() throws Exception {
        String ctor = body(src(), "TteSaver(Context c)");
        assertFalse(ctor.contains("makeWeb("));
        assertFalse(ctor.contains("new WebView"));
    }

    @Test
    public void nativeArtsReturnBeforeTheWebViewIsCreated() throws Exception {
        String start = body(src(), "void start()");
        assertEquals("one lazy creation site", 1, start.split("makeWeb\\(", -1).length - 1);
        int make = start.indexOf("makeWeb(");
        int winter = start.indexOf("showWinter(cfg);");
        int nativeArt = start.indexOf("toNative(\"aquarium/nativo\");");
        assertTrue(winter > 0 && winter < make);
        assertTrue(nativeArt > 0 && nativeArt < make);
        assertTrue(start.indexOf("\"native\".equals(forceMode)") < make);
        assertTrue(start.contains("web == null"));
    }

    @Test
    public void teardownDetachesBeforeDestroy() throws Exception {
        String s = src();
        for (String sig : new String[]{"void stop()", "private void toNative(", "private void showWinter("}) {
            String b = body(s, sig);
            assertTrue(sig, b.indexOf("root.removeView(web)") >= 0
                    && b.indexOf("root.removeView(web)") < b.indexOf("web.destroy()"));
        }
    }
}
