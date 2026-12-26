package com.omarchytv.home;

import com.omarchytv.home.link.Agents;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Opt-in Home notice (default off): when an agent the PC reports goes from working to "done"/"error", or starts
 * needing input, Home shows a short toast with the agent's name and the status word only (never the step, title
 * or question). The first list after Home starts only sets the baseline, so nothing is announced for old states.
 */
final class AgentNotice {
    AgentNotice() {
    }

    static final class Event {
        final String name;
        /** "done", "error" or "needs_input". */
        final String kind;
        Event(String name, String kind) {
            this.name = name;
            this.kind = kind;
        }
    }

    private final Map<String, String> last = new HashMap<>();
    private boolean primed;

    private static String state(Agents.Agent g) {
        if (g.needsInput) return "needs_input";
        return g.status == null ? "idle" : g.status;
    }

    private static boolean working(String s) {
        return "thinking".equals(s) || "running".equals(s) || "waiting".equals(s) || "needs_input".equals(s);
    }

    /** Feed every agent list; returns the events to announce (empty on the first call). */
    List<Event> update(Agents a) {
        List<Event> out = new ArrayList<>();
        if (a == null) return out;
        Map<String, String> now = new HashMap<>();
        for (Agents.Agent g : a.list) {
            String id = g.id == null || g.id.isEmpty() ? g.name : g.id;
            if (id == null) continue;
            String s = state(g);
            now.put(id, s);
            if (!primed) continue;
            String prev = last.get(id);
            if (prev == null || prev.equals(s)) continue;
            String name = g.name == null || g.name.isEmpty() ? id : g.name;
            if ("needs_input".equals(s) && !"needs_input".equals(prev)) out.add(new Event(name, "needs_input"));
            else if (("done".equals(s) || "error".equals(s)) && working(prev)) out.add(new Event(name, s));
        }
        last.clear();
        last.putAll(now);
        primed = true;
        return out;
    }

    void reset() {
        last.clear();
        primed = false;
    }
}
