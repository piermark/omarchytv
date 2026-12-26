package com.omarchytv.home;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import com.omarchytv.home.link.Agents;

import org.json.JSONObject;
import org.junit.Test;

import java.util.List;

/** Agent notices are announced only on a real change, never for the first list, and carry the name only. */
public class AgentNoticeTest {
    private static Agents list(String status, boolean needs) throws Exception {
        return Agents.parse(new JSONObject("{\"enabled\":true,\"agents\":[{\"id\":\"a1\",\"agentName\":\"Claude\",\"status\":\""
                + status + "\",\"needsInput\":" + needs + ",\"step\":\"secret step\",\"question\":\"secret question\"}]}"));
    }

    @Test
    public void firstListIsOnlyTheBaseline() throws Exception {
        AgentNotice n = new AgentNotice();
        assertTrue(n.update(list("done", false)).isEmpty());
        assertTrue(n.update(list("done", false)).isEmpty());
    }

    @Test
    public void finishAndNeedsInputAreAnnouncedOnce() throws Exception {
        AgentNotice n = new AgentNotice();
        n.update(list("running", false));
        List<AgentNotice.Event> e = n.update(list("done", false));
        assertEquals(1, e.size());
        assertEquals("Claude", e.get(0).name);
        assertEquals("done", e.get(0).kind);
        assertTrue(n.update(list("done", false)).isEmpty());
        e = n.update(list("waiting", true));
        assertEquals(1, e.size());
        assertEquals("needs_input", e.get(0).kind);
    }

    @Test
    public void idleToDoneIsNotAFinish() throws Exception {
        AgentNotice n = new AgentNotice();
        n.update(list("idle", false));
        assertTrue(n.update(list("done", false)).isEmpty());
    }

    @Test
    public void resetForgetsTheBaseline() throws Exception {
        AgentNotice n = new AgentNotice();
        n.update(list("running", false));
        n.reset();
        assertTrue(n.update(list("done", false)).isEmpty());
    }
}
