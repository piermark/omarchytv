package com.omarchytv.home;

import org.junit.Test;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;

import static org.junit.Assert.*;

public class SafeToastTest {

    @Test
    public void catchesBadTokenExceptionAndFallsBackToInAppBanner() {
        AtomicBoolean toastCalled = new AtomicBoolean(false);
        AtomicReference<CharSequence> bannerMsg = new AtomicReference<>();

        SafeToast.deliver("Saved", SafeToast.LENGTH_SHORT, new SafeToast.Delivery() {
            @Override public int sdkInt() { return 28; }
            @Override public boolean hasActiveActivity() { return true; }
            @Override public void showSystemToast(CharSequence msg, int duration) {
                toastCalled.set(true);
                throw new android.view.WindowManager.BadTokenException("Unable to add window -- token expired");
            }
            @Override public boolean showInAppBanner(CharSequence msg, int duration) {
                bannerMsg.set(msg);
                return true;
            }
        });

        assertTrue(toastCalled.get());
        assertEquals("Saved", bannerMsg.get());
    }

    @Test
    public void android7UsesInAppBannerDirectlyWhenActivityIsLive() {
        AtomicBoolean toastCalled = new AtomicBoolean(false);
        AtomicReference<CharSequence> bannerMsg = new AtomicReference<>();

        SafeToast.deliver("Boot notice", SafeToast.LENGTH_LONG, new SafeToast.Delivery() {
            @Override public int sdkInt() { return 25; }
            @Override public boolean hasActiveActivity() { return true; }
            @Override public void showSystemToast(CharSequence msg, int duration) {
                toastCalled.set(true);
            }
            @Override public boolean showInAppBanner(CharSequence msg, int duration) {
                bannerMsg.set(msg);
                return true;
            }
        });

        assertFalse("API 25 should bypass system Toast$TN.handleShow when an Activity is live", toastCalled.get());
        assertEquals("Boot notice", bannerMsg.get());
    }

    @Test
    public void api28NormalPathUsesSystemToast() {
        AtomicReference<CharSequence> toastMsg = new AtomicReference<>();
        AtomicBoolean bannerCalled = new AtomicBoolean(false);

        SafeToast.deliver("OK", SafeToast.LENGTH_SHORT, new SafeToast.Delivery() {
            @Override public int sdkInt() { return 28; }
            @Override public boolean hasActiveActivity() { return true; }
            @Override public void showSystemToast(CharSequence msg, int duration) {
                toastMsg.set(msg);
            }
            @Override public boolean showInAppBanner(CharSequence msg, int duration) {
                bannerCalled.set(true);
                return true;
            }
        });

        assertEquals("OK", toastMsg.get());
        assertFalse(bannerCalled.get());
    }

    @Test
    public void nullOrEmptyMessageIsNoOp() {
        AtomicBoolean anyCalled = new AtomicBoolean(false);
        SafeToast.Delivery d = new SafeToast.Delivery() {
            @Override public int sdkInt() { return 25; }
            @Override public boolean hasActiveActivity() { return true; }
            @Override public void showSystemToast(CharSequence msg, int duration) { anyCalled.set(true); }
            @Override public boolean showInAppBanner(CharSequence msg, int duration) { anyCalled.set(true); return true; }
        };
        SafeToast.deliver(null, SafeToast.LENGTH_SHORT, d);
        SafeToast.deliver("", SafeToast.LENGTH_SHORT, d);
        assertFalse(anyCalled.get());
    }

    @Test
    public void noDirectToastShowCallsOutsideSafeToast() throws Exception {
        File dir = new File("src/main/java/com/omarchytv/home");
        File[] files = dir.listFiles((d, name) -> name.endsWith(".java"));
        assertNotNull(files);
        for (File f : files) {
            if ("SafeToast.java".equals(f.getName())) continue;
            String src = new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8);
            assertFalse(f.getName() + " must use SafeToast instead of Toast.makeText",
                    src.contains("Toast.makeText("));
            assertFalse(f.getName() + " must not call toast.show() directly",
                    src.contains("toast.show()"));
        }
    }
}
