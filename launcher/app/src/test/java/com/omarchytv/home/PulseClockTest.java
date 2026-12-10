package com.omarchytv.home;

import static org.junit.Assert.assertEquals;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;

import org.junit.Test;

/** #182: the Pulse saver's clock follows the TV's 12/24-hour setting (pulse.js is not changed). */
public class PulseClockTest {
    @Test
    public void formatFollowsTheTv() {
        assertEquals("24h", PulseSaver.clockFormat(true));
        assertEquals("12h", PulseSaver.clockFormat(false));
    }

    @Test
    public void theHubAndPulseReadThatKey() throws Exception {
        String hub = new String(Files.readAllBytes(Paths.get("src/main/assets/pulse/pulse-tv-hub.js")), StandardCharsets.UTF_8);
        String pulse = new String(Files.readAllBytes(Paths.get("src/main/assets/pulse/pulse.js")), StandardCharsets.UTF_8);
        org.junit.Assert.assertTrue(hub.contains("clock: cfg.clock || \"24h\""));   // config -> /api/state ui.clock
        org.junit.Assert.assertTrue(pulse.contains("ui.clock === \"12h\""));        // ui.clock -> the 12-hour face
    }
}
