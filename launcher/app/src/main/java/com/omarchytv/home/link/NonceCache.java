package com.omarchytv.home.link;

import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * 2.23.3 (audit): the replay guard for signed requests. Nonces are kept for {@code ttlMs} in arrival order, so the
 * expired ones are dropped from the head (no full scan per request). When the cache is full it fails closed: the
 * request is refused (503 busy) instead of being accepted with a nonce nobody remembers, which was the old
 * behaviour above 20,000 entries. Only requests with a good signature reach it, so only a paired PC can fill it.
 */
final class NonceCache {
    enum Result { FRESH, REPLAY, FULL }

    private final LinkedHashMap<String, Long> seen = new LinkedHashMap<>();
    private final long ttlMs;
    private final int max;

    NonceCache(long ttlMs, int max) {
        this.ttlMs = ttlMs;
        this.max = max;
    }

    synchronized Result check(String key, long now) {
        for (Iterator<Map.Entry<String, Long>> it = seen.entrySet().iterator(); it.hasNext(); ) {
            Map.Entry<String, Long> e = it.next();
            // Only what is really older than the TTL goes. After the clock jumps back, newer-looking entries stay
            // (dropping them would reopen a replay window); the size cap still bounds them, failing closed.
            if (now - e.getValue() <= ttlMs) break;   // the rest arrived later
            it.remove();
        }
        if (seen.containsKey(key)) return Result.REPLAY;
        if (seen.size() >= max) return Result.FULL;
        seen.put(key, now);
        return Result.FRESH;
    }

    synchronized int size() {
        return seen.size();
    }
}
