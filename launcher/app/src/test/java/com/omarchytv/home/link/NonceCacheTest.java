package com.omarchytv.home.link;

import static org.junit.Assert.assertEquals;

import org.junit.Test;

/** 2.23.3 (audit): replays are refused, nonces expire, and a full cache fails closed instead of forgetting. */
public class NonceCacheTest {
    @Test
    public void replayIsRefusedUntilItExpires() {
        NonceCache c = new NonceCache(240_000L, 100);
        assertEquals(NonceCache.Result.FRESH, c.check("pc1 n1", 1_000));
        assertEquals(NonceCache.Result.REPLAY, c.check("pc1 n1", 2_000));
        assertEquals(NonceCache.Result.FRESH, c.check("pc2 n1", 2_000));   // the key includes the PC
        assertEquals(NonceCache.Result.REPLAY, c.check("pc1 n1", 241_000));
        assertEquals(NonceCache.Result.FRESH, c.check("pc1 n1", 241_001));   // past the TTL the timestamp check refuses it
    }

    @Test
    public void fullFailsClosedAndFreesAsEntriesExpire() {
        NonceCache c = new NonceCache(1_000L, 3);
        for (int i = 0; i < 3; i++) assertEquals(NonceCache.Result.FRESH, c.check("n" + i, 100 + i));
        assertEquals(NonceCache.Result.FULL, c.check("n3", 200));   // never accepted without being remembered
        assertEquals(NonceCache.Result.REPLAY, c.check("n0", 200));  // and the old ones are still remembered
        assertEquals(NonceCache.Result.FRESH, c.check("n3", 1_101)); // n0 expired: room again
        assertEquals(3, c.size());
    }

    @Test
    public void aClockThatJumpsBackDoesNotKeepEntriesForever() {
        NonceCache c = new NonceCache(1_000L, 10);
        c.check("a", 5_000);
        c.check("b", 100);   // the clock went back
        assertEquals(NonceCache.Result.REPLAY, c.check("b", 200));
        assertEquals(2, c.size());
    }
}
