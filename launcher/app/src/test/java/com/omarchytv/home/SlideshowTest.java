package com.omarchytv.home;

import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import java.io.File;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.List;

import static org.junit.Assert.*;

public class SlideshowTest {

    @Rule
    public TemporaryFolder tmp = new TemporaryFolder();

    private static byte[] fakeJpeg() {
        return new byte[]{(byte) 0xFF, (byte) 0xD8, (byte) 0xFF, (byte) 0xE0, 0, 16, 'J', 'F', 'I', 'F', 0, 1, 1, 0, 0, 1};
    }

    private static byte[] fakePng() {
        return new byte[]{(byte) 0x89, 'P', 'N', 'G', 0x0D, 0x0A, 0x1A, 0x0A, 0, 0, 0, 13, 'I', 'H', 'D', 'R'};
    }

    private static byte[] fakeMp4() {
        return new byte[]{0, 0, 0, 24, 'f', 't', 'y', 'p', 'm', 'p', '4', '2', 0, 0, 0, 0};
    }

    private static byte[] fakeHeic() {
        return new byte[]{0, 0, 0, 24, 'f', 't', 'y', 'p', 'h', 'e', 'i', 'c', 0, 0, 0, 0};
    }

    private static byte[] fakeWebm() {
        return new byte[]{0x1A, 0x45, (byte) 0xDF, (byte) 0xA3, 0, 0, 0, 0, 0, 0, 0, 0};
    }

    @Test
    public void detectsMagicBytesAndRejectsSpoofedContent() {
        assertEquals(SlideshowStore.MediaType.JPEG, SlideshowStore.detectMediaType(fakeJpeg(), 16, 25));
        assertEquals(SlideshowStore.MediaType.PNG, SlideshowStore.detectMediaType(fakePng(), 16, 25));
        assertEquals(SlideshowStore.MediaType.MP4, SlideshowStore.detectMediaType(fakeMp4(), 16, 25));
        assertEquals(SlideshowStore.MediaType.WEBM, SlideshowStore.detectMediaType(fakeWebm(), 16, 25));
        assertNull("HEIC rejected on API 25", SlideshowStore.detectMediaType(fakeHeic(), 16, 25));
        assertEquals(SlideshowStore.MediaType.HEIC, SlideshowStore.detectMediaType(fakeHeic(), 16, 28));

        byte[] html = "<html><script>alert(1)</script></html>".getBytes(StandardCharsets.UTF_8);
        assertNull("HTML payload must be rejected", SlideshowStore.detectMediaType(html, html.length, 30));
    }

    @Test
    public void enforcesFreeSpaceAndGeneratesSafeFilename() throws Exception {
        File dir = tmp.newFolder("sl");
        SlideshowStore.SaveResult low = SlideshowStore.saveUpload(dir, fakeJpeg(), 28, 50L * 1024 * 1024);
        assertFalse(low.ok);
        assertTrue(low.error.contains("free space"));

        SlideshowStore.SaveResult heicOld = SlideshowStore.saveUpload(dir, fakeHeic(), 25, 1024L * 1024 * 1024);
        assertFalse(heicOld.ok);
        assertTrue(heicOld.error.contains("HEIC"));

        SlideshowStore.SaveResult ok = SlideshowStore.saveUpload(dir, fakeJpeg(), 28, 1024L * 1024 * 1024);
        assertTrue(ok.ok);
        assertTrue(ok.file.getName().startsWith("media_"));
        assertTrue(ok.file.getName().endsWith(".jpg"));
        assertEquals(dir.getCanonicalPath(), ok.file.getParentFile().getCanonicalPath());
    }

    @Test
    public void extractsSharedAlbumUrlsGracefully() {
        String html = "foo https://lh3.googleusercontent.com/pw/AP1GczM1234567890abcdefghijk12345 bar "
                + "https://lh3.googleusercontent.com/a/ACg8ocAvatarShouldBeSkipped1234567890 baz";
        List<String> full = SlideshowStore.extractSharedAlbumUrls(html, false);
        assertEquals(1, full.size());
        assertTrue(full.get(0).endsWith("=w1920-h1080"));

        List<String> light = SlideshowStore.extractSharedAlbumUrls(html, true);
        assertEquals(1, light.size());
        assertTrue(light.get(0).endsWith("=w1280-h720"));

        assertTrue(SlideshowStore.extractSharedAlbumUrls("no urls here", false).isEmpty());
    }

    @Test
    public void uploadServerRequiresPinAndValidatesContent() throws Exception {
        File dir = tmp.newFolder("srv");
        try (SlideshowUploadServer srv = new SlideshowUploadServer(dir, 28, null)) {
            srv.start(InetAddress.getByName("127.0.0.1"), 0);
            String base = "http://127.0.0.1:" + srv.port();

            // Wrong PIN -> 401
            HttpURLConnection c1 = (HttpURLConnection) new URL(base + "/upload").openConnection();
            c1.setRequestMethod("POST");
            c1.setDoOutput(true);
            c1.setRequestProperty("X-Omarchy-Pin", "000000");
            try (OutputStream os = c1.getOutputStream()) { os.write(fakeJpeg()); }
            assertEquals(401, c1.getResponseCode());

            // Valid PIN + HTML -> 400
            HttpURLConnection c2 = (HttpURLConnection) new URL(base + "/upload").openConnection();
            c2.setRequestMethod("POST");
            c2.setDoOutput(true);
            c2.setRequestProperty("X-Omarchy-Pin", srv.pin());
            try (OutputStream os = c2.getOutputStream()) { os.write("<html>nope</html>".getBytes(StandardCharsets.UTF_8)); }
            assertEquals(400, c2.getResponseCode());

            // Valid PIN + MP4 -> 200
            HttpURLConnection c3 = (HttpURLConnection) new URL(base + "/upload").openConnection();
            c3.setRequestMethod("POST");
            c3.setDoOutput(true);
            c3.setRequestProperty("X-Omarchy-Pin", srv.pin());
            try (OutputStream os = c3.getOutputStream()) { os.write(fakeMp4()); }
            assertEquals(200, c3.getResponseCode());

            assertEquals(1, SlideshowStore.listMedia(dir, "", 28).size());
        }
    }

    @Test
    public void slideshowIsOffUntilExplicitlyEnabled() throws Exception {
        assertFalse(new LauncherConfig(null, new org.json.JSONObject(), 0L).slideshowEnabled);
        org.json.JSONObject j = new org.json.JSONObject();
        SlideshowQrDialog.setEnabled(j, true);
        assertTrue(new LauncherConfig(null, j, 0L).slideshowEnabled);
        j.getJSONObject("slideshow").put("intervalSec", 20);
        SlideshowQrDialog.setEnabled(j, false);
        LauncherConfig off = new LauncherConfig(null, j, 0L);
        assertFalse(off.slideshowEnabled);
        assertEquals(20, off.slideshowIntervalSec);
        SlideshowQrDialog.setEnabled(j, true);
        assertTrue(new LauncherConfig(null, j, 0L).slideshowEnabled);
    }

    @Test
    public void uploadDialogOnlyAdvertisesLocalIpv4() throws Exception {
        assertTrue(SlideshowQrDialog.usableLan(InetAddress.getByName("192.168.1.20")));
        assertTrue(SlideshowQrDialog.usableLan(InetAddress.getByName("10.0.0.5")));
        assertFalse(SlideshowQrDialog.usableLan(InetAddress.getByName("127.0.0.1")));
        assertFalse(SlideshowQrDialog.usableLan(InetAddress.getByName("169.254.1.2")));
        assertFalse(SlideshowQrDialog.usableLan(InetAddress.getByName("8.8.8.8")));
        assertFalse(SlideshowQrDialog.usableLan(InetAddress.getByName("fd00::1")));
    }

    @Test
    public void onlyNarrowScreensUseShortHeader() {
        assertTrue(SlideshowActivity.isNarrowHeader(640));
        assertFalse(SlideshowActivity.isNarrowHeader(960));
        assertFalse(SlideshowActivity.isNarrowHeader(1920));
        assertFalse(SlideshowActivity.isNarrowHeader(0));
    }
}
