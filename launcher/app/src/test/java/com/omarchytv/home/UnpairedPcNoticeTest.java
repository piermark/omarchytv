package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertTrue;

import com.omarchytv.home.link.QrEncoder;

import org.junit.Test;

/** Defect 2: hide PC-dependent AI credits while unpaired and show one pairing QR notice instead. */
public class UnpairedPcNoticeTest {
    @Test
    public void hidesAiCreditsWhileUnpairedUnlessNativeOrCached() {
        assertFalse(HomeV29.showAiPanel(1, 0, true, false, false, false));
        assertTrue(HomeV29.showAiPanel(1, 0, true, true, false, false));
        assertTrue(HomeV29.showAiPanel(1, 0, true, false, true, false));
        assertTrue(HomeV29.showAiPanel(1, 0, true, false, false, true));
        assertFalse(HomeV29.showAiPanel(1, 1, true, true, true, true));
        assertFalse(HomeV29.showAiPanel(1, 0, false, true, true, true));
    }

    @Test
    public void pairingQrPayloadIncludesLanFragmentAndEncodesCleanly() {
        String url = HomeV29.pairingQrPayload("https://github.com/piermark/omarchytv/blob/main/skills/README.md?v=2.24.0",
                "192.0.2.10", 47800);
        assertEquals("https://github.com/piermark/omarchytv/blob/main/skills/README.md?v=2.24.0#tv=192.0.2.10:47800", url);
        boolean[][] qr = QrEncoder.encode(url);
        assertNotNull(qr);
        assertTrue(qr.length >= 21);

        String offline = HomeV29.pairingQrPayload("", null, 47800);
        assertEquals(SkillQr.BASE, offline);
        assertNotNull(QrEncoder.encode(offline));
    }
}
