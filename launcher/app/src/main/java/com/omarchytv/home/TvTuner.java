package com.omarchytv.home;

import android.Manifest;
import android.content.ContentResolver;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.media.tv.TvContract;
import android.media.tv.TvInputInfo;
import android.media.tv.TvInputManager;
import android.net.Uri;
import android.os.Build;
import android.util.Log;

import com.omarchytv.home.link.ChannelPick;

import org.json.JSONArray;
import org.json.JSONObject;

/**
 * v2.23 the TV's tuner and inputs through the TV Input Framework (Sony and most tuner TVs): the channel list from
 * TvContract (READ_TV_LISTINGS, which the owner allows on the TV), tuning with ACTION_VIEW on a channel URI (the
 * TV's own app plays it), and switching to a passthrough input such as HDMI. No key injection.
 */
final class TvTuner {
    private static final String TAG = "TvTuner";
    static final int MAX_CHANNELS = 500;
    private static long lastTuned = -1;   // the TV app does not say which channel is on: steps start from ours

    private TvTuner() {
    }

    static boolean hasTif(Context c) {
        return c.getPackageManager().hasSystemFeature(PackageManager.FEATURE_LIVE_TV) && c.getSystemService(TvInputManager.class) != null;
    }

    static boolean listingsAllowed(Context c) {
        return Build.VERSION.SDK_INT >= 26 && hasTif(c)
                && c.checkSelfPermission("android.permission.READ_TV_LISTINGS") == PackageManager.PERMISSION_GRANTED;
    }

    /** Null when the TV has no listings or the permission is off. */
    static JSONArray channels(Context c) {
        if (!listingsAllowed(c)) return null;
        JSONArray out = new JSONArray();
        String[] cols = {TvContract.Channels._ID, TvContract.Channels.COLUMN_DISPLAY_NUMBER, TvContract.Channels.COLUMN_DISPLAY_NAME,
                TvContract.Channels.COLUMN_INPUT_ID, TvContract.Channels.COLUMN_BROWSABLE};
        ContentResolver cr = c.getContentResolver();
        try (Cursor k = cr.query(TvContract.Channels.CONTENT_URI, cols, null, null, null)) {
            while (k != null && k.moveToNext() && out.length() < MAX_CHANNELS) {
                if (k.getInt(4) == 0) continue;   // hidden by the owner in the TV's channel list
                out.put(new JSONObject().put("id", k.getLong(0)).put("number", nz(k.getString(1)))
                        .put("name", com.omarchytv.home.link.ChannelPick.clean(nz(k.getString(2)), 60)).put("input", nz(k.getString(3))));
            }
        } catch (Exception e) {
            Log.w(TAG, "channels: " + e);
            return null;
        }
        return out;
    }

    private static String nz(String s) {
        return s == null ? "" : s;
    }

    static int tune(Context c, JSONObject b) {
        JSONArray ch = channels(c);
        if (ch == null || ch.length() == 0) return 409;
        int i = ChannelPick.pick(ch, b, lastTuned);
        if (i == -2) return 409;
        if (i < 0) return 404;
        long id = ch.optJSONObject(i).optLong("id");
        if (!view(c, TvContract.buildChannelUri(id))) return 409;
        lastTuned = id;
        return 200;
    }

    /** Null on a TV without the TV Input Framework. */
    static JSONArray inputs(Context c) {
        if (!hasTif(c)) return null;
        JSONArray out = new JSONArray();
        try {
            for (TvInputInfo t : c.getSystemService(TvInputManager.class).getTvInputList()) {
                CharSequence label = t.loadLabel(c);
                out.put(new JSONObject().put("id", t.getId()).put("label", com.omarchytv.home.link.ChannelPick.clean(label == null ? "" : label.toString(), 60))
                        .put("type", type(t.getType())).put("passthrough", t.isPassthroughInput()));
            }
        } catch (Exception e) {
            Log.w(TAG, "inputs: " + e);
            return null;
        }
        return out;
    }

    static String type(int t) {
        switch (t) {
            case TvInputInfo.TYPE_HDMI: return "hdmi";
            case TvInputInfo.TYPE_TUNER: return "tuner";
            case TvInputInfo.TYPE_COMPOSITE: return "composite";
            case TvInputInfo.TYPE_COMPONENT: return "component";
            case TvInputInfo.TYPE_DISPLAY_PORT: return "displayport";
            case TvInputInfo.TYPE_DVI: return "dvi";
            case TvInputInfo.TYPE_SCART: return "scart";
            case TvInputInfo.TYPE_SVIDEO: return "svideo";
            case TvInputInfo.TYPE_VGA: return "vga";
            default: return "other";
        }
    }

    static int switchTo(Context c, String id) {
        if (!hasTif(c)) return 409;
        TvInputInfo found = null;
        for (TvInputInfo t : c.getSystemService(TvInputManager.class).getTvInputList()) if (t.getId().equals(id)) found = t;
        if (found == null) return 404;
        if (!found.isPassthroughInput()) return 409;
        return view(c, TvContract.buildChannelUriForPassthroughInput(id)) ? 200 : 409;
    }

    private static boolean view(Context c, Uri u) {
        try {
            c.startActivity(new Intent(Intent.ACTION_VIEW, u).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            return true;
        } catch (RuntimeException e) {
            Log.w(TAG, "view " + u + ": " + e);
            return false;
        }
    }
}
