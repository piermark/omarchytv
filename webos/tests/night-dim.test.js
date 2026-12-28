// node --test webos/tests/night-dim.test.js — Night Dim (22:00-07:00) UI/settings and window.OMARCHY_DEFAULTS hook.
const test = require("node:test");
const assert = require("assert");
const fs = require("fs");
const vm = require("vm");
const path = require("path");

const APP_DIR = path.join(__dirname, "../app");
const SRC = ["hooks.js", "lang.js", "i18n.js", "data.js", "app.js"].map((f) => [f, fs.readFileSync(path.join(APP_DIR, f), "utf8")]);

function makeEl(id) {
  const attrs = {}, children = [];
  const el = {
    id, tagName: id === "modal-input" ? "INPUT" : "DIV",
    style: { setProperty() {} }, className: "", textContent: "", value: "", placeholder: "",
    children,
    classList: {
      add(...c) { el.className = [...new Set(el.className.split(/\s+/).filter(Boolean).concat(c))].join(" "); },
      remove(...c) { el.className = el.className.split(/\s+/).filter((x) => x && !c.includes(x)).join(" "); },
      toggle(c, on) { if (on) this.add(c); else this.remove(c); },
      contains(c) { return el.className.split(/\s+/).includes(c); }
    },
    setAttribute(k, v) { attrs[k] = String(v); },
    getAttribute(k) { return k in attrs ? attrs[k] : null; },
    appendChild(c) { c.parentNode = el; children.push(c); return c; },
    addEventListener() {}, removeEventListener() {},
    querySelector() { return null; }, querySelectorAll() { return []; },
    focus() {}, blur() {}, scrollIntoView() {}
  };
  let html = "";
  Object.defineProperty(el, "innerHTML", {
    get: () => html,
    set: (v) => { html = String(v); if (v === "") children.length = 0; }
  });
  return el;
}

function boot({ cfg, defaults, tizen } = {}) {
  const byId = {}, store = {};
  if (cfg) store.omarchytv_cfg_2110 = JSON.stringify(cfg);
  const el = (id) => byId[id] || (byId[id] = makeEl(id));
  const listeners = {};
  const doc = {
    documentElement: makeEl("html"),
    body: makeEl("body"),
    hidden: false,
    getElementById: el,
    createElement: (tag) => Object.assign(makeEl(""), { tagName: tag.toUpperCase() }),
    querySelectorAll: () => [],
    addEventListener: (t, f) => { (listeners[t] = listeners[t] || []).push(f); },
    removeEventListener() {}
  };
  const ctx = {
    document: doc,
    navigator: { language: "en-US", onLine: true },
    location: { pathname: "/index.html" },
    localStorage: {
      getItem: (k) => (k in store ? store[k] : null),
      setItem: (k, v) => { store[k] = String(v); },
      removeItem: (k) => { delete store[k]; }
    },
    setTimeout: () => 1, clearTimeout() {}, setInterval: () => 0, clearInterval() {},
    requestAnimationFrame: () => 0, cancelAnimationFrame() {},
    fetch: () => new Promise(() => {}),
    addEventListener: (t, f) => { (listeners[t] = listeners[t] || []).push(f); },
    removeEventListener() {},
    innerWidth: 1920, innerHeight: 1080,
    console, Math, Date, JSON, Promise, Object, Array, String, Number, Error, RegExp, encodeURIComponent, parseInt, parseFloat, isNaN
  };
  ctx.window = ctx;
  if (tizen) { ctx.tizen = tizen; ctx.OMARCHY_PLATFORM = "tizen"; }
  if (defaults !== undefined) ctx.OMARCHY_DEFAULTS = defaults;
  vm.createContext(ctx);
  for (const [f, src] of SRC) vm.runInContext(src, ctx, { filename: f });
  return {
    ctx, store, byId,
    press: (key) => ["keydown", "keyup"].forEach((t) => (listeners[t] || []).forEach((f) => f({
      type: t, key, keyCode: key === "Enter" ? 13 : 0, preventDefault() {}, stopPropagation() {}
    })))
  };
}

test("Night Dim is off by default and dims Home only inside the 22:00-07:00 window when enabled", () => {
  const t = boot({ tizen: { application: { launch() {} } } });
  assert.strictEqual(t.ctx.__OMARCHY_CFG.nightDim, false);
  assert.strictEqual(t.ctx.__OMARCHY_CFG.nightDimFrom, "22:00");
  assert.strictEqual(t.ctx.__OMARCHY_CFG.nightDimTo, "07:00");

  t.ctx.OmarchyTestAPI.applyNightDim(23 * 60);
  assert.strictEqual(t.byId["night-dim"].className, "", "disabled never activates overlay");

  t.ctx.__OMARCHY_CFG.nightDim = true;
  t.ctx.OmarchyTestAPI.applyNightDim(21 * 60 + 59);
  assert.strictEqual(t.byId["night-dim"].className, "", "21:59 stays undimmed");
  t.ctx.OmarchyTestAPI.applyNightDim(22 * 60);
  assert.strictEqual(t.byId["night-dim"].className, "active", "22:00 activates overlay");
  t.ctx.OmarchyTestAPI.applyNightDim(2 * 60 + 30);
  assert.strictEqual(t.byId["night-dim"].className, "active", "02:30 stays active across midnight");
  t.ctx.OmarchyTestAPI.applyNightDim(7 * 60);
  assert.strictEqual(t.byId["night-dim"].className, "", "07:00 deactivates overlay");
});

test("All settings includes localized Night Dim toggle that persists and keeps modal focus", () => {
  for (const [lang, expected] of [["en", "Night dim (22:00-07:00)"], ["de", "Nachtabdunkelung (22:00-07:00)"]]) {
    const t = boot({ cfg: { lang } });
    t.ctx.OmarchyTestAPI.openAllSettingsModal();
    const items = t.ctx.__OMARCHY_STATE.modalItems;
    const idx = items.findIndex((it) => it.label === expected);
    assert.ok(idx >= 0, lang + " settings row present: " + expected);
    assert.strictEqual(items[idx].right, "off");

    t.ctx.__OMARCHY_STATE.modalIdx = idx;
    items[idx].act();
    assert.strictEqual(t.ctx.__OMARCHY_CFG.nightDim, true);
    assert.strictEqual(JSON.parse(t.store.omarchytv_cfg_2110).nightDim, true);
    assert.strictEqual(t.ctx.__OMARCHY_STATE.modalIdx, idx, "toggle keeps cursor on Night Dim row");
    assert.strictEqual(t.ctx.__OMARCHY_STATE.modalItems[idx].right, "on");
  }
});

test("window.OMARCHY_DEFAULTS overrides DEFAULT_CFG before localStorage without overriding saved user prefs", () => {
  // 1. Fresh install picks up OMARCHY_DEFAULTS and shallow-merges widgets
  const fresh = boot({
    defaults: {
      bootScreen: "off",
      bootSound: false,
      nightDim: true,
      nightDimFrom: "21:30",
      nightDimTo: "06:30",
      pluginGrokbot: false,
      widgets: { pc: false, ai: false }
    }
  });
  assert.strictEqual(fresh.ctx.__OMARCHY_CFG.bootScreen, "off");
  assert.strictEqual(fresh.ctx.__OMARCHY_CFG.bootSound, false);
  assert.strictEqual(fresh.ctx.__OMARCHY_CFG.nightDim, true);
  assert.strictEqual(fresh.ctx.__OMARCHY_CFG.nightDimFrom, "21:30");
  assert.strictEqual(fresh.ctx.__OMARCHY_CFG.pluginGrokbot, false);
  assert.strictEqual(fresh.ctx.__OMARCHY_CFG.widgets.pc, false);
  assert.strictEqual(fresh.ctx.__OMARCHY_CFG.widgets.ai, false);
  assert.strictEqual(fresh.ctx.__OMARCHY_CFG.widgets.term, true, "unspecified widget defaults preserved");
  assert.strictEqual(fresh.ctx.__OMARCHY_CFG.widgets.weather, true);

  // 2. Saved localStorage always wins over OMARCHY_DEFAULTS
  const saved = boot({
    defaults: {
      bootScreen: "off",
      nightDim: true,
      widgets: { pc: false, ai: false }
    },
    cfg: {
      bootScreen: "wake",
      nightDim: false,
      widgets: { pc: true }
    }
  });
  assert.strictEqual(saved.ctx.__OMARCHY_CFG.bootScreen, "wake", "saved top-level pref wins");
  assert.strictEqual(saved.ctx.__OMARCHY_CFG.nightDim, false, "saved boolean false wins over default true");
  assert.strictEqual(saved.ctx.__OMARCHY_CFG.widgets.pc, true, "saved widget pref wins");
  assert.strictEqual(saved.ctx.__OMARCHY_CFG.widgets.ai, false, "unsaved widget inherits OMARCHY_DEFAULTS");
  assert.strictEqual(saved.ctx.__OMARCHY_CFG.widgets.term, true, "unsaved widget falls back to DEFAULT_CFG");

  // 3. Invalid OMARCHY_DEFAULTS values are ignored safely
  for (const bad of [null, "nope", 42, ["a"]]) {
    const t = boot({ defaults: bad });
    assert.strictEqual(t.ctx.__OMARCHY_CFG.nightDim, false);
    assert.strictEqual(t.ctx.__OMARCHY_CFG.bootScreen, "boot");
  }
});
