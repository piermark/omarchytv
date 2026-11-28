package com.omarchytv.home.link;

import org.json.JSONException;
import org.json.JSONObject;

/**
 * v2.23 the PC's camera and microphone inside an OmarchyTV screen (WebRTC, receive only on the TV).
 * One call at a time. The PC posts its offer (POST /v1/rtc); the TV asks its owner every time; on yes the call
 * screen answers, and the PC reads the answer back (GET /v1/rtc). Nothing is kept after the call.
 * States: consent (the TV is asking), answered (the screen gave its answer), declined, ended.
 */
public final class RtcCall {
    public static final int SDP_MAX = 48 * 1024;
    private static String id, state = "ended", offer, answer, why = "";
    private static long at;
    private static int seq;

    private RtcCall() {
    }

    /** A plain SDP: starts with v=0, printable lines only, ≤ 48 KiB. */
    public static boolean validSdp(String s) {
        if (s == null || s.length() < 10 || s.length() > SDP_MAX || !s.startsWith("v=0")) return false;
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c != '\r' && c != '\n' && (c < 0x20 || c > 0x7e)) return false;
        }
        return true;
    }

    /** Starts a new call (a call in progress is replaced: the PC hung up and dialled again). Returns its id. */
    public static synchronized String offer(String sdp, long now) {
        seq++;
        id = "c" + Long.toString(now % 1000000L, 36) + seq;
        state = "consent";
        offer = sdp;
        answer = null;
        why = "";
        at = now;
        return id;
    }

    public static synchronized String offerFor(String callId) {
        return callId != null && callId.equals(id) && "consent".equals(state) ? offer : null;
    }

    public static synchronized boolean answered(String callId, String sdp) {
        if (callId == null || !callId.equals(id) || !"consent".equals(state) || !validSdp(sdp)) return false;
        answer = sdp;
        state = "answered";
        return true;
    }

    public static synchronized void declined(String callId, String reason) {
        if (callId == null || !callId.equals(id) || "ended".equals(state)) return;
        state = "declined";
        why = LinkServer.printable(reason == null ? "" : reason, 80);
        offer = null;
    }

    /** The TV's screen closed or the PC hung up. */
    public static synchronized void end(String callId) {
        if (callId != null && !callId.equals(id)) return;
        state = "ended";
        offer = null;
        answer = null;
    }

    public static synchronized boolean live(String callId) {
        return callId != null && callId.equals(id) && ("consent".equals(state) || "answered".equals(state));
    }

    /** {id, state, answer?, reason?}; a call left asking for two minutes counts as declined. */
    public static synchronized JSONObject view(long now) {
        if ("consent".equals(state) && now - at > 120_000L) {
            state = "declined";
            why = "no answer on the TV";
        }
        try {
            JSONObject o = new JSONObject().put("state", state);
            if (id != null) o.put("id", id);
            if ("answered".equals(state)) o.put("answer", answer);
            if (!why.isEmpty()) o.put("reason", why);
            return o;
        } catch (JSONException e) {
            return new JSONObject();
        }
    }
}
