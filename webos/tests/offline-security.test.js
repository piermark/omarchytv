// node --test webos/tests/offline-security.test.js — offline mode, fetchSafe, weather, XSS & hub validation.
const test = require("node:test");
const assert = require("node:assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const APP = path.join(__dirname, "../app");
const SRC = ["data.js", "lights.js", "dhh.js", "geo.js", "racing.js", "app.js"]
  .filter((f) => fs.existsSync(path.join(APP, f)))
  .map((f) => [f, fs.readFileSync(path.join(APP, f), "utf8")]);

function fakeElement() {
  const el = {
    style: { setProperty() {}, removeProperty() {} }, dataset: {}, children: [], textContent: "", value: "", className: "",
    classList: { contains: () => false, add() {}, remove() {}, toggle() {} },
    appendChild(c) { this.children.push(c); return c; },
    insertBefore(c) { this.children.push(c); return c; },
    removeChild() {}, remove() {}, attributes: {},
    setAttribute(k, v) { this.attributes[k] = String(v); },
    getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attributes, k) ? this.attributes[k] : null; },
    addEventListener() {}, removeEventListener() {}, focus() {}, blur() {},
    querySelector(sel) { const q = this._q || (this._q = {}); return q[sel] || (q[sel] = fakeElement()); },
    querySelectorAll: () => [],
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 0, height: 0 }),
    getContext: () => new Proxy({}, { get: () => () => {} }),
    play: () => Promise.resolve(), pause() {}, load() {}
  };
  let html = "";
  Object.defineProperty(el, "innerHTML", {
    get: () => html,
    set: (v) => { html = v; if (v === "") el.children = []; }
  });
  return el;
}

function boot({ cfg, fetchImpl, realTimers } = {}) {
  const byId = {};
  const listeners = {};
  const store = {};
  const fetched = [];
  const intervals = [];
  if (cfg) store.omarchytv_cfg_2110 = JSON.stringify(cfg);
  const doc = {
    getElementById: (id) => byId[id] || (byId[id] = fakeElement()),
    createElement: () => fakeElement(),
    createElementNS: () => fakeElement(),
    querySelector: () => fakeElement(),
    querySelectorAll: () => [],
    addEventListener() {}, removeEventListener() {},
    body: fakeElement(), documentElement: fakeElement(), hidden: false, title: ""
  };
  const ctx = {
    document: doc,
    navigator: { language: "en-US", userAgent: "node" },
    localStorage: { getItem: (k) => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); }, removeItem: (k) => { delete store[k]; } },
    location: { href: "file:///index.html", search: "", hash: "" },
    setTimeout: realTimers ? (fn, ms) => { const t = setTimeout(fn, ms); if (t && t.unref) t.unref(); return t; } : () => 1,
    clearTimeout: realTimers ? clearTimeout : () => {},
    setInterval: (fn, ms) => { intervals.push({ fn, ms }); return intervals.length; },
    clearInterval() {},
    requestAnimationFrame: () => 0, cancelAnimationFrame() {},
    fetch: (url, opts) => {
      fetched.push({ url, opts });
      if (fetchImpl) return fetchImpl(url, opts);
      return new Promise(() => {});
    },
    AbortController: typeof AbortController === "function" ? AbortController : undefined,
    addEventListener: (t, f) => { (listeners[t] = listeners[t] || []).push(f); },
    removeEventListener() {},
    innerWidth: 1920, innerHeight: 1080,
    console, Math, Date, JSON, Promise, Object, Array, String, Number, Error, RegExp,
    encodeURIComponent, parseInt, parseFloat, isNaN, isFinite
  };
  ctx.window = ctx;
  ctx.OMARCHY_PLATFORM = "tizen";
  vm.createContext(ctx);
  for (const [f, src] of SRC) vm.runInContext(src, ctx, { filename: f });
  return {
    ctx, store, byId, fetched, intervals,
    api: ctx.OmarchyTestAPI,
    toast: () => (byId.toast ? byId.toast.textContent : "")
  };
}

test("isLocalUrl classifies LAN/localhost vs external URLs strictly", () => {
  const { api } = boot({ cfg: { offlineMode: true } });
  const local = [
    "http://192.168.1.50:8123/api/states",
    "https://10.0.0.5:8765/v1/status",
    "http://172.16.0.1/api",
    "http://172.31.255.254:8123",
    "http://100.64.0.1:8765",
    "http://100.127.255.1/v1/status",
    "http://169.254.1.2/test",
    "http://127.0.0.1:3000",
    "http://localhost:8123",
    "http://[::1]:8123/api",
    "http://[fd00::1]:8123/api",
    "http://[fe80::1]/api",
    "http://homeassistant.local:8123",
    "http://nas.lan:8080",
    "http://tv.home.arpa/",
    "http://omarchy-pc:8765/v1/status",
    "racing_2026.json",
    "file:///index.html"
  ];
  const external = [
    "https://api.open-meteo.com/v1/forecast?latitude=44&longitude=8",
    "https://api.adsb.lol/v2/lat/44/lon/8/dist/25",
    "https://discovery.meethue.com",
    "http://8.8.8.8/",
    "http://172.15.0.1/",
    "http://172.32.0.1/",
    "http://100.63.0.1/",
    "http://100.128.0.1/",
    "http://192.168.1.999/",
    "http://homeassistant.local.evil.com/",
    "http://192.168.1.1@evil.com/",
    "//api.open-meteo.com/v1/forecast",
    "javascript:alert(1)",
    ""
  ];
  for (const u of local) assert.strictEqual(api.isLocalUrl(u), true, "expected local: " + u);
  for (const u of external) assert.strictEqual(api.isLocalUrl(u), false, "expected external: " + u);
});

test("validHaUrl and validHueIp block arbitrary strings and cleartext external hosts", () => {
  const { api } = boot({ cfg: { offlineMode: true } });
  assert.strictEqual(api.validHaUrl("http://192.168.1.50:8123"), true);
  assert.strictEqual(api.validHaUrl("http://homeassistant.local:8123/"), true);
  assert.strictEqual(api.validHaUrl("https://ha.example.com"), true);
  assert.strictEqual(api.validHaUrl("https://10.0.0.2:8123"), true);
  assert.strictEqual(api.validHaUrl("http://evil.com"), false, "cleartext http to public host rejected");
  assert.strictEqual(api.validHaUrl("http://8.8.8.8:8123"), false, "cleartext http to public IP rejected");
  assert.strictEqual(api.validHaUrl("http://user@192.168.1.50:8123"), false, "userinfo rejected");
  assert.strictEqual(api.validHaUrl("javascript:alert(1)"), false);
  assert.strictEqual(api.validHaUrl("not a url"), false);
  assert.strictEqual(api.validHaUrl("http://192.168.1.999:8123"), false);
  assert.strictEqual(api.validHaUrl("http://192.168.1.50:99999"), false);

  assert.strictEqual(api.validHueIp("192.168.1.2"), true);
  assert.strictEqual(api.validHueIp("10.0.0.4:80"), true);
  assert.strictEqual(api.validHueIp("philips-hue.local"), true);
  assert.strictEqual(api.validHueIp("http://192.168.1.2"), false, "scheme rejected for Hue IP");
  assert.strictEqual(api.validHueIp("192.168.1.2/api"), false, "path rejected");
  assert.strictEqual(api.validHueIp("evil.com"), false, "public host rejected");
  assert.strictEqual(api.validHueIp("8.8.8.8"), false, "public IP rejected");
  assert.strictEqual(api.validHueIp("192.168.1.999"), false);
});

test("fetchSafe enforces offlineMode and timeout", async () => {
  const { api, fetched } = boot({
    cfg: { offlineMode: true },
    realTimers: true,
    fetchImpl: (url) => {
      if (url.indexOf("hang") >= 0) return new Promise(() => {});
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ ok: true }) });
    }
  });
  await assert.rejects(() => api.fetchSafe("https://api.open-meteo.com/v1/forecast"), /offline_mode/);
  assert.strictEqual(fetched.length, 0, "blocked external request must never call fetch()");

  const lanRes = await api.fetchSafe("http://192.168.1.50:8123/api/states");
  assert.strictEqual(lanRes.ok, true);
  assert.strictEqual(fetched.length, 1, "LAN request allowed in offlineMode");

  await assert.rejects(() => api.fetchSafe("http://192.168.1.50:8123/hang", null, 30), /timeout/);
});

test("weather respects widgets.weather:false and offlineMode, never shows fake 9C", async () => {
  // 1. widgets.weather: false -> zero weather fetch on boot
  const wOff = boot({ cfg: { widgets: { term: true, weather: false, pc: true, ai: true, deploy: false, devmode: false, racing: false } } });
  assert.strictEqual(wOff.fetched.filter((f) => f.url.indexOf("open-meteo") >= 0).length, 0);

  // 2. offlineMode: true -> zero weather fetch, displays "—" and "offline"
  const off = boot({ cfg: { offlineMode: true } });
  assert.strictEqual(off.fetched.length, 0);
  assert.strictEqual(off.byId["wx-temp"].textContent, "—");
  assert.match(off.byId["wx-line1"].textContent, /offline/);
  assert.strictEqual(off.api.pulseCfg().offline, true);

  // 3. online, before response arrives -> shows "—" (not fake 9°), updates on real response
  let resolveWx;
  const on = boot({
    fetchImpl: (url) => {
      if (url.indexOf("open-meteo") >= 0) return new Promise((r) => { resolveWx = r; });
      return new Promise(() => {});
    }
  });
  assert.strictEqual(on.byId["wx-temp"].textContent, "—", "no fake hardcoded 9° before load");
  assert.strictEqual(on.fetched.filter((f) => f.url.indexOf("open-meteo") >= 0).length, 1);
  assert.ok(on.intervals.some((i) => i.ms === 30 * 60 * 1000), "30 min weather refresh interval registered");

  resolveWx({
    ok: true, status: 200,
    json: () => Promise.resolve({
      current: { temperature_2m: 21.4, weather_code: 1 },
      daily: { temperature_2m_min: [14.2], temperature_2m_max: [24.8] }
    })
  });
  await new Promise((r) => setImmediate(r));
  await new Promise((r) => setImmediate(r));
  assert.strictEqual(on.byId["wx-temp"].textContent, "21°");
  assert.match(on.byId["wx-line2"].textContent, /14°.*25°/);
});

test("settings modal exposes Offline mode toggle and persists it", () => {
  const { ctx, byId, store } = boot();
  ctx.OmarchyTestAPI.openAllSettingsModal();
  const rows = byId["modal-list"].children;
  const row = rows.find((r) => r.innerHTML.indexOf("Offline mode (LAN only)") >= 0);
  assert.ok(row, "Offline mode row present in All Settings");
  assert.match(row.innerHTML, />off<\/span>/);
  row.onclick();
  assert.strictEqual(ctx.__OMARCHY_CFG.offlineMode, true);
  assert.strictEqual(JSON.parse(store.omarchytv_cfg_2110).offlineMode, true);
  const updated = byId["modal-list"].children.find((r) => r.innerHTML.indexOf("Offline mode (LAN only)") >= 0);
  assert.match(updated.innerHTML, />on<\/span>/);
});

test("DOM-XSS fixed: rememberPc sanitizes and renderModalList escapes HTML payloads", () => {
  const payload = '<img src=x onerror=alert(1)>';
  const { ctx, api, byId } = boot({
    cfg: { pcRecent: [{ host: "192.168.1.50", name: payload }], offlineMode: true }
  });
  assert.strictEqual(api.sanitizePcName(payload), "img src=x onerror=alert(1)");

  // rememberPc sanitizes new entries and drops malformed host strings
  api.rememberPc('192.168.1.51" onclick="alert(1)', "evil");
  assert.ok(!ctx.__OMARCHY_CFG.pcRecent.some((p) => p.host.indexOf("onclick") >= 0));
  api.rememberPc("192.168.1.52", "<script>alert(1)</script>my-pc");
  assert.strictEqual(ctx.__OMARCHY_CFG.pcRecent[0].name, "scriptalert(1)/scriptmy-pc");

  // renderModalList escapes even pre-existing poisoned modal labels
  ctx.__OMARCHY_STATE.modalItems = [{ label: "Connect to 192.168.1.50 · " + payload, right: "<b>OK</b>" }];
  api.openLightsModal();
  // Inject a direct modal render via openModal-compatible path: WS4 pair modal reads pcRecent
  ctx.__OMARCHY_CFG.pcRecent = [{ host: "192.168.1.50", name: payload }];
  ctx.__OMARCHY_STATE.ws = 3;
  ctx.__OMARCHY_STATE.zone = "ws4";
  ctx.__OMARCHY_STATE.ws4Idx = 0;
  // Also verify modal rows rendered by lights modal escape injected config strings
  ctx.__OMARCHY_CFG.lightsHub = "ha";
  ctx.__OMARCHY_CFG.haEntity = '<img src=x onerror=alert(1)>';
  api.openLightsModal();
  const joined = byId["modal-list"].children.map((c) => c.innerHTML).join("\n");
  assert.ok(!joined.includes("<img"), "must not contain unescaped <img tag: " + joined);
  assert.ok(joined.includes("&lt;img"), "HTML metacharacters must be escaped");
});

test("openLightsModal rejects invalid haUrl and hueIp instead of saving them", () => {
  const { ctx, api, byId, toast } = boot({ cfg: { lightsHub: "ha", offlineMode: true } });
  api.openLightsModal();
  byId["modal-input"].value = "http://evil.example.com";
  const haRow = byId["modal-list"].children.find((r) => r.innerHTML.indexOf("Home Assistant URL") >= 0);
  haRow.onclick();
  assert.ok(!ctx.__OMARCHY_CFG.haUrl, "cleartext external haUrl must not be saved");
  assert.match(toast(), /Home Assistant URL/);

  byId["modal-input"].value = "http://192.168.1.50:8123/";
  haRow.onclick();
  assert.strictEqual(ctx.__OMARCHY_CFG.haUrl, "http://192.168.1.50:8123");

  ctx.__OMARCHY_CFG.lightsHub = "hue";
  api.openLightsModal();
  byId["modal-input"].value = "evil.com";
  const hueRow = byId["modal-list"].children.find((r) => r.innerHTML.indexOf("Hue Bridge IP") >= 0);
  hueRow.onclick();
  assert.ok(!ctx.__OMARCHY_CFG.hueIp, "external Hue host must not be saved");
  assert.match(toast(), /Invalid Hue Bridge/);

  byId["modal-input"].value = "192.168.1.40";
  hueRow.onclick();
  assert.strictEqual(ctx.__OMARCHY_CFG.hueIp, "192.168.1.40");
});

test("offlineMode blocks YouTube embed", () => {
  const { ctx, api, byId, toast } = boot({ cfg: { offlineMode: true } });
  api.openEmbed("dQw4w9WgXcQ");
  assert.strictEqual(ctx.__OMARCHY_STATE.embedOpen, undefined);
  assert.ok(!byId["yt-embed"] || !byId["yt-embed"].innerHTML.includes("youtube-nocookie"));
  assert.match(toast(), /Offline mode/);
});
