package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.json.JSONObject;
import org.junit.Test;

/** homeWidgets.apps toggles the bottom app bar on Home (default on); hiding it frees the bottom margin for panels/grid. */
public class HomeAppBarToggleTest {

    @Test
    public void homeAppsDefaultsOnAndRespectsConfig() throws Exception {
        assertTrue(new LauncherConfig(null, null, 0L).wApps);
        assertTrue(new LauncherConfig(null, new JSONObject(), 0L).wApps);
        JSONObject off = new JSONObject().put("homeWidgets", new JSONObject().put("apps", false));
        assertFalse(new LauncherConfig(null, off, 0L).wApps);
        JSONObject on = new JSONObject().put("homeWidgets", new JSONObject().put("apps", true));
        assertTrue(new LauncherConfig(null, on, 0L).wApps);
    }

    @Test
    public void dockTopFallsBackToBottomMarginWhenAppBarHidden() {
        // Visible app bar uses appWin top + translation (0 before first layout)
        assertEquals(780, HomeV29.dockTop(true, 780, 0f, 1080, 16));
        assertEquals(760, HomeV29.dockTop(true, 780, -20f, 1080, 16));
        assertEquals(0, HomeV29.dockTop(true, 0, 0f, 1080, 16));
        // Hidden app bar uses homeHeight - bottomInset so widgets and grid can use the lower area
        assertEquals(1064, HomeV29.dockTop(false, 0, 0f, 1080, 16));
        assertEquals(0, HomeV29.dockTop(false, 0, 0f, 0, 16));
    }
}
