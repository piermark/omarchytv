package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** v2.25: the Radiomarchy Stations pane lists Omarchy Radio, the public presets, then the owner's stations. */
public class RadioStationsCatalogueTest {
    @Test
    public void catalogueIsOmarchyPresetsThenOwnerStations() throws Exception {
        JSONObject radio = new JSONObject().put("stations", new JSONArray()
                .put(new JSONObject().put("id", "mine").put("name", "My Station").put("url", "https://example.com/live.mp3").put("fav", true))
                .put(new JSONObject().put("id", "rp-copy").put("name", "Radio Paradise copy").put("url", "https://stream.radioparadise.com/aac-320")));
        List<RadioStations.Station> all = RadioStations.catalogue(radio);
        int presets = RadioStations.presets().size();
        assertEquals("omarchy", all.get(0).id);
        assertEquals(presets + 2, all.size());            // the preset Radio Paradise URL is not doubled
        assertEquals("mine", all.get(presets + 1).id);    // the owner's station comes after the presets
        Set<String> urls = new HashSet<>();
        for (RadioStations.Station s : all) assertTrue("each URL once: " + s.url, urls.add(s.url));
    }

    @Test
    public void catalogueWorksWithoutConfig() {
        List<RadioStations.Station> all = RadioStations.catalogue(null);
        assertEquals(RadioStations.presets().size() + 1, all.size());
        assertEquals("omarchy", all.get(0).id);
    }

    @Test
    public void presetsAreHttpsAndWithinTheUrlRule() {
        for (RadioStations.Station s : RadioStations.presets()) {
            assertTrue(s.id + " is https", s.url.startsWith("https://"));
            assertTrue(s.id + " passes the URL rule", RadioStations.urlAllowed(s.url, false));
            assertTrue(s.id + " has an id the config accepts", RadioStations.ID.matcher(s.id).matches());
        }
    }

    @Test
    public void hostStripsWww() {
        assertEquals("ice1.somafm.com", RadioStations.host("https://ice1.somafm.com/groovesalad-128-mp3"));
        assertEquals("", RadioStations.host("not a url"));
    }
}
