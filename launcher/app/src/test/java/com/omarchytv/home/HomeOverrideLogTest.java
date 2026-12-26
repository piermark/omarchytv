package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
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

    // Partner buttons, from an Insignia Fire TV (AFTDCT31, Fire OS 7.7.1.5)
    private static final String AM = "I/ActivityManager( 3161): ";

    @Test
    public void partnerButtonLines() {
        assertEquals(HomeOverride.PARTNER, HomeOverride.fireButtonTarget(AM + "START u0 {act=android.intent.action.VIEW"
                + " (has data) flg=0x10000000 cmp=com.amazon.venezia/.pdi.AppLaunchActivity (has extras)} from uid 1000"));
        assertEquals("com.amazon.bueller.music", HomeOverride.fireButtonTarget(AM + "START u0 {act=android.intent.action.MAIN"
                + " cat=[android.intent.category.LEANBACK_LAUNCHER] flg=0x10000000 pkg=com.amazon.bueller.music"
                + " cmp=com.amazon.bueller.music/com.amazon.music.MainActivity (has extras)} from uid 1000"));
        assertEquals("com.netflix.ninja", HomeOverride.fireButtonTarget(AM + "START u0 {act=android.intent.action.MAIN"
                + " cat=[android.intent.category.LAUNCHER] flg=0x10000000 pkg=com.netflix.ninja"
                + " cmp=com.netflix.ninja/.MainActivity (has extras)} from uid 1000"));
        assertEquals(HomeOverride.STORE, HomeOverride.fireButtonTarget(AM + "START u0 {flg=0x8080000"
                + " cmp=com.amazon.venezia/.details.AppDetailsActivity (has extras)} from uid 10050"));
    }

    @Test
    public void otherStartsAreNotPartnerButtons() {
        // an app OmarchyTV itself opened, an app's own second screen, and a Home press
        assertNull(HomeOverride.fireButtonTarget(AM + "START u0 {act=android.intent.action.MAIN"
                + " cat=[android.intent.category.LEANBACK_LAUNCHER] flg=0x10200000"
                + " cmp=com.amazon.firetv.youtube/dev.cobalt.app.MainActivity} from uid 10089"));
        assertNull(HomeOverride.fireButtonTarget(AM + "START u0 {cmp=com.amazon.bueller.music/com.amazon.music.activity.TemplateActivityV2} from uid 10071"));
        assertNull(HomeOverride.fireButtonTarget(AM + "START u0 {act=android.intent.action.MAIN cat=[android.intent.category.HOME]"
                + " flg=0x10200000 cmp=com.amazon.tv.launcher/.ui.HomeActivity_vNext (has extras)} from uid 1000"));
        assertNull(HomeOverride.fireButtonTarget("I/ActivityManager( 3161): Displayed com.netflix.ninja/.MainActivity: +1s"));
    }
}

