/* OmarchyTV (webOS / Tizen) · hooks for other "browser on a TV" platforms, v2.14 (issue #66, Vestel/Novatek
 * report by ekollof1). A platform script loaded before app.js may set:
 *   window.OMARCHY_LAUNCH(app)        open an app tile its own way (return false to fall back to webOS/Tizen)
 *   window.OMARCHY_PREFERS_24H        true/false: what Clock "auto" means when the browser language misleads
 *   window.OMARCHY_FIT_SCREEN         true: size the stage from screen / devicePixelRatio (for browsers whose
 *                                     innerWidth ignores the real viewport)
 *   window.OMARCHY_DEFAULTS           plain object of DEFAULT_CFG overrides applied before localStorage loads
 * None is set on webOS or Tizen, so nothing changes there. Pure functions, tested by webos/tests/hooks.test.js. */
(function (root) {
  "use strict";

  /** Clock: "24", "12", or "auto" (24 h unless English, or the platform's own preference when it gives one). */
  function clock24(format, lang, prefers24) {
    if (format === "24") return true;
    if (format === "12") return false;
    if (prefers24 === true || prefers24 === false) return prefers24;
    return lang !== "en";
  }

  /** Scale of the 1920×1080 stage. With fitScreen, the smaller of the window and screen / devicePixelRatio. */
  function stageScale(innerW, innerH, fitScreen, screenW, screenH, dpr) {
    var w = innerW, h = innerH;
    if (fitScreen && screenW > 0 && screenH > 0) {
      var d = dpr > 0 ? dpr : 1;
      w = Math.min(w, screenW / d);
      h = Math.min(h, screenH / d);
    }
    var s = Math.min(w / 1920, h / 1080);
    return s > 0 && isFinite(s) ? s : 1;
  }

  /** Minutes since midnight for "HH:MM", or fallback when malformed. Mirrors Android NightDim.minutes. */
  function nightDimMinutes(hhmm, fallback) {
    if (typeof hhmm !== "string") return fallback;
    var p = hhmm.replace(/^\s+|\s+$/g, "").split(":");
    if (p.length !== 2 || !/^\d{1,2}$/.test(p[0]) || !/^\d{1,2}$/.test(p[1])) return fallback;
    var h = parseInt(p[0], 10), m = parseInt(p[1], 10);
    if (h < 0 || h > 23 || m < 0 || m > 59) return fallback;
    return h * 60 + m;
  }

  /** True when minute-of-day now is inside [from, to); a window may cross midnight. Equal ends = never. */
  function nightDimInWindow(now, from, to) {
    if (from === to) return false;
    if (from < to) return now >= from && now < to;
    return now >= from || now < to;
  }

  /** True when opt-in Night Dim should dim Home at the given Date (or minute-of-day number). */
  function nightDimActive(enabled, from, to, now) {
    if (!enabled) return false;
    var mins = typeof now === "number" ? now
      : (now && typeof now.getHours === "function" ? now.getHours() * 60 + now.getMinutes() : -1);
    if (mins < 0 || mins >= 1440 || isNaN(mins)) return false;
    return nightDimInWindow(mins, nightDimMinutes(from, 22 * 60), nightDimMinutes(to, 7 * 60));
  }

  var api = {
    clock24: clock24,
    stageScale: stageScale,
    nightDimMinutes: nightDimMinutes,
    nightDimInWindow: nightDimInWindow,
    nightDimActive: nightDimActive
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.OmarchyHooks = api;
})(typeof window !== "undefined" ? window : this);
