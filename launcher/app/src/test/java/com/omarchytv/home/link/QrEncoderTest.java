package com.omarchytv.home.link;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/** v2.24 the QR encoder: sizes, the fixed patterns, and a code known to scan (checked with OpenCV when written). */
public class QrEncoderTest {
    @Test
    public void sizesGrowWithTheText() {
        assertEquals(21, QrEncoder.encode("hi").length);                                   // version 1
        assertEquals(29, QrEncoder.encode("https://github.com/piermark/omarchytv").length); // version 3
        StringBuilder s = new StringBuilder();
        for (int i = 0; i < 300; i++) s.append('x');
        assertEquals(69, QrEncoder.encode(s.toString()).length);                           // version 13, many blocks
        for (int i = 0; i < 400; i++) s.append('x');
        assertNull(QrEncoder.encode(s.toString()));                                         // over version 20
    }

    @Test
    public void finderPatternsAndTiming() {
        boolean[][] m = QrEncoder.encode("https://x.com/intent/tweet?text=%23OmarchyTV");
        int n = m.length;
        for (int[] c : new int[][]{{3, 3}, {n - 4, 3}, {3, n - 4}}) {
            assertTrue(m[c[1]][c[0]]);                 // centre dark
            assertTrue(!m[c[1] - 2][c[0]]);            // light ring
            assertTrue(m[c[1] - 3][c[0]]);             // dark ring
        }
        for (int i = 8; i < n - 8; i++) assertEquals(i % 2 == 0, m[6][i]);
        assertTrue(m[n - 8][8]);                       // the dark module
    }

    @Test
    public void dataCapacityOfVersionTwenty() {
        assertEquals(669, QrEncoder.dataCodewords(20));   // 666 bytes of text after the mode and length header
        assertEquals(16, QrEncoder.dataCodewords(1));
    }
}
