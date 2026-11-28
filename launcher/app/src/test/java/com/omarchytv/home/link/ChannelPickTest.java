package com.omarchytv.home.link;

import static org.junit.Assert.assertEquals;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

public class ChannelPickTest {
    static JSONArray list() throws Exception {
        return new JSONArray()
                .put(new JSONObject().put("id", 11).put("number", "1").put("name", "Rai 1"))
                .put(new JSONObject().put("id", 12).put("number", "5-1").put("name", "Canale 5"))
                .put(new JSONObject().put("id", 13).put("number", "20.2").put("name", "Twenty"));
    }

    @Test
    public void byIdNumberAndStep() throws Exception {
        JSONArray l = list();
        assertEquals(1, ChannelPick.pick(l, new JSONObject().put("id", 12), -1));
        assertEquals(-1, ChannelPick.pick(l, new JSONObject().put("id", 99), -1));
        assertEquals(0, ChannelPick.pick(l, new JSONObject().put("number", 1), -1));
        assertEquals(1, ChannelPick.pick(l, new JSONObject().put("number", "5"), -1));     // 5 finds 5-1
        assertEquals(2, ChannelPick.pick(l, new JSONObject().put("number", "20-2"), -1));  // 20-2 and 20.2 are the same
        assertEquals(-1, ChannelPick.pick(l, new JSONObject().put("number", "7"), -1));
        assertEquals(-2, ChannelPick.pick(l, new JSONObject().put("step", 1), -1));        // nothing tuned yet
        assertEquals(2, ChannelPick.pick(l, new JSONObject().put("step", 1), 12));
        assertEquals(0, ChannelPick.pick(l, new JSONObject().put("step", 1), 13));         // wraps around
        assertEquals(2, ChannelPick.pick(l, new JSONObject().put("step", -1), 11));
        assertEquals(-1, ChannelPick.pick(new JSONArray(), new JSONObject().put("id", 11), -1));
    }
}
