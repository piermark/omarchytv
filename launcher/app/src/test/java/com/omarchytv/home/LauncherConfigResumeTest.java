package com.omarchytv.home;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertSame;
import static org.junit.Assert.assertTrue;

import android.content.Context;
import android.content.ContextWrapper;

import org.json.JSONObject;
import org.junit.Test;

public class LauncherConfigResumeTest {
    private static final String[] FLAGS = {"pulseDefault215", "eyesWp221", "fractalWp220"};

    @Test
    public void completedMigrationsReuseTheCachedConfigWithoutTouchingStorage() throws Exception {
        JSONObject j = new JSONObject();
        for (String flag : FLAGS) j.put(flag, true);
        LauncherConfig cfg = new LauncherConfig(null, j, 0L);
        assertFalse(cfg.needsResumeMigrations);
        Context app = new ContextWrapper(null) {
            @Override public Context getApplicationContext() {
                throw new AssertionError("An update would rewrite omarchytv.json");
            }
        };
        assertSame(cfg, cfg.migrateOnResume(app));
    }

    @Test
    public void newAndPartiallyMigratedConfigsStillNeedAnUpdate() throws Exception {
        assertTrue(new LauncherConfig(null, null, 0L).needsResumeMigrations);
        JSONObject j = new JSONObject();
        for (String flag : FLAGS) j.put(flag, true);
        for (String flag : FLAGS) {
            j.remove(flag);
            assertTrue(flag, new LauncherConfig(null, j, 0L).needsResumeMigrations);
            j.put(flag, false);
            assertTrue(flag, new LauncherConfig(null, j, 0L).needsResumeMigrations);
            j.put(flag, true);
        }
    }
}
