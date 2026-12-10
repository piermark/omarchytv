const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

function boot(options = {}) {
  const events = [], appended = [], timeouts = [];
  const overlayHandlers = {};
  const overlay = {
    _cls: options.overlayClass !== undefined ? options.overlayClass : '',
    get className() { return this._cls; },
    set className(v) { this._cls = v; },
    addEventListener(t, f) { overlayHandlers[t] = f; }
  };
  const store = Object.assign({}, options.storage || {});
  const loc = options.location || {href: ''};
  let historyBacks = 0;

  const ctx = {
    localStorage: {
      getItem: k => Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null,
      setItem: (k, v) => { store[k] = String(v); }
    },
    history: {back: () => { historyBacks++; }, length: 2},
    location: loc,
    setTimeout: fn => { timeouts.push(fn); return timeouts.length; },
    clearTimeout: () => {},
    XMLHttpRequest: options.XHR || class {
      open() {} set timeout(v) {} get timeout() { return 0; }
      set onreadystatechange(f) { this._fn = f; }
      send() {}
    },
    KeyboardEvent: function(type, init) { this.type = type; Object.assign(this, init || {}); },
    document: {
      readyState: 'complete',
      getElementById: id => id === 'saver-overlay' ? overlay : null,
      createElement: () => ({style: {cssText: ''}, textContent: ''}),
      body: {appendChild: n => appended.push(n), removeChild() {}},
      addEventListener: () => {}
    },
    CustomEvent: function(type, init) { this.type = type; this.detail = (init || {}).detail; },
    dispatchEvent: e => { events.push(e); }
  };
  ctx.window = ctx;
  vm.runInNewContext(fs.readFileSync(__dirname + '/vidaa-shim.js', 'utf8'), ctx);

  return {
    ctx, events, appended, store,
    overlayHandlers,
    get loc() { return loc; },
    get historyBacks() { return historyBacks; },
    runTimeout(i = 0) { if (timeouts[i]) timeouts[i](); },
    runDiscover() { this.runTimeout(0); },
    fireOverlay(type = 'click') {
      if (overlayHandlers[type]) overlayHandlers[type]({stopPropagation() {}});
    }
  };
}

test('sets OMARCHY_PLATFORM to "vidaa"', () => {
  assert.equal(boot().ctx.OMARCHY_PLATFORM, 'vidaa');
});

test('fires omarchy-vidaa-apps with KNOWN_APPS immediately (before XHR response)', () => {
  const b = boot();
  b.runDiscover();
  const ev = b.events.find(e => e.type === 'omarchy-vidaa-apps');
  assert.ok(ev, 'event was not fired');
  assert.ok(Array.isArray(ev.detail) && ev.detail.length >= 8);
});

test('KNOWN_APPS covers all expected brand slots', () => {
  const b = boot();
  b.runDiscover();
  const ids = b.events.find(e => e.type === 'omarchy-vidaa-apps').detail.map(a => a.id);
  for (const id of ['tv', 'netflix', 'youtube', 'prime', 'disney', 'spotify', 'browser', 'settings'])
    assert.ok(ids.includes(id), `missing brand: ${id}`);
});

test('OMARCHY_VIDAA_APPS global is populated after discovery', () => {
  const b = boot();
  b.runDiscover();
  assert.ok(Array.isArray(b.ctx.OMARCHY_VIDAA_APPS));
  assert.ok(b.ctx.OMARCHY_VIDAA_APPS.length >= 8);
});

test('merges backend apps: backend entries take priority, KNOWN_APPS fills remaining gaps', () => {
  let xhrInst;
  const XHR = class {
    open() {} set timeout(v) {} get timeout() { return 0; }
    set onreadystatechange(f) { this._fn = f; }
    send() { xhrInst = this; }
  };
  const b = boot({
    XHR,
    storage: {
      'omarchytv_vidaa_defaults_v1': '1',
      'omarchytv_cfg_2110': JSON.stringify({pcHost: 'https://test.local'})
    }
  });
  b.runDiscover();
  assert.ok(xhrInst, 'XHR was not created');
  xhrInst.readyState = 4;
  xhrInst.responseText = JSON.stringify({apps: [
    {AppID: 'com.hisense.netflix', Title: 'Netflix'},
    {AppID: 'com.hisense.newapp',  Title: 'NewApp'}
  ]});
  xhrInst._fn();
  const ev = b.events.filter(e => e.type === 'omarchy-vidaa-apps').at(-1);
  const ids = ev.detail.map(a => a.id);
  assert.ok(ids.indexOf('netflix') < ids.indexOf('youtube'), 'backend entry must precede KNOWN_APPS fill');
  assert.ok(ids.includes('youtube'), 'KNOWN_APPS gap entry must be present');
  assert.ok(ids.includes('spotify'));
});

test('skips XHR when pcHost is not configured, falls back to KNOWN_APPS only', () => {
  let sent = false;
  const XHR = class {
    open() {} set timeout(v) {} get timeout() { return 0; }
    set onreadystatechange(f) {}
    send() { sent = true; }
  };
  const b = boot({XHR});
  b.runDiscover();
  assert.ok(!sent);
  assert.ok(b.events.some(e => e.type === 'omarchy-vidaa-apps'));
});

test('bad XHR JSON does not crash or corrupt the app list', () => {
  let xhrInst;
  const XHR = class {
    open() {} set timeout(v) {} get timeout() { return 0; }
    set onreadystatechange(f) { this._fn = f; }
    send() { xhrInst = this; }
  };
  const b = boot({
    XHR,
    storage: {
      'omarchytv_vidaa_defaults_v1': '1',
      'omarchytv_cfg_2110': JSON.stringify({pcHost: 'https://test.local'})
    }
  });
  b.runDiscover();
  xhrInst.readyState = 4;
  xhrInst.responseText = 'not json {{{{';
  assert.doesNotThrow(() => xhrInst._fn());
});

test('filters out OmarchyTV itself from the backend app list', () => {
  let xhrInst;
  const XHR = class {
    open() {} set timeout(v) {} get timeout() { return 0; }
    set onreadystatechange(f) { this._fn = f; }
    send() { xhrInst = this; }
  };
  const b = boot({
    XHR,
    storage: {
      'omarchytv_vidaa_defaults_v1': '1',
      'omarchytv_cfg_2110': JSON.stringify({pcHost: 'https://test.local'})
    }
  });
  b.runDiscover();
  xhrInst.readyState = 4;
  xhrInst.responseText = JSON.stringify({apps: [
    {AppID: 'com.omarchytv.home', Title: 'OmarchyTV'},
    {AppID: 'com.hisense.netflix', Title: 'Netflix'}
  ]});
  xhrInst._fn();
  const ev = b.events.filter(e => e.type === 'omarchy-vidaa-apps').at(-1);
  assert.ok(!ev.detail.some(a => /omarchytv/i.test(a.appId || '')));
  assert.ok(ev.detail.some(a => a.id === 'netflix'));
});

test('OMARCHY_LAUNCH: navigates for URL apps and returns true', () => {
  const b = boot();
  const result = b.ctx.OMARCHY_LAUNCH({url: 'https://www.netflix.com/', appId: 'netflix', name: 'Netflix'});
  assert.equal(result, true);
  assert.equal(b.loc.href, 'https://www.netflix.com/');
});

test('OMARCHY_LAUNCH: skips about: URLs and falls through to the appId path', () => {
  const b = boot();
  const result = b.ctx.OMARCHY_LAUNCH({url: 'about:blank', appId: 'browser', name: 'Web Browser'});
  assert.equal(result, true);
  assert.equal(b.loc.href, '', 'location.href must not have been set');
  assert.ok(b.appended.length > 0, 'toast must have been appended to body');
});

test('OMARCHY_LAUNCH: shows a named toast and schedules history.back() for native apps', () => {
  const b = boot();
  const result = b.ctx.OMARCHY_LAUNCH({appId: 'netflix', name: 'Netflix'});
  assert.equal(result, true);
  assert.ok(b.appended.some(n => /Netflix/.test(n.textContent)), 'toast must mention the app name');
  assert.equal(b.historyBacks, 0, 'history.back must not fire synchronously');
  b.runTimeout(2);  // timeouts[0] = discoverApps, timeouts[1] = toast removal, timeouts[2] = history.back
  assert.equal(b.historyBacks, 1);
});

test('OMARCHY_LAUNCH: returns false for null, undefined, or empty input', () => {
  const b = boot();
  assert.equal(b.ctx.OMARCHY_LAUNCH(null), false);
  assert.equal(b.ctx.OMARCHY_LAUNCH(undefined), false);
  assert.equal(b.ctx.OMARCHY_LAUNCH({}), false);
});

test('hookSaverOverlay: fires a synthetic Enter keydown when the active overlay is clicked', () => {
  const b = boot({overlayClass: 'active'});
  b.fireOverlay('click');
  const ev = b.events.find(e => e.type === 'keydown');
  assert.ok(ev, 'keydown was not dispatched');
  assert.equal(ev.key, 'Enter');
  assert.equal(ev.keyCode, 13);
});

test('hookSaverOverlay: does not fire Enter when the overlay is inactive', () => {
  const b = boot({overlayClass: ''});
  b.fireOverlay('click');
  assert.ok(!b.events.some(e => e.type === 'keydown'));
});

test('hookSaverOverlay: also fires Enter on mousedown and touchstart', () => {
  for (const type of ['mousedown', 'touchstart']) {
    const b = boot({overlayClass: 'active'});
    b.fireOverlay(type);
    assert.ok(b.events.some(e => e.type === 'keydown'), `${type} did not trigger Enter`);
  }
});

test('no weather is seeded: it follows the IP location like LG and Samsung', () => {
  const b = boot();
  const cfg = JSON.parse(b.store['omarchytv_cfg_2110'] || '{}');
  assert.equal(cfg.weatherCity, undefined);
  assert.equal(cfg.weatherLat, undefined);
});

test('served by the PC bridge at /tv/: that PC becomes pcHost when none is set', () => {
  const b = boot({location: {protocol: 'http:', host: '192.168.1.20:8765', pathname: '/tv/index.html', href: ''}});
  assert.equal(JSON.parse(b.store['omarchytv_cfg_2110']).pcHost, 'http://192.168.1.20:8765');
});

test('an existing pcHost is kept, and other origins set nothing', () => {
  const b = boot({location: {protocol: 'http:', host: '192.168.1.20:8765', pathname: '/tv/', href: ''},
    storage: {'omarchytv_cfg_2110': JSON.stringify({pcHost: 'http://192.168.1.30:8765'})}});
  assert.equal(JSON.parse(b.store['omarchytv_cfg_2110']).pcHost, 'http://192.168.1.30:8765');
  const c = boot({location: {protocol: 'file:', host: '', pathname: '/APPS/omarchytv/index.html', href: ''}});
  assert.equal(c.store['omarchytv_cfg_2110'], undefined);
});
