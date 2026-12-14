package com.omarchytv.home.link;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import java.io.File;

public class LinkStoreTest {
    @Rule public TemporaryFolder dir = new TemporaryFolder();
    private long now = 1_000_000L;

    @Test
    public void onlyAddressChangesRequestAPublicRefresh() {
        File file = new File(dir.getRoot(), "link.json");
        LinkStore store = new LinkStore(file, () -> now);
        store.put("pc", "PC", LinkCrypto.randomBytes(32), "a");
        long paired = store.get("pc").lastSeen;

        now += 61_000L;
        assertFalse(store.seen("pc", "a"));
        assertEquals(now / 1000, store.get("pc").lastSeen);
        assertEquals(paired, new LinkStore(file).get("pc").lastSeen);

        now = (paired + 15 * 60) * 1000;
        assertFalse(store.seen("pc", "a"));
        assertEquals(now / 1000, new LinkStore(file).get("pc").lastSeen);

        now += 1000L;
        assertTrue(store.seen("pc", "b"));
        LinkStore.Pc saved = new LinkStore(file).get("pc");
        assertEquals("b", saved.lastAddress);
        assertEquals(now / 1000, saved.lastSeen);
        assertFalse(store.seen("pc", null));
        assertFalse(store.seen("pc", "b"));
        assertFalse(store.seen("unknown", "a"));
    }
}
