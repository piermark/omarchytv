package com.omarchytv.home;

import org.junit.Test;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;

/** #195: Pulse system CPU widget falls back to real load/process ticks instead of cpufreq max-clock 100%. */
public class PulseCpuLoadTest {

    @Test
    public void procStatDeltaComputesBusyPercent() {
        long[] t1 = PulseSaver.parseProcStatLine("cpu  100 0 50 350 0 0 0 0 0 0");
        long[] t2 = PulseSaver.parseProcStatLine("cpu  120 0 57 423 0 0 0 0 0 0");
        assertNotNull(t1);
        assertNotNull(t2);
        assertEquals(0.0, PulseSaver.procStatDeltaPercent(null, t1), 0.01);
        assertEquals(27.0, PulseSaver.procStatDeltaPercent(t1, t2), 0.01);
    }

    @Test
    public void loadAvgScalesByCoreCountAndClamps() {
        assertEquals(27.0, PulseSaver.parseLoadAvgPercent("1.08 0.95 0.80 1/234 5678", 4), 0.01);
        assertEquals(100.0, PulseSaver.parseLoadAvgPercent("6.50 4.00 3.00 4/200 1234", 4), 0.01);
        assertEquals(-1.0, PulseSaver.parseLoadAvgPercent("", 4), 0.01);
    }

    @Test
    public void procSelfStatParsesTicksAndComputesPercent() {
        // fields after ") ": state(0) ppid(1) ... utime(11)=120 stime(12)=30 cutime(13)=5 cstime(14)=0
        String line = "1234 (com.omarchytv.home) S 1 2 3 4 5 6 7 8 9 10 120 30 5 0 20 0 10";
        long ticks1 = PulseSaver.parseProcSelfTicks(line);
        assertEquals(155L, ticks1);
        assertEquals(0.0, PulseSaver.selfCpuPercent(-1, 0, ticks1, 1000L, 100), 0.01);
        // 50 ticks in 2.0 s at 100 Hz = 25.0% of one core (matches Sony BRAVIA Android 9 measurement)
        assertEquals(25.0, PulseSaver.selfCpuPercent(ticks1, 1000L, ticks1 + 50, 3000L, 100), 0.01);
        // clamped at 100%
        assertEquals(100.0, PulseSaver.selfCpuPercent(ticks1, 1000L, ticks1 + 500, 3000L, 100), 0.01);
    }

    @Test
    public void cpuLoadDoesNotFallBackToCpufreqClockRatio() throws Exception {
        String src = new String(Files.readAllBytes(new File("src/main/java/com/omarchytv/home/PulseSaver.java").toPath()),
                StandardCharsets.UTF_8);
        assertFalse(src.contains("scaling_cur_freq"));
    }
}
