package com.omarchytv.home;

import android.content.Context;
import android.content.Intent;
import android.media.tv.TvContract;
import android.media.tv.TvInputInfo;
import android.media.tv.TvInputManager;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * #204 (Android TV): the "> tv" tile can open one chosen passthrough input (HDMI, AV...) instead of Live TV.
 * Opt-in through omarchytv.json "tv": {"input": "<TvInputInfo id>"}; empty (the default) keeps Live TV exactly as before.
 * Listing inputs uses TvInputManager.getTvInputList(), which needs no permission.
 */
final class TvTileInput {
    private TvTileInput() {
    }

    static final class Input {
        final String id, label;
        Input(String id, String label) {
            this.id = id;
            this.label = label;
        }
    }

    /** Top-level passthrough inputs (HDMI, AV, ...), sorted by label. Empty on devices without the TV Input Framework. */
    static List<Input> list(Context c) {
        List<Input> out = new ArrayList<>();
        if (!TvTuner.hasTif(c)) return out;
        try {
            TvInputManager tim = c.getSystemService(TvInputManager.class);
            if (tim == null) return out;
            for (TvInputInfo info : tim.getTvInputList()) {
                if (!info.isPassthroughInput() || info.getParentId() != null) continue;
                CharSequence l = info.loadLabel(c);
                String label = l == null || l.toString().trim().isEmpty() ? info.getId() : l.toString().trim();
                if (info.getType() == TvInputInfo.TYPE_HDMI && !label.toUpperCase(java.util.Locale.ROOT).contains("HDMI")) label = "HDMI " + label;
                out.add(new Input(info.getId(), label));
            }
        } catch (RuntimeException e) {
            return new ArrayList<>();
        }
        Collections.sort(out, (a, b) -> a.label.compareToIgnoreCase(b.label));
        return out;
    }

    static List<String> ids(List<Input> inputs) {
        List<String> out = new ArrayList<>();
        for (Input i : inputs) out.add(i.id);
        return out;
    }

    /** The saved choice if it is still one of the listed inputs, else "" (Live TV). */
    static String effective(String saved, List<String> ids) {
        if (saved == null) return "";
        String s = saved.trim();
        return !s.isEmpty() && ids.contains(s) ? s : "";
    }

    /** OK on the settings row: Live TV -> input 1 -> ... -> input n -> Live TV. */
    static String next(String saved, List<String> ids) {
        List<String> all = new ArrayList<>();
        all.add("");
        all.addAll(ids);
        int i = all.indexOf(effective(saved, ids));
        return all.get((i + 1) % all.size());
    }

    /** Label of the effective choice, or null for Live TV. */
    static String labelOf(String saved, List<Input> inputs) {
        String id = effective(saved, ids(inputs));
        if (id.isEmpty()) return null;
        for (Input i : inputs) if (i.id.equals(id)) return i.label;
        return null;
    }

    /** The ACTION_VIEW intent that switches the TV to a passthrough input (same as the workspace 2 sources). */
    static Intent intent(String inputId) {
        return new Intent(Intent.ACTION_VIEW).setDataAndType(
                TvContract.buildChannelUriForPassthroughInput(inputId), "vnd.android.cursor.item/channel");
    }
}
