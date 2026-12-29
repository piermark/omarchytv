// node --test webos/tests/ha-standalone.test.js — Tizen standalone HA HomeGrid, webhook actions, Test hub, and light entity filtering.
const test = require("node:test");
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const APP = path.join(__dirname, "../app");
const SRC = ["data.js", "lights.js", "homegrid.js", "app.js"]
  .map((f) => [f, fs.readFileSync(path.join(APP, f), "utf8")]);

function fakeElement(tag) {
  const el = {
    tag: tag || "div",
    style: { setProperty() {}, removeProperty() {} }, dataset: {}, children: [], _text: "", value: "", className: "",
    classList: { contains: () => false, add() {}, remove() {}, toggle() {} },
    appendChild(c) { c.parentNode = this; this.children.push(c); return c; },
    insertBefore(c) { c.parentNode = this; this.children.push(c); return c; },
    removeChild(c) { const idx = this.children.indexOf(c); if (idx >= 0) this.children.splice(idx, 1); c.parentNode = null; },
    remove() {}, attributes: {}, parentNode: null,
    setAttribute(k, v) { this.attributes[k] = String(v); },
    getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attributes, k) ? this.attributes[k] : null; },
    addEventListener() {}, removeEventListener() {}, focus() {}, blur() {},
    querySelector(sel) { const q = this._q || (this._q = {}); return q[sel] || (q[sel] = fakeElement()); },
    querySelectorAll: () => [],
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 10, height: 10 }),
    getContext: () => new Proxy({}, { get: () => () => {} }),
    play: () => Promise.resolve(), pause() {}, load() {}
  };
  let html = "";
  Object.defineProperty(el, "innerHTML", {
    get: () => html,
    set: (v) => { html = String(v); if (v === "") el.children = []; }
  });
  Object.defineProperty(el, "textContent", {
    get: () => el._text + el.children.map((c) => c.textContent).join(""),
    set: (v) => { el._text = String(v); el.children = []; }
  });
  Object.defineProperty(el, "id", {
    get: () => el.attributes.id || "",
    set: (v) => { el.setAttribute("id", v); }
  });
  return el;
}

function boot({ cfg, fetchImpl } = {}) {
  const byId = {};
  const listeners = {};
  const store = {};
  const timers = [];
  if (cfg) store.omarchytv_cfg_2110 = JSON.stringify(cfg);
  const body = fakeElement("body");
  const doc = {
    getElementById: (id) => {
      if (byId[id]) return byId[id];
      const found = body.children.find((c) => c.attributes && c.attributes.id === id);
      if (found) return found;
      return (byId[id] = fakeElement());
    },
    createElement: (tag) => fakeElement(tag),
    createElementNS: (_ns, tag) => fakeElement(tag),
    querySelector: () => fakeElement(),
    querySelectorAll: () => [],
    addEventListener() {}, removeEventListener() {},
    body, documentElement: fakeElement("html"), hidden: false, title: ""
  };
  const ctx = {
    document: doc,
    navigator: { language: "en-US", userAgent: "node" },
    localStorage: {
      getItem: (k) => (k in store ? store[k] : null),
      setItem: (k, v) => { store[k] = String(v); },
      removeItem: (k) => { delete store[k]; }
    },
    location: { href: "file:///index.html", search: "", hash: "" },
    setTimeout: (fn, ms) => { timers.push({ fn, ms }); return timers.length; },
    clearTimeout() {},
    setInterval: () => 0,
    clearInterval() {},
    requestAnimationFrame: () => 0,
    cancelAnimationFrame() {},
    fetch: fetchImpl || (() => Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({}) })),
    addEventListener: (t, f) => { (listeners[t] = listeners[t] || []).push(f); },
    removeEventListener() {},
    innerWidth: 1920, innerHeight: 1080,
    OMARCHY_PLATFORM: "tizen",
    tizen: { application: { launch() {} } },
    console, Math, Date, JSON, Promise, Object, Array, String, Number, Error, RegExp, encodeURIComponent, parseInt, parseFloat, isNaN, isFinite
  };
  ctx.window = ctx;
  vm.createContext(ctx);
  for (const [f, src] of SRC) vm.runInContext(src, ctx, { filename: f });
  return {
    ctx, store, byId, timers,
    toast: () => (byId.toast ? byId.toast.textContent : ""),
    modalRows: () => (byId["modal-list"] ? byId["modal-list"].children : []),
    keyDown: (keyCode, key) => (listeners.keydown || []).forEach((f) => f({
      type: "keydown", keyCode, key: key || "", preventDefault() {}, stopPropagation() {}, stopImmediatePropagation() {}
    }))
  };
}

function findModalRowIndex(rows, labelPart) {
  for (let i = 0; i < rows.length; i++) {
    if ((rows[i].innerHTML || "").indexOf(labelPart) >= 0) return i;
  }
  return -1;
}

async function selectModalRow(app, labelPart) {
  const rows = app.modalRows();
  const idx = findModalRowIndex(rows, labelPart);
  assert.ok(idx >= 0, "Expected modal row containing: " + labelPart + "\nGot: " + rows.map((r) => r.innerHTML).join("\n"));
  for (let i = 0; i < idx; i++) app.keyDown(40, "ArrowDown");
  app.keyDown(13, "Enter");
  await new Promise((r) => setTimeout(r, 15));
}

test("pushLightsNow filters haEntity to valid light.* IDs and reports errors on Apply", async () => {
  const calls = [];
  let status = 200;
  const app = boot({
    cfg: {
      lightsHub: "ha",
      haUrl: "http://192.168.1.5:8123/",
      haToken: "test-token",
      haEntity: "light.tv_strip, switch.not_a_light, light.bad!, light.sofa"
    },
    fetchImpl: (u, o) => {
      calls.push([u, o]);
      if (/\/api\/services\/light\/turn_on$/.test(u)) {
        return Promise.resolve({ ok: status === 200, status, json: () => Promise.resolve([]) });
      }
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({}) });
    }
  });
  // Initial theme push on boot already called light/turn_on with filtered entity IDs
  const lightCalls = calls.filter(([u]) => /\/api\/services\/light\/turn_on$/.test(u));
  assert.ok(lightCalls.length >= 1);
  assert.deepStrictEqual(JSON.parse(lightCalls[0][1].body).entity_id, ["light.tv_strip", "light.sofa"]);

  // Explicit Apply theme colours now reports HTTP 401 instead of silently saying "Pushed theme to lights"
  status = 401;
  app.ctx.OmarchyTestAPI.openLightsModal();
  await selectModalRow(app, "Apply theme colours now");
  assert.ok(/401/.test(app.toast()), "Expected 401 error toast, got: " + app.toast());
});

test("Lights modal Test hub reports 401, network/CORS error, and OK clearly", async () => {
  let mode = "401";
  const app = boot({
    cfg: { lightsHub: "ha", haUrl: "http://192.168.1.5:8123", haToken: "tok", haEntity: "light.living" },
    fetchImpl: (u) => {
      if (/\/api\/$/.test(u)) {
        if (mode === "401") return Promise.resolve({ ok: false, status: 401 });
        if (mode === "net") return Promise.reject(new Error("TypeError: Failed to fetch"));
        return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ message: "API running." }) });
      }
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({}) });
    }
  });
  app.ctx.OmarchyTestAPI.openLightsModal();
  await selectModalRow(app, "Test hub");
  assert.ok(/401/.test(app.toast()) && /token/i.test(app.toast()), "401 toast: " + app.toast());

  mode = "net";
  app.ctx.OmarchyTestAPI.openLightsModal();
  await selectModalRow(app, "Test hub");
  assert.ok(/Unreachable/.test(app.toast()) && /CORS/.test(app.toast()), "Network/CORS toast: " + app.toast());

  mode = "ok";
  app.ctx.OmarchyTestAPI.openLightsModal();
  await selectModalRow(app, "Test hub");
  assert.strictEqual(app.toast(), "Home Assistant OK");
});

test("Tizen standalone HomeGrid loads /local/omarchytv-home.json and fires tokenless webhook with no PC bridge", async () => {
  const calls = [];
  const homeJson = {
    pages: [{ index: 1, name: "Living Room" }],
    widgets: [
      { id: "quick", type: "shortcuts", page: 1, x: 0, y: 0, w: 6, h: 2, title: "Actions",
        data: { items: [{ id: "skyq", label: "Sky Q", action: { type: "webhook", webhookId: "tv_skyq" } }] } }
    ]
  };
  const app = boot({
    cfg: {
      pcHost: "",
      grokbotCode: "",
      lightsHub: "ha",
      haUrl: "http://192.168.1.5:8123",
      haToken: "",   // tokenless webhook mode
      haHomeGrid: true
    },
    fetchImpl: (u, o) => {
      calls.push([u, o]);
      if (u === "http://192.168.1.5:8123/local/omarchytv-home.json") {
        return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(homeJson) });
      }
      if (u === "http://192.168.1.5:8123/api/webhook/tv_skyq") {
        return Promise.resolve({ ok: true, status: 200 });
      }
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({}) });
    }
  });
  // Fire the 1500 ms boot timers (including homeGrid.tick())
  const initTimers = app.timers.filter((t) => t.ms === 1500);
  assert.ok(initTimers.length >= 1, "Expected initial homeGrid tick timer");
  initTimers.forEach((t) => t.fn());
  await new Promise((r) => setTimeout(r, 15));

  assert.ok(calls.some(([u]) => u === "http://192.168.1.5:8123/local/omarchytv-home.json"));
  assert.ok(!calls.some(([u]) => /\/v1\/home/.test(u)));

  // Press CH+ (427) to open standalone HomeGrid page 1, then Enter (13) to fire webhook
  app.keyDown(427, "ChannelUp");
  app.keyDown(13, "Enter");
  await new Promise((r) => setTimeout(r, 15));

  const wh = calls.filter(([u]) => u === "http://192.168.1.5:8123/api/webhook/tv_skyq");
  assert.strictEqual(wh.length, 1);
  assert.strictEqual(wh[0][1].method, "POST");
  assert.strictEqual(wh[0][1].headers, undefined);
});

test("Tizen standalone HomeGrid works from cfg.homeGridLocal with zero PC bridge and zero HA Home Grid URL", async () => {
  const calls = [];
  const app = boot({
    cfg: {
      pcHost: "",
      grokbotCode: "",
      haUrl: "http://192.168.1.5:8123",
      haToken: "tok",
      haHomeGrid: false,
      homeGridLocal: {
        widgets: [
          { id: "scenes", type: "homeassistant.scenes", page: 1, x: 0, y: 0, w: 6, h: 3, title: "Living",
            data: { items: ["scene.movie"] } }
        ]
      }
    },
    fetchImpl: (u, o) => {
      calls.push([u, o]);
      if (/\/api\/states$/.test(u)) return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve([{ entity_id: "scene.movie", state: "scening" }]) });
      if (/\/api\/services\/scene\/turn_on$/.test(u)) return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve([]) });
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({}) });
    }
  });
  app.timers.filter((t) => t.ms === 1500).forEach((t) => t.fn());
  await new Promise((r) => setTimeout(r, 15));
  app.keyDown(427, "ChannelUp");
  await new Promise((r) => setTimeout(r, 15));
  app.keyDown(13, "Enter");
  await new Promise((r) => setTimeout(r, 15));
  assert.strictEqual(calls.filter(([u]) => /\/api\/services\/scene\/turn_on$/.test(u)).length, 1);
  assert.strictEqual(calls.filter(([u]) => /\/v1\/home/.test(u)).length, 0);
});
