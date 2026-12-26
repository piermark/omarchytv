package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

import android.view.KeyEvent;

import org.junit.Test;

public class PcRemoteTest {
    @Test
    public void toggleSequenceEntersAndLeaves() {
        PcRemote r = new PcRemote();
        assertFalse(r.active());
        assertFalse(r.feedToggle(KeyEvent.KEYCODE_DPAD_UP, 0));
        assertFalse(r.feedToggle(KeyEvent.KEYCODE_DPAD_UP, 300));
        assertTrue(r.feedToggle(KeyEvent.KEYCODE_DPAD_DOWN, 600));
        assertTrue(r.active());
        r.feedToggle(KeyEvent.KEYCODE_DPAD_UP, 5000);
        r.feedToggle(KeyEvent.KEYCODE_DPAD_UP, 5200);
        assertTrue(r.feedToggle(KeyEvent.KEYCODE_DPAD_DOWN, 5400));
        assertFalse(r.active());
    }

    @Test
    public void slowOrDifferentSequenceDoesNotToggle() {
        PcRemote r = new PcRemote();
        r.feedToggle(KeyEvent.KEYCODE_DPAD_UP, 0);
        r.feedToggle(KeyEvent.KEYCODE_DPAD_UP, 2000);
        assertFalse(r.feedToggle(KeyEvent.KEYCODE_DPAD_DOWN, 4000));
        assertFalse(r.active());
        PcRemote s = new PcRemote();
        s.feedToggle(KeyEvent.KEYCODE_DPAD_UP, 0);
        s.feedToggle(KeyEvent.KEYCODE_DPAD_DOWN, 100);
        assertFalse(s.feedToggle(KeyEvent.KEYCODE_DPAD_DOWN, 200));
        assertFalse(s.active());
    }

    @Test
    public void onlyNavigationAndMediaKeysAreForwarded() {
        assertEquals("up", PcRemote.remoteKey(KeyEvent.KEYCODE_DPAD_UP));
        assertEquals("select", PcRemote.remoteKey(KeyEvent.KEYCODE_DPAD_CENTER));
        assertEquals("play_pause", PcRemote.remoteKey(KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE));
        assertEquals("back", PcRemote.remoteKey(KeyEvent.KEYCODE_BACK));
        assertNull(PcRemote.remoteKey(KeyEvent.KEYCODE_MENU));
        assertNull(PcRemote.remoteKey(KeyEvent.KEYCODE_HOME));
        assertNull(PcRemote.remoteKey(KeyEvent.KEYCODE_VOLUME_UP));
        assertNull(PcRemote.remoteKey(KeyEvent.KEYCODE_1));
    }
}
