package com.omarchytv.home;

import static org.junit.Assert.assertTrue;

import org.junit.Test;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

/** The aquarium synth yields the audio to music that is already playing (Radiomarchy, a music app). */
public class SaverMusicGuardTest {
    private static String src() throws Exception {
        Path p = Path.of("src/main/java/com/omarchytv/home/AsciiSaverView.java");
        if (!Files.isRegularFile(p)) p = Path.of("app/src/main/java/com/omarchytv/home/AsciiSaverView.java");
        return new String(Files.readAllBytes(p), StandardCharsets.UTF_8);
    }

    @Test
    public void theSynthDoesNotStartOverPlayingMusic() throws Exception {
        String src = src();
        int guard = src.indexOf("if (otherMusicActive())");
        int start = src.indexOf("synthRunning = true;", Math.max(0, guard));
        assertTrue("startSynth must check otherMusicActive() before starting the thread", guard > 0 && start > guard);
        assertTrue("music is detected with AudioManager.isMusicActive()", src.contains("isMusicActive()"));
        assertTrue("the synth asks for audio focus", src.contains("requestAudioFocus"));
        assertTrue("focus is given back when the synth stops", src.contains("abandonAudioFocus"));
    }

    @Test
    public void losingAudioFocusStopsTheSynth() throws Exception {
        String src = src();
        int at = src.indexOf("focusListener = change ->");
        assertTrue(at > 0);
        String listener = src.substring(at, src.indexOf("};", at));
        assertTrue(listener.contains("AUDIOFOCUS_LOSS"));
        assertTrue(listener.contains("stopSynth()"));
    }
}
