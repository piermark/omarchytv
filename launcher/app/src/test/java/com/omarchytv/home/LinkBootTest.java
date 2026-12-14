package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertSame;
import static org.junit.Assert.assertTrue;

import android.content.ComponentName;
import android.content.ContextWrapper;
import android.content.Intent;

import org.junit.Test;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Omarchy Link keep-alive: when it runs (a paired PC) and the manifest contract Android 14 enforces. */
public class LinkBootTest {

    private static final class App extends ContextWrapper {
        int starts;

        App() {
            super(null);
        }

        @Override public ComponentName startService(Intent intent) {
            starts++;
            return null;
        }

        @Override public ComponentName startForegroundService(Intent intent) {
            return startService(intent);
        }
    }

    @Test
    public void reconcileSkipsAPromotedServiceAndRetiresItOnUnpairOrDisable() {
        App app = new App();
        try {
            LinkBoot.reconcileOnMain(app, true);
            assertEquals(1, app.starts);
            OmarchyLink.KeepAlive service = new OmarchyLink.KeepAlive();
            LinkBoot.promoted = service;
            LinkBoot.reconcileOnMain(app, true);
            assertSame(service, LinkBoot.promoted);
            assertEquals(1, app.starts);

            LinkBoot.reconcileOnMain(app, false);
            assertNull(LinkBoot.promoted);
            LinkBoot.reconcileOnMain(app, false);
            assertEquals(1, app.starts);
            LinkBoot.reconcileOnMain(app, true);
            assertEquals(2, app.starts);
        } finally {
            LinkBoot.promoted = null;
        }
    }

    private static String manifest() throws Exception {
        return new String(Files.readAllBytes(Paths.get("src/main/AndroidManifest.xml")), StandardCharsets.UTF_8);
    }

    private static String element(String m, String tag, String name) {
        Matcher x = Pattern.compile("<" + tag + "\\s[^>]*android:name=\"" + Pattern.quote(name) + "\"[^>]*?(/>|>[\\s\\S]*?</" + tag + ">)").matcher(m);
        assertTrue(tag + " " + name + " declared", x.find());
        return x.group();
    }

    @Test
    public void keepAliveRunsOnlyWithAPairedPc() {
        assertTrue(LinkBoot.pairedIn("{\"tvId\":\"x\",\"pcs\":{\"pc1\":{\"name\":\"Omarchy\",\"token\":\"AAAA\"}}}"));
        assertFalse(LinkBoot.pairedIn("{\"tvId\":\"x\",\"pcs\":{}}"));
        assertFalse(LinkBoot.pairedIn("{\"tvId\":\"x\"}"));
        assertFalse(LinkBoot.pairedIn("not json"));
        assertFalse(LinkBoot.pairedIn(""));
    }

    @Test
    public void keepAliveIsAConnectedDeviceForegroundServiceWithItsPermissions() throws Exception {
        String m = manifest();
        // Android 14 (targetSdk 34): a foreground service needs its type, the type permission and, for
        // connectedDevice, one of CHANGE_NETWORK_STATE / CHANGE_WIFI_STATE / CHANGE_WIFI_MULTICAST_STATE.
        assertTrue(element(m, "service", ".OmarchyLink$KeepAlive").contains("android:foregroundServiceType=\"connectedDevice\""));
        assertTrue(m.contains("android.permission.FOREGROUND_SERVICE\""));
        assertTrue(m.contains("android.permission.FOREGROUND_SERVICE_CONNECTED_DEVICE\""));
        assertTrue(m.contains("android.permission.CHANGE_NETWORK_STATE\""));
    }

    @Test
    public void linkStartsAgainAfterBootAndAfterAnUpdate() throws Exception {
        String receiver = element(manifest(), "receiver", ".HomeCheck");
        assertTrue(receiver.contains("android.intent.action.BOOT_COMPLETED"));
        assertTrue(receiver.contains("android.intent.action.MY_PACKAGE_REPLACED"));
    }

    @org.junit.Test
    public void keepAliveOnlyWhereItIsCheap() {
        long gb = 1024L * 1024 * 1024;
        org.junit.Assert.assertFalse(LinkBoot.keepAliveAllowed("auto", false, 2 * gb));          // Sony class
        org.junit.Assert.assertFalse(LinkBoot.keepAliveAllowed("auto", false, 2 * gb + 400L * 1024 * 1024));
        org.junit.Assert.assertFalse(LinkBoot.keepAliveAllowed("auto", true, 4 * gb));           // isLowRamDevice
        org.junit.Assert.assertTrue(LinkBoot.keepAliveAllowed("auto", false, 3 * gb));
        org.junit.Assert.assertTrue(LinkBoot.keepAliveAllowed("auto", false, 0));                // unknown RAM
        org.junit.Assert.assertTrue(LinkBoot.keepAliveAllowed("on", true, gb));                  // asked for
        org.junit.Assert.assertFalse(LinkBoot.keepAliveAllowed("off", false, 8 * gb));
    }
}
