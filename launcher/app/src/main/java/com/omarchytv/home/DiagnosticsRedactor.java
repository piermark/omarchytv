package com.omarchytv.home;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.Collection;
import java.util.Iterator;
import java.util.Locale;
import java.util.regex.Pattern;

/**
 * Redacts personal and network identifiers (IPs, MACs, hostnames, usernames, emails) from a diagnostics bundle
 * before it is sent to a paired PC over omarchy-link.
 */
final class DiagnosticsRedactor {
    private static final Pattern EMAIL = Pattern.compile("[A-Za-z0-9._%+\\-]+@[A-Za-z0-9.\\-]+\\.[A-Za-z]{2,}");
    private static final Pattern USER_AT_HOST = Pattern.compile("\\b[A-Za-z0-9._\\-]+@[A-Za-z0-9.\\-]+\\b");
    private static final Pattern MAC = Pattern.compile("\\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\\b");
    private static final Pattern IPV4 = Pattern.compile("\\b(?:\\d{1,3}\\.){3}\\d{1,3}(?::\\d{1,5})?\\b");
    private static final Pattern IPV6 = Pattern.compile(
            "(?i)\\b(?:[0-9a-f]{1,4}:){2,7}[0-9a-f]{0,4}(?:%[A-Za-z0-9._\\-]+)?\\b|(?:^|(?<=\\s))::(?:1|[0-9a-f]{1,4}(?::[0-9a-f]{1,4})*)\\b");
    private static final Pattern HOME_UNIX = Pattern.compile("(/home/|/Users/)[^/\\s\"',;]+");
    private static final Pattern HOME_WIN = Pattern.compile("(?i)([A-Z]:\\\\Users\\\\)[^\\\\\\s\"',;]+");
    private static final Pattern HOST_SUFFIX = Pattern.compile(
            "(?i)\\b[A-Za-z0-9][A-Za-z0-9\\-]*(?:\\.[A-Za-z0-9\\-]+)*\\.(?:local|lan|home|internal|corp|ts\\.net|localdomain|arpa)\\b");
    private static final Pattern KV_SECRET = Pattern.compile(
            "(?i)\\b(host|hostname|user|username|pc|ssid)=([^\\s,;\"']+)");

    private DiagnosticsRedactor() {
    }

    /** Strips IPs, MACs, emails, home paths, local hostnames and user@host tokens from a free-text string. */
    static String redactString(String input) {
        if (input == null || input.isEmpty()) return input == null ? "" : "";
        String s = input;
        s = EMAIL.matcher(s).replaceAll("<email>");
        s = USER_AT_HOST.matcher(s).replaceAll("<user>@<host>");
        s = MAC.matcher(s).replaceAll("<mac>");
        s = IPV4.matcher(s).replaceAll("<ip>");
        s = IPV6.matcher(s).replaceAll("<ip>");
        s = HOME_UNIX.matcher(s).replaceAll("$1<user>");
        s = HOME_WIN.matcher(s).replaceAll("$1<user>");
        s = HOST_SUFFIX.matcher(s).replaceAll("<host>");
        s = KV_SECRET.matcher(s).replaceAll("$1=<redacted>");
        return s;
    }

    /** Redacts a diagnostics JSON object recursively, also stripping any known local usernames/hostnames. */
    static JSONObject redact(JSONObject raw, Collection<String> knownNames) {
        if (raw == null) return new JSONObject();
        try {
            return redactObject(raw, knownNames, "");
        } catch (JSONException e) {
            return new JSONObject();
        }
    }

    private static JSONObject redactObject(JSONObject src, Collection<String> knownNames, String parentKey) throws JSONException {
        JSONObject out = new JSONObject();
        for (Iterator<String> it = src.keys(); it.hasNext(); ) {
            String k = it.next();
            Object v = src.get(k);
            String kl = k.toLowerCase(Locale.ROOT);
            if ("network".equals(parentKey) && ("lan".equals(kl) || "tailnet".equals(kl))) {
                out.put(k, v == JSONObject.NULL ? JSONObject.NULL : "<ip>");
                continue;
            }
            if ("hostname".equals(kl) || "host".equals(kl) || "username".equals(kl) || "user".equals(kl)
                    || "email".equals(kl) || "mac".equals(kl)) {
                out.put(k, v == JSONObject.NULL ? JSONObject.NULL : "<redacted>");
                continue;
            }
            out.put(k, redactValue(v, knownNames, kl));
        }
        return out;
    }

    private static JSONArray redactArray(JSONArray src, Collection<String> knownNames) throws JSONException {
        JSONArray out = new JSONArray();
        for (int i = 0; i < src.length(); i++) {
            out.put(redactValue(src.get(i), knownNames, ""));
        }
        return out;
    }

    private static Object redactValue(Object v, Collection<String> knownNames, String key) throws JSONException {
        if (v == null || v == JSONObject.NULL) return JSONObject.NULL;
        if (v instanceof JSONObject) return redactObject((JSONObject) v, knownNames, key);
        if (v instanceof JSONArray) return redactArray((JSONArray) v, knownNames);
        if (v instanceof String) {
            String s = (String) v;
            if (knownNames != null) {
                for (String name : knownNames) {
                    if (name == null) continue;
                    String trimmed = name.trim();
                    if (trimmed.length() < 3) continue;
                    s = Pattern.compile("(?i)\\b" + Pattern.quote(trimmed) + "\\b").matcher(s).replaceAll("<redacted>");
                }
            }
            return redactString(s);
        }
        return v;
    }
}
