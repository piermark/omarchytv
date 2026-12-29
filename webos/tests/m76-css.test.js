// node --test webos/tests/m76-css.test.js — Chromium M76 (Tizen 6.0) CSS compatibility guards.
// Chromium 76 supports CSS variables and CSS Grid (including grid gap), so compat.js returns early,
// but M76 lacks CSS `inset` (Chrome 87), flexbox `gap` (Chrome 84), and `aspect-ratio` (Chrome 88).
const test = require("node:test");
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const APP_DIR = path.join(__dirname, "../app");
const read = (rel) => fs.readFileSync(path.join(APP_DIR, rel), "utf8");

function stripCssComments(css) {
  return css.replace(/\/\*[\s\S]*?\*\//g, "");
}

function extractStyleBlocks(html) {
  const out = [];
  const re = /<style[^>]*>([\s\S]*?)<\/style>/gi;
  let m;
  while ((m = re.exec(html))) out.push(m[1]);
  return out.join("\n");
}

function parseTopLevelRules(css) {
  const clean = stripCssComments(css);
  const rules = [];
  let i = 0;
  while (i < clean.length) {
    while (i < clean.length && /\s/.test(clean[i])) i++;
    if (i >= clean.length) break;
    const start = i;
    while (i < clean.length && clean[i] !== "{") i++;
    if (i >= clean.length) break;
    const prelude = clean.slice(start, i).trim();
    i++; // skip '{'
    let depth = 1;
    const bodyStart = i;
    while (i < clean.length && depth > 0) {
      if (clean[i] === "{") depth++;
      else if (clean[i] === "}") depth--;
      i++;
    }
    const body = clean.slice(bodyStart, i - 1);
    if (prelude.startsWith("@")) {
      if (/^@(media|supports)\b/i.test(prelude)) {
        for (const inner of parseTopLevelRules(body)) rules.push(inner);
      }
    } else {
      rules.push({ selector: prelude, body });
    }
  }
  return rules;
}

test("index.html styles avoid inset, aspect-ratio, and flexbox gap unsupported in Chromium M76", () => {
  const html = read("index.html");
  const css = extractStyleBlocks(html);
  const rules = parseTopLevelRules(css);

  for (const r of rules) {
    assert.ok(!/(?:^|[;\s])inset\s*:/i.test(r.body), "index.html rule uses CSS inset: " + r.selector);
    assert.ok(!/(?:^|[;\s])aspect-ratio\s*:/i.test(r.body), "index.html rule uses aspect-ratio: " + r.selector);
    if (/display\s*:\s*(?:inline-)?flex\b/i.test(r.body)) {
      assert.ok(!/(?:^|[;\s])(?:row-|column-)?gap\s*:/i.test(r.body), "index.html flex rule uses gap: " + r.selector);
    }
  }

  // Inline style="..." attributes in index.html
  const inlineRe = /\bstyle="([^"]*)"/gi;
  let m;
  while ((m = inlineRe.exec(html))) {
    const st = m[1];
    assert.ok(!/(?:^|[;\s])inset\s*:/i.test(st), "index.html inline style uses inset: " + st);
    assert.ok(!/(?:^|[;\s])aspect-ratio\s*:/i.test(st), "index.html inline style uses aspect-ratio: " + st);
    if (/display\s*:\s*(?:inline-)?flex\b/i.test(st)) {
      assert.ok(!/(?:^|[;\s])(?:row-|column-)?gap\s*:/i.test(st), "index.html inline flex uses gap: " + st);
    }
  }

  // Explicitly confirm #yt-embed and #night-dim use 4-edge positioning
  const yt = rules.find((r) => r.selector === "#yt-embed");
  assert.ok(yt && /top\s*:\s*0/.test(yt.body) && /left\s*:\s*0/.test(yt.body) && /right\s*:\s*0/.test(yt.body) && /bottom\s*:\s*0/.test(yt.body),
    "#yt-embed uses explicit top/right/bottom/left");
  const nd = rules.find((r) => r.selector === "#night-dim");
  assert.ok(nd && /top\s*:\s*0/.test(nd.body) && /left\s*:\s*0/.test(nd.body) && /right\s*:\s*0/.test(nd.body) && /bottom\s*:\s*0/.test(nd.body),
    "#night-dim uses explicit top/right/bottom/left");
});

test("radio.js and app.js inline styles avoid unguarded inset and flexbox gap", () => {
  for (const file of ["radio.js", "app.js"]) {
    const src = read(file);
    // Match style strings passed to setAttribute("style", ...) or style="..."
    const strRe = /(?:setAttribute\("style",\s*|style=")([^"\n]+(?:"\s*\+\s*\n?\s*"[^"\n]+)*)/g;
    let m;
    while ((m = strRe.exec(src))) {
      const st = m[1].replace(/"\s*\+\s*\n?\s*"/g, "");
      if (/(?:^|[;\s])inset\s*:/i.test(st)) {
        assert.ok(/top\s*:/.test(st) && /left\s*:/.test(st) && /right\s*:/.test(st) && /bottom\s*:/.test(st),
          file + " uses inset without explicit 4-edge fallback: " + st);
      }
      if (/display\s*:\s*(?:inline-)?flex\b/i.test(st)) {
        assert.ok(!/(?:^|[;\s])(?:row-|column-)?gap\s*:/i.test(st),
          file + " inline flex style uses gap: " + st);
      }
    }
  }
});

test("pulse-host.html provides M76 fallbacks after vendored pulse.css without modifying vendor/pulse/pulse.css", () => {
  const host = read("pulse-host.html");
  const vendorCss = read("vendor/pulse/pulse.css");

  const linkIdx = host.indexOf('href="vendor/pulse/pulse.css"');
  assert.ok(linkIdx > 0, "pulse-host.html loads vendor/pulse/pulse.css");
  const afterLink = host.slice(linkIdx);
  const fallbackCss = extractStyleBlocks(afterLink);
  assert.ok(fallbackCss.length > 0, "pulse-host.html defines a fallback <style> block after pulse.css");

  const vendorRules = parseTopLevelRules(vendorCss);
  const fallbackRules = parseTopLevelRules(fallbackCss);
  const fallbackHasSel = (sel, propRe) => fallbackRules.some((fr) =>
    fr.selector.split(",").map((s) => s.trim()).includes(sel) && propRe.test(fr.body)
  );

  // Every `inset:` selector in vendored pulse.css must have explicit top/right/bottom/left in pulse-host.html
  for (const r of vendorRules) {
    if (/(?:^|[;\s])inset\s*:/i.test(r.body)) {
      for (const sel of r.selector.split(",").map((s) => s.trim())) {
        assert.ok(
          fallbackHasSel(sel, /top\s*:/) && fallbackHasSel(sel, /right\s*:/) &&
          fallbackHasSel(sel, /bottom\s*:/) && fallbackHasSel(sel, /left\s*:/),
          "pulse-host.html missing top/right/bottom/left fallback for vendored inset rule: " + sel
        );
      }
    }
  }

  // Every flexbox `gap:` selector in vendored pulse.css must have a sibling-margin fallback in pulse-host.html
  assert.ok(/@supports\s+not\s*\(\s*inset\s*:\s*0\s*\)/i.test(fallbackCss),
    "flex-gap fallbacks are scoped to @supports not (inset: 0) so modern Chromium does not double-space");
  for (const r of vendorRules) {
    if (/display\s*:\s*(?:inline-)?flex\b/i.test(r.body) && /(?:^|[;\s])(?:row-|column-)?gap\s*:/i.test(r.body)) {
      for (const sel of r.selector.split(",").map((s) => s.trim())) {
        const childSel = sel + " > * + *";
        assert.ok(
          fallbackHasSel(sel, /gap\s*:\s*0/) && fallbackHasSel(childSel, /margin-(?:top|left)\s*:/),
          "pulse-host.html missing flex-gap fallback for vendored selector: " + sel
        );
      }
    }
  }

  // Every `aspect-ratio:` selector in vendored pulse.css must have an @supports not (aspect-ratio: ...) fallback
  assert.ok(/@supports\s+not\s*\(\s*aspect-ratio\s*:/i.test(fallbackCss),
    "aspect-ratio fallback is scoped to @supports not (aspect-ratio: ...)");
  for (const r of vendorRules) {
    if (/(?:^|[;\s])aspect-ratio\s*:/i.test(r.body)) {
      for (const sel of r.selector.split(",").map((s) => s.trim())) {
        assert.ok(
          fallbackHasSel(sel, /padding-top\s*:/),
          "pulse-host.html missing padding-top fallback for vendored aspect-ratio selector: " + sel
        );
      }
    }
  }

  // Confirm vendor/pulse/pulse.css is untouched relative to Android's copy
  const androidCss = fs.readFileSync(path.join(__dirname, "../../launcher/app/src/main/assets/pulse/pulse.css"), "utf8");
  assert.strictEqual(vendorCss, androidCss, "vendor/pulse/pulse.css must stay identical to Android copy");
});
