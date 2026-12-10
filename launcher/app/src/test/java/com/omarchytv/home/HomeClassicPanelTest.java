package com.omarchytv.home;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/** #192: "ai credits · pc" and the terminal stay hidden on Home's widget pages, whatever bind() runs afterwards. */
public class HomeClassicPanelTest {
    @Test
    public void onlyOnTheClassicPageOfWorkspaceOne() {
        assertTrue(HomeV29.classicPanel(1, 0, true));
        assertFalse(HomeV29.classicPanel(1, 1, true));    // a widget page: the overlap of #192
        assertFalse(HomeV29.classicPanel(1, 2, true));
        assertFalse(HomeV29.classicPanel(2, 0, true));    // another workspace
        assertFalse(HomeV29.classicPanel(1, 0, false));   // switched off in Settings → Widgets
    }
}
