/* OmarchyTV Hisense VIDAA shim (v1.0).
 * Injected before compat.js in the VIDAA build (vidaa/build-tar.py). Experimental and unsupported (#179).
 * Sets OMARCHY_PLATFORM, discovers installed apps from a backend that answers /v1/apps (on a TV set up as in
 * #179 it reads /APPS/websdk/Appinfo.json; the OmarchyTV PC bridge has no such route, so the known apps are used),
 * and overrides launchApp for VIDAA. Port by Egly443 (#179).
 *
 * Modelled on tizen/tizen-shim.js. ES5. */
(function () {
  "use strict";

  window.OMARCHY_PLATFORM = "vidaa";

  // ---- brand map: Appinfo AppID substrings → OmarchyTV brand slug ----
  // These align with the brand keys used in DEFAULT_APPS so colour/icon theming is reused.
  var BRANDS = {
    netflix:    "netflix",
    youtube:    "youtube",
    prime:      "prime",
    amazon:     "prime",
    disney:     "disney",
    spotify:    "spotify",
    jellyfin:   "jellyfin",
    plex:       "plex",
    hbomax:     "hbomax",
    max:        "hbomax",
    appletv:    "appletv",
    hulu:       "hulu",
    peacock:    "peacock",
    browser:    "browser",
    settings:   "settings",
    livetv:     "tv",
    tv:         "tv"
  };

  // Known VIDAA native app IDs (HbbTV / Hisense launcher AppIDs).
  // These supplement whatever is found in Appinfo.json.
  // Format: { id, name, appId, brand, url? }
  // url is used by OMARCHY_LAUNCH for web-reachable apps; native-only apps omit it.
  var KNOWN_APPS = [
    { id: "tv",       name: "Live TV",      appId: "livetv",             brand: "tv" },
    { id: "netflix",  name: "Netflix",      appId: "netflix",            brand: "netflix" },
    { id: "youtube",  name: "YouTube",      appId: "youtube",            brand: "youtube" },
    { id: "prime",    name: "Prime Video",  appId: "primevideo",         brand: "prime" },
    { id: "disney",   name: "Disney+",      appId: "disneyplus",         brand: "disney" },
    { id: "spotify",  name: "Spotify",      appId: "spotify",            brand: "spotify" },
    { id: "browser",  name: "Web Browser",  appId: "browser",            brand: "browser",
      url: "about:blank" },
    { id: "settings", name: "VIDAA Settings", appId: "settings",         brand: "settings" }
  ];

  // ---- app list ----
  function brandOf(appId, title) {
    var s = (appId + " " + title).toLowerCase().replace(/[^a-z0-9]/g, "");
    for (var key in BRANDS) {
      if (BRANDS.hasOwnProperty(key) && s.indexOf(key) >= 0) return BRANDS[key];
    }
    return null;
  }

  // Map an Appinfo.json entry to an OmarchyTV app object.
  // Skips OmarchyTV itself to avoid a self-referential dock entry.
  function mapEntry(e) {
    if (!e || typeof e.AppID !== "string" || !e.AppID) return null;
    var appId = e.AppID;
    var title = typeof e.Title === "string" ? e.Title.replace(/[<>&"]/g, "") : appId;
    if (/omarchytv/i.test(appId)) return null;    // skip ourselves
    var brand = brandOf(appId, title) || appId.toLowerCase().replace(/[^a-z0-9]/g, "");
    var url   = typeof e.URL === "string" && e.URL && !/^about:/.test(e.URL) ? e.URL : null;
    return { id: brand, name: title, appId: appId, brand: brand, url: url || undefined };
  }

  function mergeKnown(fromBackend) {
    var seen = {}, out = [];
    // Backend entries first (real installed apps take priority)
    fromBackend.forEach(function (a) { if (a && a.id) { seen[a.id] = true; out.push(a); } });
    // Fill in KNOWN_APPS not already present
    KNOWN_APPS.forEach(function (a) { if (!seen[a.id]) out.push(a); });
    return out;
  }

  function fireApps(list) {
    if (!list || !list.length) return;
    window.OMARCHY_VIDAA_APPS = list;
    try {
      window.dispatchEvent(new CustomEvent("omarchy-vidaa-apps", { detail: list }));
    } catch (e) {}
  }

  // Fetch the installed app list from the phoenix backend.
  // Falls back to KNOWN_APPS immediately on any error.
  function discoverApps() {
    // Immediate fallback so the dock is never empty
    fireApps(KNOWN_APPS);

    var host = (function () {
      try {
        var cfg = JSON.parse(localStorage.getItem("omarchytv_cfg_2110") || "{}");
        return cfg.pcHost || "";
      } catch (e) { return ""; }
    })();
    if (!host) return;

    try {
      var xhr = new XMLHttpRequest();
      xhr.open("GET", host + "/v1/apps", true);
      xhr.timeout = 5000;
      xhr.onreadystatechange = function () {
        if (xhr.readyState !== 4) return;
        try {
          var data = JSON.parse(xhr.responseText);
          var entries = Array.isArray(data.apps) ? data.apps : [];
          var mapped = [];
          entries.forEach(function (e) {
            var a = mapEntry(e);
            if (a) mapped.push(a);
          });
          if (mapped.length) fireApps(mergeKnown(mapped));
        } catch (e2) {}
      };
      xhr.send();
    } catch (e) {}
  }

  // ---- launch override ----
  // app.js calls window.OMARCHY_LAUNCH(app) before its own launch logic.
  // Return true  = we handled it (stop).
  // Return false = fall through to app.js default (shows toast on VIDAA since
  //                neither Luna nor Tizen APIs exist — that's the honest fallback).
  window.OMARCHY_LAUNCH = function (app) {
    if (!app) return false;

    // 1. Web-app URL: navigate directly (covers any app installed via Appinfo.json)
    if (typeof app.url === "string" && app.url && !/^about:/.test(app.url)) {
      try { window.location.href = app.url; return true; } catch (e) {}
    }

    // 2. Native VIDAA apps: Hisense_CloseBrowser() returns to the VIDAA home screen.
    //    vidaa:// URI scheme is not supported (ERR_UNKNOWN_URL_SCHEME confirmed on VIDAA 9).
    //    No web API exists to directly launch ROM apps (Spotify, Netflix, etc.).
    if (typeof app.appId === "string" && app.appId) {
      var name = app.name || app.appId;
      // Show a simple DOM overlay toast (OmarchyTV's showToast is a closure, not on window)
      try {
        var t = document.createElement("div");
        t.style.cssText = "position:fixed;bottom:80px;left:50%;transform:translateX(-50%);" +
          "background:rgba(0,0,0,0.85);color:#fff;padding:14px 28px;border-radius:8px;" +
          "font:20px sans-serif;z-index:99999;pointer-events:none";
        t.textContent = "Opening " + name + " from home screen…";
        document.body.appendChild(t);
        setTimeout(function () { try { document.body.removeChild(t); } catch (e) {} }, 2000);
      } catch (e) {}
      setTimeout(function () {
        try {
          // omi_platform.sendPlatformMessage is silently ignored for non-VIDAA origins.
          // history.back() is the only working mechanism confirmed on VIDAA 9.
          if (history.length > 1) {
            history.back();
          } else {
            // No history — try going to VIDAA home via location, then back as last resort
            try { window.omi_platform.sendPlatformMessage(JSON.stringify({ type: "closeOTTPage" })); } catch (e2) {}
            try { window.Hisense_CloseBrowser(); } catch (e2) {}
          }
        } catch (e) {}
      }, 1200);
      return true;
    }

    return false;   // let app.js show the toast
  };

  // ---- VIDAA pointer-mode bridge ----
  // The VIDAA remote is a pointer (cursor + click), not a D-pad.
  // Arrow keys move the cursor; OK fires a click at cursor position (not keydown).
  // OmarchyTV's keydown handlers need a synthetic Enter when user clicks in pointer mode.
  function fireEnter() {
    try {
      window.dispatchEvent(new KeyboardEvent("keydown", {
        key: "Enter", code: "Enter", keyCode: 13, which: 13,
        bubbles: true, cancelable: true
      }));
    } catch (e) {}
  }

  // Attach directly to the saver overlay once the DOM is ready
  function hookSaverOverlay() {
    var ov = document.getElementById("saver-overlay");
    if (!ov) return;
    ["click", "mousedown", "touchstart"].forEach(function (t) {
      ov.addEventListener(t, function (e) {
        if (ov.className === "active") {
          e.stopPropagation();
          fireEnter();
        }
      }, true);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", hookSaverOverlay);
  } else {
    hookSaverOverlay();
  }

  // ---- The PC that serves this page ----
  // Loaded from the PC bridge (omarchy-tv webos-serve --tv-app, http://<pc-ip>:8765/tv/): with no PC set yet,
  // that PC is the one to talk to. Weather is not seeded: like LG and Samsung, it follows the IP location until the
  // person picks a city.
  (function () {
    try {
      var loc = window.location || {};
      if (!/^https?:$/.test(loc.protocol || "") || !loc.host || !/^\/tv(\/|$)/.test(loc.pathname || "")) return;
      var k = "omarchytv_cfg_2110";
      var c = JSON.parse(localStorage.getItem(k) || "{}") || {};
      if (c.pcHost) return;
      c.pcHost = loc.protocol + "//" + loc.host;
      localStorage.setItem(k, JSON.stringify(c));
    } catch (e) {}
  })();

  // Kick off discovery after a short delay so the page has initialised
  setTimeout(discoverApps, 1500);

})();
