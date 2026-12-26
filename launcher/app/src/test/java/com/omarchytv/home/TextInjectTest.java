package com.omarchytv.home;

import org.junit.Test;
import static org.junit.Assert.*;

public class TextInjectTest {
    @Test
    public void sanitizeStripsControlCharsAndCapsLength() {
        assertEquals("hello world", TextInject.sanitize("hello\n world\r\u0007"));
        StringBuilder big = new StringBuilder();
        for (int i = 0; i < 800; i++) big.append('a');
        assertEquals(TextInject.MAX_LEN, TextInject.sanitize(big.toString()).length());
        assertEquals("", TextInject.sanitize(null));
    }

    @Test
    public void sanitizePreservesPrintableAndUnicode() {
        assertEquals("OmarchyTV 2.26 — caffè", TextInject.sanitize("OmarchyTV 2.26 — caffè"));
    }
}
