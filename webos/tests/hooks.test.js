// node webos/tests/hooks.test.js — platform hooks for other TV browsers (issue #66).
const assert = require("assert");
const H = require("../app/hooks.js");
assert.strictEqual(H.clock24("auto", "en"), false);
assert.strictEqual(H.clock24("auto", "it"), true);
assert.strictEqual(H.clock24("auto", "en", true), true, "platform says 24 h (en-US browser in the Netherlands)");
assert.strictEqual(H.clock24("auto", "it", false), false);
assert.strictEqual(H.clock24("12", "it", true), false, "an explicit setting always wins");
assert.strictEqual(H.clock24("24", "en", false), true);
assert.strictEqual(H.stageScale(1920, 1080, false, 1920, 1080, 1.5), 1, "webOS/Tizen unchanged");
assert.strictEqual(H.stageScale(1280, 720, false), 1280 / 1920);
assert.ok(Math.abs(H.stageScale(1920, 1080, true, 1920, 1080, 1.5) - 2 / 3) < 1e-9, "Vestel: innerWidth lies");
assert.strictEqual(H.stageScale(1920, 1080, true, 0, 0, 1.5), 1);
assert.strictEqual(H.stageScale(0, 0, false), 1);

// Night dim (22:00-07:00 default, mirrors Android NightDim.java)
assert.strictEqual(H.nightDimMinutes("22:00", 0), 22 * 60);
assert.strictEqual(H.nightDimMinutes("07:05", 0), 7 * 60 + 5);
assert.strictEqual(H.nightDimMinutes(" 0:00 ", 99), 0);
assert.strictEqual(H.nightDimMinutes("23:59", 99), 1439);
assert.strictEqual(H.nightDimMinutes("24:00", 1320), 1320, "out-of-range hour uses fallback");
assert.strictEqual(H.nightDimMinutes("22:60", 1320), 1320, "out-of-range minute uses fallback");
assert.strictEqual(H.nightDimMinutes("bad", 420), 420);
assert.strictEqual(H.nightDimMinutes(null, 420), 420);

assert.strictEqual(H.nightDimInWindow(21 * 60 + 59, 22 * 60, 7 * 60), false);
assert.strictEqual(H.nightDimInWindow(22 * 60, 22 * 60, 7 * 60), true);
assert.strictEqual(H.nightDimInWindow(0, 22 * 60, 7 * 60), true);
assert.strictEqual(H.nightDimInWindow(6 * 60 + 59, 22 * 60, 7 * 60), true);
assert.strictEqual(H.nightDimInWindow(7 * 60, 22 * 60, 7 * 60), false);
assert.strictEqual(H.nightDimInWindow(12 * 60, 8 * 60, 18 * 60), true, "daytime window");
assert.strictEqual(H.nightDimInWindow(18 * 60, 8 * 60, 18 * 60), false);
assert.strictEqual(H.nightDimInWindow(22 * 60, 22 * 60, 22 * 60), false, "equal endpoints never dim");

assert.strictEqual(H.nightDimActive(false, "22:00", "07:00", 23 * 60), false, "opt-in: disabled stays off");
assert.strictEqual(H.nightDimActive(true, "22:00", "07:00", 23 * 60), true);
assert.strictEqual(H.nightDimActive(true, "22:00", "07:00", 12 * 60), false);
assert.strictEqual(H.nightDimActive(true, null, undefined, new Date(2026, 0, 1, 22, 30)), true, "Date input + default bounds");
assert.strictEqual(H.nightDimActive(true, null, undefined, new Date(2026, 0, 1, 7, 0)), false, "07:00 ends window");

console.log("hooks.test.js: all assertions passed");
