// node --test webos/tests/tv-tile-input.test.js — #204 TV tile input target (default Live TV, opt-in HDMI 1-4).
const test = require("node:test");
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const APP = path.join(__dirname, "../app");
const SRC = ["data.js", "theme.js", "homeprofile.js", "tui.js", "racing.js", "app.js"]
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

function boot(cfg) {
  const byId = {};
  const listeners = {};
  const store = {};
  const launched = [];
  if (cfg) store.omarchytv_cfg_2110 = JSON.stringify(cfg);
  const doc = {
    getElementById: (id) => byId[id] || (byId[id] = fakeElement()),
    createElement: () => fakeElement(),
    createElementNS: () => fakeElement(),
    querySelector: () => fakeElement(),
    querySelectorAll: () => [],
    addEventListener(type, fn) { (listeners[type] = listeners[type] || []).push(fn); }, removeEventListener() {},
    body: fakeElement(), documentElement: fakeElement(), hidden: false, title: ""
  };
  const ctx = {
    console, setTimeout: (() => { let n = 1; return () => n++; })(), clearTimeout() {}, setInterval: () => 1, clearInterval() {},
    requestAnimationFrame: () => 0, cancelAnimationFrame() {}, fetch: () => new Promise(() => {}),
    Date, Math, JSON, Object, Array, String, Number, Boolean, RegExp, Error, Promise, parseInt, parseFloat, isNaN, encodeURIComponent,
    document: doc,
    navigator: { userAgent: "webOS", language: "en" },
    location: { href: "http://localhost/", search: "", hash: "" },
    localStorage: {
      getItem: (k) => (Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null),
      setItem: (k, v) => { store[k] = String(v); },
      removeItem: (k) => { delete store[k]; }
    },
    PalmServiceBridge: function () {
      this.call = (uri, params) => { if (uri.indexOf("applicationManager/launch") >= 0) launched.push({ uri, params: JSON.parse(params) }); };
    },
    addEventListener(type, fn) { (listeners[type] = listeners[type] || []).push(fn); },
    removeEventListener() {},
    dispatchEvent() {}
  };
  ctx.window = ctx;
  ctx.self = ctx;
  vm.createContext(ctx);
  for (const [name, code] of SRC) vm.runInContext(code, ctx, { filename: name });
  const key = (k) => {
    const e = { key: k, keyCode: k === "Enter" ? 13 : 0, repeat: false, preventDefault() {}, stopPropagation() {} };
    for (const fn of listeners.keydown || []) fn(e);
    for (const fn of listeners.keyup || []) fn(e);
  };
  return { ctx, key, launched, store };
}

test("default TV tile launches Live TV unchanged", () => {
  const { key, launched } = boot();
  key("Enter");
  assert.strictEqual(launched.length, 1);
  assert.strictEqual(launched[0].params.id, "com.webos.app.livetv");
});

test("tvInput=hdmi3 makes the TV tile launch HDMI 3", () => {
  const { key, launched } = boot({ tvInput: "hdmi3" });
  key("Enter");
  assert.strictEqual(launched.length, 1);
  assert.strictEqual(launched[0].params.id, "com.webos.app.hdmi3");
});

test("unknown tvInput falls back safely to Live TV", () => {
  const { key, launched } = boot({ tvInput: "nonexistent" });
  key("Enter");
  assert.strictEqual(launched.length, 1);
  assert.strictEqual(launched[0].params.id, "com.webos.app.livetv");
});

test("TV tile opens setting cycles Live TV -> HDMI 1..4 -> Live TV and persists", () => {
  const { ctx, key, store } = boot();
  const st = ctx.__OMARCHY_STATE;
  const cfg = ctx.__OMARCHY_CFG;
  ctx.OmarchyTestAPI.openAllSettingsModal();
  const rowIdx = st.modalItems.findIndex((it) => it.label === "TV tile opens");
  assert.ok(rowIdx >= 0, "TV tile opens row found");
  assert.strictEqual(st.modalItems[rowIdx].right, "Live TV");
  st.modalItems[rowIdx].act();
  assert.strictEqual(cfg.tvInput, "hdmi1");
  st.modalItems[rowIdx].act();
  assert.strictEqual(cfg.tvInput, "hdmi2");
  st.modalItems[rowIdx].act();
  assert.strictEqual(cfg.tvInput, "hdmi3");
  assert.strictEqual(JSON.parse(store.omarchytv_cfg_2110).tvInput, "hdmi3");
  st.modalItems[rowIdx].act();
  assert.strictEqual(cfg.tvInput, "hdmi4");
  st.modalItems[rowIdx].act();
  assert.strictEqual(cfg.tvInput, "");
});
