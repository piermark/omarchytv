package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

import java.util.Arrays;

/** Phase 1 item 4: verify diagnostics redaction strips IPs, MACs, hostnames, usernames and emails. */
public class DiagnosticsRedactorTest {
    @Test
    public void stripsNetworkAndIdentityTokensFromStrings() {
        String raw = "12:34:56 paired alice@example.com from 192.0.2.44:47800 mac aa:bb:cc:dd:ee:ff "
                + "ipv6 fe80::1a2b:3c4d:5e6f:7890 path /home/alice/work host=workstation.local user=alice";
        String clean = DiagnosticsRedactor.redactString(raw);
        assertFalse(clean.contains("alice@example.com"));
        assertFalse(clean.contains("192.0.2.44"));
        assertFalse(clean.contains("aa:bb:cc:dd:ee:ff"));
        assertFalse(clean.contains("fe80::1a2b"));
        assertFalse(clean.contains("/home/alice"));
        assertFalse(clean.contains("workstation.local"));
        assertFalse(clean.contains("user=alice"));
        assertTrue(clean.contains("<email>"));
        assertTrue(clean.contains("<ip>"));
        assertTrue(clean.contains("<mac>"));
        assertTrue(clean.contains("/home/<user>"));
    }

    @Test
    public void redactsStructuredDiagnosticsJsonAndKnownNames() throws Exception {
        JSONObject raw = new JSONObject()
                .put("launcherVersion", "2.24.0")
                .put("network", new JSONObject().put("lan", "198.51.100.20").put("tailnet", "100.64.0.9").put("listening", true))
                .put("log", new JSONArray()
                        .put("03:00:01 pc devbox-01 connected from 198.51.100.5")
                        .put("03:00:02 user=jdoe mail=jdoe@example.org mac=00-11-22-33-44-55"));
        JSONObject out = DiagnosticsRedactor.redact(raw, Arrays.asList("devbox-01", "jdoe"));
        assertEquals("2.24.0", out.getString("launcherVersion"));
        assertEquals("<ip>", out.getJSONObject("network").getString("lan"));
        assertEquals("<ip>", out.getJSONObject("network").getString("tailnet"));
        String l0 = out.getJSONArray("log").getString(0);
        String l1 = out.getJSONArray("log").getString(1);
        assertFalse(l0.contains("devbox-01"));
        assertFalse(l0.contains("198.51.100.5"));
        assertFalse(l1.contains("jdoe"));
        assertFalse(l1.contains("00-11-22-33-44-55"));
    }
}
