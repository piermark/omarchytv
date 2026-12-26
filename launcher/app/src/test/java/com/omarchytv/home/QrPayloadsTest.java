package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertTrue;

import com.omarchytv.home.link.QrEncoder;

import org.junit.Test;

/** Phase 1 item 3: QR payloads for phone pairing, theme sharing, guest Wi-Fi, and GitHub issue links. */
public class QrPayloadsTest {
    @Test
    public void wifiQrFollowsStandardFormatAndEscapesSpecialChars() {
        assertEquals("WIFI:T:WPA;S:Guest\\;Net;P:p\\:a\\,s\\\\s;;",
                QrPayloads.wifiQr("Guest;Net", "p:a,s\\s", false));
        assertEquals("WIFI:T:nopass;S:OpenCafe;H:true;;",
                QrPayloads.wifiQr("OpenCafe", "", true));
        assertEquals("", QrPayloads.wifiQr("   ", "secret", false));
        assertNotNull(QrEncoder.encode(QrPayloads.wifiQr("GuestNet", "hunter2", false)));
    }

    @Test
    public void phonePairThemeShareAndGithubIssueEncodeCleanly() {
        String pair = QrPayloads.phonePairUrl("192.0.2.10", 47800, "123456", SkillQr.BASE);
        assertEquals("http://192.0.2.10:47800/settings/?code=123456", pair);
        assertNotNull(QrEncoder.encode(pair));

        String theme = QrPayloads.themeShareUri(Theme.cur());
        assertTrue(theme.startsWith("omarchytv://theme?name="));
        assertTrue(theme.contains("&bg="));
        assertTrue(theme.contains("&accent="));
        assertNotNull(QrEncoder.encode(theme));

        String issue = QrPayloads.githubIssueUrl("2.24.0", "14", 34);
        assertTrue(issue.startsWith(QrPayloads.GITHUB_ISSUES_NEW + "?body="));
        assertTrue(issue.contains("2.24.0"));
        assertFalse(issue.contains("192."));
        assertNotNull(QrEncoder.encode(issue));
    }
}
