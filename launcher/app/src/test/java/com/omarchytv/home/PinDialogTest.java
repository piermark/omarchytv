package com.omarchytv.home;

import android.view.Gravity;
import android.view.KeyEvent;
import android.view.WindowManager;
import android.view.inputmethod.EditorInfo;
import org.junit.Test;
import static org.junit.Assert.*;

public class PinDialogTest {
    @Test
    public void dialogPositionsAboveNumericKeyboardWithNoExtractUi() {
        int ime = PinDialog.imeOptions();
        assertTrue((ime & EditorInfo.IME_ACTION_DONE) != 0);
        assertTrue((ime & EditorInfo.IME_FLAG_NO_EXTRACT_UI) != 0);

        int soft = PinDialog.softInputMode();
        assertTrue((soft & WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE) != 0);
        assertTrue((soft & WindowManager.LayoutParams.SOFT_INPUT_STATE_VISIBLE) != 0);

        int grav = PinDialog.dialogGravity();
        assertEquals(Gravity.TOP | Gravity.CENTER_HORIZONTAL, grav);
    }

    @Test
    public void onlyShortScreensUseCompactLayout() {
        assertTrue(PinDialog.compactScreen(320));
        assertEquals(0, PinDialog.topOffsetDp(true));
        assertFalse(PinDialog.compactScreen(540));
        assertFalse(PinDialog.compactScreen(720));
        assertFalse(PinDialog.compactScreen(0));
        assertEquals(24, PinDialog.topOffsetDp(false));
    }

    @Test
    public void enterAndImeDoneSubmitPin() {
        assertTrue(PinDialog.isSubmitAction(EditorInfo.IME_ACTION_DONE, null));
        assertTrue(PinDialog.isSubmitAction(EditorInfo.IME_ACTION_GO, null));
        assertTrue(PinDialog.isSubmitAction(EditorInfo.IME_ACTION_SEND, null));
        assertFalse(PinDialog.isSubmitAction(EditorInfo.IME_ACTION_NEXT, null));

        assertTrue(PinDialog.isSubmitKey(KeyEvent.KEYCODE_ENTER, KeyEvent.ACTION_UP));
        assertTrue(PinDialog.isSubmitKey(KeyEvent.KEYCODE_NUMPAD_ENTER, KeyEvent.ACTION_UP));
        assertFalse(PinDialog.isSubmitKey(KeyEvent.KEYCODE_ENTER, KeyEvent.ACTION_DOWN));
        assertFalse(PinDialog.isSubmitKey(KeyEvent.KEYCODE_BACK, KeyEvent.ACTION_UP));
    }
}
