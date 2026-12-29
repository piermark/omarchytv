// node --test webos/tests/voice-collect.test.js — webOS reports the first partial result as
// final, so a voice prompt must be collected across results instead of read once.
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

// A recognizer shaped like the one on webOS: every result arrives flagged final, and the
// results array grows while the user keeps talking.
function FakeSR() {
  this.interimResults = false;
  this.maxAlternatives = 1;
  this.lang = "";
  this.start = () => {};
  FakeSR.last = this;
}

function boot() {
  const byId = {};
  const timers = [];
  const store = {};
  let nextTimer = 1;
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
    console, setTimeout: (fn, ms) => { const t = { id: nextTimer++, fn, ms }; timers.push(t); return t.id; },
    clearTimeout: (id) => { const i = timers.findIndex((t) => t.id === id); if (i >= 0) timers.splice(i, 1); },
    setInterval: () => 1, clearInterval() {},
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
    SpeechRecognition: FakeSR,
    PalmServiceBridge: function () { this.call = () => {}; },
    addEventListener() {}, removeEventListener() {}, dispatchEvent() {}
  };
  ctx.window = ctx;
  ctx.self = ctx;
  vm.createContext(ctx);
  for (const [name, code] of SRC) vm.runInContext(code, ctx, { filename: name });
  return { ctx, timers, flush: () => { const batch = timers.splice(0, timers.length); for (const t of batch) t.fn(); } };
}

// ev.results the way the browser builds it: a list of results, each with alternatives.
function results(...texts) {
  const out = texts.map((t) => Object.assign([{ transcript: t, confidence: 0.9 }], { isFinal: true }));
  out.item = (i) => out[i];
  return out;
}

test("listen() collects the growing transcript instead of answering with the first partial", () => {
  const { ctx, flush } = boot();
  const said = [];
  assert.strictEqual(ctx.OmarchyTestAPI.listen((t) => said.push(t)), true);
  const r = FakeSR.last;
  assert.strictEqual(r.interimResults, true, "interim results must stay on: webOS flags the first one final");
  r.onresult({ results: results("Die Free") });
  r.onresult({ results: results("Die Free", "wann sind Ferien") });
  assert.deepStrictEqual(said, [], "no answer while the recognizer is still collecting");
  flush();
  assert.deepStrictEqual(said, ["Die Free wann sind Ferien"]);
});

test("listen() answers once on end and stays silent when nothing was heard", () => {
  const { ctx, flush } = boot();
  const said = [];
  ctx.OmarchyTestAPI.listen((t) => said.push(t));
  let r = FakeSR.last;
  r.onresult({ results: results("Wie viel freier RAM") });
  r.onend();
  flush();
  assert.deepStrictEqual(said, ["Wie viel freier RAM"]);
  ctx.OmarchyTestAPI.listen((t) => said.push(t));
  r = FakeSR.last;
  r.onerror();
  flush();
  assert.strictEqual(said.length, 1, "an error with no text must not answer");
});

test("officeListen() collects across results and reports an empty run as an error", () => {
  const { ctx, flush } = boot();
  const calls = [];
  ctx.OmarchyTestAPI.officeListen((err, text) => calls.push([err, text]));
  let r = FakeSR.last;
  assert.strictEqual(r.maxAlternatives, 1);
  r.onresult({ results: results("Termin") });
  r.onresult({ results: results("Termin", "Montag neun Uhr") });
  flush();
  assert.deepStrictEqual(calls, [[null, "Termin Montag neun Uhr"]]);
  ctx.OmarchyTestAPI.officeListen((err, text) => calls.push([err, text]));
  FakeSR.last.onend();
  flush();
  assert.deepStrictEqual(calls[1], ["error", ""]);
});
