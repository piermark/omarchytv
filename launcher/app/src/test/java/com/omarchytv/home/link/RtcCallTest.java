package com.omarchytv.home.link;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/** v2.23 one camera call at a time: consent, answer, decline, hang up, a stale ask, bad SDP. */
public class RtcCallTest {
    static final String OFFER = "v=0\r\no=- 1 2 IN IP4 127.0.0.1\r\ns=-\r\n";

    @Test
    public void theFlow() throws Exception {
        String id = RtcCall.offer(OFFER, 1000);
        assertEquals("consent", RtcCall.view(1000).getString("state"));
        assertEquals(OFFER, RtcCall.offerFor(id));
        assertNull(RtcCall.offerFor("other"));
        assertFalse(RtcCall.answered("other", OFFER));
        assertTrue(RtcCall.answered(id, "v=0\r\na=x\r\n"));
        assertNull(RtcCall.offerFor(id));   // only while asking
        assertTrue(RtcCall.live(id));
        RtcCall.end(id);
        assertFalse(RtcCall.live(id));
        assertFalse(RtcCall.view(2000).has("answer"));
    }

    @Test
    public void declinedOrStale() throws Exception {
        String id = RtcCall.offer(OFFER, 1000);
        RtcCall.declined(id, "declined on the TV");
        assertEquals("declined", RtcCall.view(1000).getString("state"));
        assertEquals("declined on the TV", RtcCall.view(1000).getString("reason"));
        assertFalse(RtcCall.answered(id, OFFER));
        String id2 = RtcCall.offer(OFFER, 5000);
        assertFalse(id.equals(id2));
        assertEquals("consent", RtcCall.view(5000 + 60_000).getString("state"));
        assertEquals("declined", RtcCall.view(5000 + 121_000).getString("state"));   // nobody answered the TV
        RtcCall.end(null);
    }

    @Test
    public void onlyPlainSdp() {
        assertTrue(RtcCall.validSdp(OFFER));
        assertFalse(RtcCall.validSdp(null));
        assertFalse(RtcCall.validSdp("hello world"));
        assertFalse(RtcCall.validSdp("v=0\r\n<script>\u0000"));
        StringBuilder big = new StringBuilder("v=0\r\n");
        while (big.length() <= RtcCall.SDP_MAX) big.append("a=xxxxxxxxxxxxxxxx\r\n");
        assertFalse(RtcCall.validSdp(big.toString()));
    }
}
