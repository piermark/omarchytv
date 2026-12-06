package com.omarchytv.home;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/** HomeOverride's log watch: only the system's start of the stock home (a Home press) counts. Lines from a Fire TV Stick (AFTSSS, Fire OS 7.7.1.8). */
public class HomeOverrideLogTest {

    private static final String AMAZON = "com.amazon.tv.launcher";

    @Test
    public void homePressCounts() {
        assertTrue(HomeOverride.isHomeKeyStart("I/ActivityManager(  531): START u0 {act=android.intent.action.MAIN"
                + " cat=[android.intent.category.HOME] flg=0x10200000 cmp=com.amazon.tv.launcher/.ui.HomeActivity_vNext"
                + " (has extras)} from uid 1000", AMAZON));
    }

    @Test
    public void settingsOpeningAmazonHomeDoesNot() {
        // android.settings.SETTINGS goes to a stub that starts Amazon's home from the settings app's uid
        assertFalse(HomeOverride.isHomeKeyStart("I/ActivityManager(  531): START u0 {act=android.intent.action.MAIN"
                + " cat=[android.intent.category.HOME] cmp=com.amazon.tv.launcher/.ui.HomeActivity_vNext (has extras)}"
                + " from uid 10061", AMAZON));
    }

    @Test
    public void ourOwnHomeAndNoStockHomeDoNot() {
        String ours = "I/ActivityManager(  531): START u0 {act=android.intent.action.MAIN cat=[android.intent.category.HOME]"
                + " flg=0x10200000 cmp=com.omarchytv.home/.MainActivity} from uid 1000";
        assertFalse(HomeOverride.isHomeKeyStart(ours, AMAZON));
        assertFalse(HomeOverride.isHomeKeyStart(ours, null));
    }
}
