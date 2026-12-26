package com.omarchytv.home;

import org.junit.Test;
import static org.junit.Assert.*;

public class TermMirrorTest {
    @Test
    public void sanitizeStripsAnsiAndCapsLines() {
        String colored = "\u001B[32mPASS\u001B[0m build ok";
        assertEquals("PASS build ok", TermMirrorActivity.sanitizeText(colored));

        StringBuilder many = new StringBuilder();
        for (int i = 0; i < 120; i++) many.append("line ").append(i).append("\n");
        String out = TermMirrorActivity.sanitizeText(many.toString());
        assertTrue(out.split("\n", -1).length <= TermMirrorActivity.MAX_LINES);
        assertTrue(out.contains("line 119"));
    }
}
