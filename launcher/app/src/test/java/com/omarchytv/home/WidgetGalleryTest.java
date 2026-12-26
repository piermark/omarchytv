package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;
import static org.junit.Assert.fail;

import org.json.JSONObject;
import org.junit.Test;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.List;

/** Phase 1 item 2: curated widget gallery with pinned SHA-256 fingerprints; refuses any mismatch. */
public class WidgetGalleryTest {
    @Test
    public void allBundledPacksVerifyAndInstallCleanly() throws Exception {
        String raw = new String(Files.readAllBytes(Paths.get("src/main/assets/widget_gallery.json")), StandardCharsets.UTF_8);
        List<WidgetGallery.Pack> packs = WidgetGallery.parse(raw);
        assertTrue(packs.size() >= 3);
        JSONObject cfg = new JSONObject();
        for (WidgetGallery.Pack p : packs) {
            assertTrue("Pinned SHA-256 mismatch for " + p.id, WidgetGallery.verify(p));
            WidgetGallery.install(cfg, p, 1, 1_798_250_000L);
        }
        assertEquals(packs.size(), cfg.getJSONArray("widgets").length());
    }

    @Test
    public void refusesAnyTamperedPayloadOrWrongHash() throws Exception {
        String raw = new String(Files.readAllBytes(Paths.get("src/main/assets/widget_gallery.json")), StandardCharsets.UTF_8);
        WidgetGallery.Pack orig = WidgetGallery.parse(raw).get(0);
        WidgetGallery.Pack tampered = new WidgetGallery.Pack(
                orig.id, orig.name, orig.author, orig.license, orig.description,
                orig.sha256, orig.payload.replace("Radiomarchy", "Tampered"));
        assertFalse(WidgetGallery.verify(tampered));

        JSONObject cfg = new JSONObject();
        try {
            WidgetGallery.install(cfg, tampered, 1, 1_798_250_000L);
            fail("Expected SecurityException on fingerprint mismatch");
        } catch (SecurityException expected) {
            assertFalse(cfg.has("widgets"));
        }
    }
}
