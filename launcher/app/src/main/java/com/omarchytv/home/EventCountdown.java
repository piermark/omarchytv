package com.omarchytv.home;

import java.text.ParseException;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Custom event countdown (birthday, F1, rocket launch, build end), reusing {@link NewYearActivity} and
 * {@link NewYearView}. Creatable by voice/text via {@link CompanionChatActivity} or from Settings.
 */
final class EventCountdown {
    static final long MAX_MS = 365L * 86_400_000L;

    static final class Request {
        final String title;
        final long inMs;

        Request(String title, long inMs) {
            this.title = title;
            this.inMs = inMs;
        }
    }

    private static final Pattern PREFIX = Pattern.compile(
            "^\\s*(?:hey\\s+|ok\\s+|ehi\\s+)?(?:start\\s+|set\\s+|avvia\\s+|imposta\\s+)?"
                    + "(?:a\\s+|un\\s+)?"
                    + "(?:countdown|conto\\s+alla\\s+rovescia|timer)\\s+(.+?)\\s*[.!?]*\\s*$",
            Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);

    private static final Pattern ISO_DT = Pattern.compile(
            "(\\d{4}-\\d{2}-\\d{2})(?:[T\\s]+(\\d{2}:\\d{2}(?::\\d{2})?))?");

    private static final Pattern DUR_TOKEN = Pattern.compile(
            "(\\d+)\\s*(d|days?|giorn[oi]|tage?n?|h|hr|hrs|hours?|or[ae]|stunden?|m|min|mins|minutes?|minut[oi]|s|sec|secs|seconds?|second[oi])\\b",
            Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);

    private EventCountdown() {
    }

    /** Parses a voice/text countdown command, or returns null when the text is not a countdown request. */
    static Request parse(String text, long nowMs) {
        if (text == null) return null;
        Matcher pm = PREFIX.matcher(text);
        if (!pm.matches()) return null;
        String rest = pm.group(1).trim();
        if (rest.isEmpty()) return null;

        // 1. Explicit date / datetime (YYYY-MM-DD [HH:MM])
        Matcher dm = ISO_DT.matcher(rest);
        if (dm.find()) {
            long target = parseIso(dm.group(1), dm.group(2));
            long delta = target - nowMs;
            if (target > 0 && delta > 0 && delta <= MAX_MS) {
                String title = cleanTitle((rest.substring(0, dm.start()) + " " + rest.substring(dm.end())).trim());
                return new Request(title, delta);
            }
        }

        // 2. Relative duration tokens (e.g. "5m", "1h 30m", "90 seconds", "2 ore")
        Matcher tm = DUR_TOKEN.matcher(rest);
        long totalMs = 0;
        StringBuffer stripped = new StringBuffer();
        boolean matched = false;
        while (tm.find()) {
            matched = true;
            long n = Long.parseLong(tm.group(1));
            String u = tm.group(2).toLowerCase(Locale.ROOT);
            if (u.startsWith("d") || u.startsWith("g") || u.startsWith("t")) totalMs += n * 86_400_000L;
            else if (u.startsWith("h") || u.startsWith("o") || u.startsWith("st")) totalMs += n * 3_600_000L;
            else if (u.startsWith("m")) totalMs += n * 60_000L;
            else totalMs += n * 1_000L;
            tm.appendReplacement(stripped, " ");
        }
        tm.appendTail(stripped);
        if (!matched || totalMs <= 0 || totalMs > MAX_MS) return null;
        return new Request(cleanTitle(stripped.toString()), totalMs);
    }

    /** Parses a standalone duration ("5m", "1h 30m", "90s") or ISO date ("2027-01-01 00:00") for the Settings dialog. */
    static long parseDurationOrDate(String raw, long nowMs) {
        if (raw == null || raw.trim().isEmpty()) return -1;
        Request r = parse("countdown " + raw.trim(), nowMs);
        return r != null ? r.inMs : -1;
    }

    /** Formats remaining seconds for the countdown ring: MM:SS (<1h), HH:MM:SS (<24h), or Xd HH:MM (>=24h). */
    static String formatRemaining(int sec) {
        if (sec < 0) sec = 0;
        if (sec < 3600) return String.format(Locale.ROOT, "%02d:%02d", sec / 60, sec % 60);
        if (sec < 86400) return String.format(Locale.ROOT, "%02d:%02d:%02d", sec / 3600, (sec % 3600) / 60, sec % 60);
        int days = sec / 86400;
        int hours = (sec % 86400) / 3600;
        int mins = (sec % 3600) / 60;
        return String.format(Locale.ROOT, "%dd %02d:%02d", days, hours, mins);
    }

    private static long parseIso(String date, String time) {
        String spec = time == null ? date + " 00:00:00" : (time.length() == 5 ? date + " " + time + ":00" : date + " " + time);
        try {
            SimpleDateFormat fmt = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.ROOT);
            fmt.setLenient(false);
            Date d = fmt.parse(spec);
            return d != null ? d.getTime() : -1;
        } catch (ParseException e) {
            return -1;
        }
    }

    private static String cleanTitle(String s) {
        String t = s.replaceAll("\\s+", " ").trim();
        t = t.replaceAll("(?i)^(?:to|for|until|in|per|a|al|alla|fino\\s+a|fra|tra|für|bis|zu)\\s+", "").trim();
        t = t.replaceAll("(?i)\\s+(?:to|for|until|per|a|fino\\s+a|fra|tra|in)$", "").trim();
        if (t.length() > 40) t = t.substring(0, 40).trim();
        return t.isEmpty() ? "Countdown" : t;
    }

    /** Opens a simple TV dialog to start a custom event countdown. */
    static void showDialog(android.app.Activity act) {
        android.widget.LinearLayout box = new android.widget.LinearLayout(act);
        box.setOrientation(android.widget.LinearLayout.VERTICAL);
        int pad = Math.round(18 * act.getResources().getDisplayMetrics().density);
        box.setPadding(pad, pad, pad, pad);
        android.widget.EditText title = new android.widget.EditText(act);
        title.setHint(R.string.countdown_title_hint);
        title.setSingleLine(true);
        android.widget.EditText when = new android.widget.EditText(act);
        when.setHint(R.string.countdown_when_hint);
        when.setSingleLine(true);
        box.addView(title);
        box.addView(when);
        android.app.AlertDialog dlg = new android.app.AlertDialog.Builder(act)
                .setTitle(R.string.countdown_row)
                .setView(box)
                .setPositiveButton(android.R.string.ok, (di, w) -> {
                    long inMs = parseDurationOrDate(when.getText().toString(), System.currentTimeMillis());
                    if (inMs <= 0) {
                        android.widget.Toast.makeText(act, R.string.countdown_bad_time, android.widget.Toast.LENGTH_SHORT).show();
                        return;
                    }
                    String t = title.getText().toString().trim();
                    act.startActivity(NewYearActivity.eventIntent(act, t.isEmpty() ? "Countdown" : t, inMs));
                })
                .setNegativeButton(android.R.string.cancel, null)
                .create();
        DialogInput.wire(when, dlg);
        dlg.show();
    }
}
