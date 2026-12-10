# VIDAA Support Gap Analysis

> From the original contribution in #179 (2 December 2026), kept as written. Its install guide is now
> [INSTALL-VIDAA-ADVANCED.md](INSTALL-VIDAA-ADVANCED.md) (experimental, unsupported); the safe way is in
> [README.md](README.md).

Produced 2026-12-02 against OmarchyTV v2.23.0, validated on Hisense VIDAA 9 (Hisense 55U7KQTUK).
Uses the Tizen port as the reference pattern.

---

## Files changed / added

| File | Status | What & Why |
|------|--------|------------|
| `vidaa/vidaa-shim.js` | Added | Core platform shim. Sets `OMARCHY_PLATFORM = "vidaa"`, BRANDS map, KNOWN_APPS hardcoded fallback, `discoverApps()` via `/v1/apps`, `OMARCHY_LAUNCH` override (URL navigate or toast + `history.back()`), `hookSaverOverlay` for screensaver dismiss, one-time London weather defaults. ES5. Modelled on `tizen/tizen-shim.js`. |
| `vidaa/build-tar.py` + `build-tar.sh` | Added | Build pipeline mirroring `tizen/build-wgt.py`. Copies `webos/app/` tree, injects `vidaa-shim.js` before `compat.js`, bundles fonts/wallpapers/fractals from Android assets, produces `omarchytv-vidaa-<ver>.tar.gz`. |
| `webos/app/app.js` | Modified | VIDAA branches throughout: `isVidaa()` at line 3601, `vidaaAppList()` + `setVidaaApps()` for app discovery event handling, `tvModel()` VIDAA fallback, platform strings ("OmarchyTV on Hisense VIDAA"), `sys_vidaa` i18n key, Settings launch, colour key handling (403/404/405/406 already in keydown handler at line 3159). |

---

## Checklist: VIDAA vs Tizen pattern

| Item | Tizen | VIDAA | Status |
|------|-------|-------|--------|
| Platform shim (`*-shim.js`) | `tizen/tizen-shim.js` | `vidaa/vidaa-shim.js` | ✅ Done |
| `OMARCHY_PLATFORM` set | ✅ | ✅ | ✅ Done |
| KNOWN_APPS hardcoded fallback | ✅ | ✅ | ✅ Done |
| App discovery from backend | SSAP | `/v1/apps` via XHR | ✅ Done |
| `OMARCHY_LAUNCH` override | ✅ | ✅ | ✅ Done |
| `app.js` `isVidaa()` / platform checks | — | ✅ lines 3601, 684–686, 727, 1668 etc. | ✅ Done |
| i18n keys (`sys_vidaa`) | `sys_tizen` | `sys_vidaa` (EN/IT/DE) | ✅ Done |
| `tvModel()` returns platform string | Samsung `webapis` | "Hisense Smart TV (VIDAA)" fallback | ✅ Done (no HW API available) |
| Colour key handling (403–406) | N/A | ✅ keydown handler line 3159 | ✅ Done |
| SSAP/Luna calls gated to webOS only | — | ✅ (`isWebos()` guards all SSAP) | ✅ Done |
| Build script (`build-*.py`) | `tizen/build-wgt.py` | `vidaa/build-tar.py` | ✅ Done |
| Build shell wrapper | `tizen/build-wgt.sh` | `vidaa/build-tar.sh` | ✅ Done |
| **Node shim tests** | `tizen/shim.test.cjs` | `vidaa/shim.test.cjs` (18 tests) | ✅ Done |
| **Input tests** | `tizen/inputs.test.cjs` | **MISSING** | ❌ Gap |
| **Install guide** | `tizen/INSTALL-TIZEN.md` | `vidaa/INSTALL-VIDAA.md` | ✅ Done |
| **OTA update path** | `tvupdate.py` ASSET `"tizen"` | check() done; install() stubbed (not_implemented) | ⚠️ Partial |
| **Mobile companion `/tv` shim injection** | Served via `/tv` endpoint | **`webtv/index.html` has no VIDAA shim** | ❌ Gap |
| Pointer-mode screensaver dismiss | N/A | `hookSaverOverlay` (Red button workaround) | ✅ Done |
| One-time defaults (weather city) | N/A | London bootstrap (guarded flag) | ✅ Done |

---

## Gaps, in priority order

### 1. ~~No automated shim tests~~ — `vidaa/shim.test.cjs` ✅ DONE

18 tests covering `OMARCHY_PLATFORM`, `KNOWN_APPS`, XHR merge/fallback/error, self-exclusion,
`OMARCHY_LAUNCH` (URL/about/native/null), `hookSaverOverlay` (active/inactive/event types),
and one-time defaults (first load / idempotency / pcHost preservation).

### 2. ~~No install guide~~ — `vidaa/INSTALL-VIDAA.md` ✅ DONE

Covers: hardware validated on, build procedure, shell access prerequisite (phoenix patch +
reverse bridge), chunk-write deploy pattern, double-poller warning, first launch URL,
remote control key table, app launch limitations, known firmware bugs, verify steps.

### 3. OTA update pipeline — `tvupdate.py` ⚠️ Partial

**Done:**
- `"vidaa"` added to `ASSET` dict — `check()` now works end-to-end. A VIDAA TV calling
  `POST /v1/update/tv {"action": "check", "platform": "vidaa", "version": "x.y.z"}` gets
  a real `{"latest": "..."}` response once a `omarchytv-vidaa-*.tar.gz` release is published.
- `install_vidaa()` stub in place — `action: "install"` returns a clear `not_implemented`
  error rather than a confusing `bad_platform`.
- `_work()` dispatch updated to route `"vidaa"` to `install_vidaa()`.

**Still TODO — `install_vidaa()` body:**
VIDAA has no direct inbound TCP connection (TV firewall). Deployment must go through the
reverse bridge (`vidaa-webapp.py`), creating a double-poller risk during OTA install
(browser tab is open when the TV calls the endpoint). Recommended approach when ready:
- Start a one-shot HTTP server on the laptop to serve the tar.gz
- Send a single `node -e "require('http').get(...) | tar -xzf"` command via the bridge
  (double execution of one atomic command is idempotent — tar overwrites with same files)
- Restart phoenix via two-step ps+kill
- Config key `vidaaBridgeUrl` (default `https://127.0.0.1:8443/shell`) needed in
  omarchy-link config.json
- Requires hardware validation on VIDAA 9 before shipping

### 4. Mobile companion `/tv` endpoint — stale tree + missing VIDAA shim ❌

**What the mobile companion does:** `OmarchyTV Mobile` (Android phone app) runs a server on
port 8765. `GET /tv` serves a bundled HTML5 OmarchyTV launcher so any TV browser — including
VIDAA — can open `http://<phone-IP>:8765/tv` without the phoenix patch or any TV-side install.

**What was found:** `mobile-companion/app/src/main/assets/webtv/` is a **manually maintained
snapshot at v2.11.0-testing** (current is v2.22.0). It has only 2 script tags (`data.js`,
`app.js`); the current `webos/app/index.html` has 52. It is missing `compat.js`, the font
loaders, arcade, and all modules added since 2.11. This affects all TV platforms, not only
VIDAA — any TV using the phone as a backend gets a year-old app.

**VIDAA-specific second layer:** even once `webtv/` is updated to current, `OMARCHY_PLATFORM`
is never set to `"vidaa"`. App discovery, launch override, and London weather defaults all
silently fall back to webOS behaviour.

**Impact on this setup:** none — OmarchyTV is deployed directly to `/APPS/omarchytv/` via the
phoenix patch; the TV browser opens `http://127.0.0.1:9223/` (IIFE3). The phone-as-backend
path is not used.

**What a fix requires (two steps):**
1. **Sync `webtv/` from `webos/app/`** — add a build step to the companion's Android build
   (`build.gradle` or a pre-build script) that copies `webos/app/` into
   `app/src/main/assets/webtv/` at compile time, keeping it current automatically.
2. **Inject the VIDAA shim** — same logic as `build-tar.py`: copy `vidaa/vidaa-shim.js` into
   `webtv/` and replace `<script src="compat.js">` with the two-tag form. Alternative: have
   `WebOsBridgeServer.java` detect `"Hisense"` in the HTTP `User-Agent` and inject a
   `<script>window.OMARCHY_PLATFORM="vidaa"</script>` block dynamically when serving
   `index.html` — this solves VIDAA without a build change, but not the stale tree.

**Left undone:** both steps involve the companion's build system, which is outside the scope
of this VIDAA port. The stale tree is a pre-existing maintenance issue for the upstream.

### 5. `devmode` widget not explicitly excluded for VIDAA — amber ⚠️

`app.js` line 1083: `!!cfg.widgets.devmode && window.OMARCHY_PLATFORM !== "tizen" && window.OmarchyDevMode`

VIDAA is not excluded. `devmode.js` appears to use only DOM APIs (no SSAP/Luna calls), so
it may be harmless — but needs a hardware test to confirm before shipping.

### 6. No real hardware model string for VIDAA — minor ⚠️

Tizen uses `webapis.productinfo.getRealModel()`, LG uses `PalmSystem.deviceInfo`. Hisense
VIDAA 9 exposes neither. The `tvModel()` fallback "Hisense Smart TV (VIDAA)" is acceptable.
If `window.Hisense` exposes a model property on other firmware versions, it could be used.

---

## Suggested hardware test steps

1. **Build validation** — run `python3 vidaa/build-tar.py` from repo root (requires
   `launcher/app/src/main/assets/` tree) and verify the tar extracts cleanly. Confirm
   `omarchytv/vidaa-shim.js` is present and the shim injection line appears in
   `omarchytv/index.html`.

2. **HDMI input AppIDs** — check `/APPS/websdk/Appinfo.json` on the TV for HDMI input
   entries. Compare against the VIDAA substitution in `app.js` around line 727. Update
   KNOWN_APPS in the shim if the actual IDs differ.

3. **devmode widget** — enable devmode in OmarchyTV Settings on the TV and confirm it
   loads without errors (check CDP console on `localhost:9222`).

4. **OTA error confirmation** — call `POST /v1/update/tv` with
   `{"platform": "vidaa", "version": "2.22.0", "action": "check"}` and confirm
   `{"error": "bad_platform"}` is returned (documents current state before the fix).

5. **Mobile companion `/tv`** — open `http://<phone-IP>:8765/tv` from the VIDAA TV
   browser and confirm `window.OMARCHY_PLATFORM` is `undefined` (not `"vidaa"`), verifying
   the gap is real.

6. **Arcade font rendering** — load the arcade game and confirm box-drawing characters
   render correctly (not filled blocks). If broken, re-push CaskaydiaMono to
   `/APPS/omarchytv/fonts/`.

---

## Summary

The shim and `app.js` VIDAA integration are solid — platform detection, app discovery,
launch override, screensaver dismiss, and colour key handling all work on hardware. The
three upstream gaps to fill before VIDAA is production-ready alongside Tizen are:

1. **`vidaa/shim.test.cjs`** — node tests
2. **`vidaa/INSTALL-VIDAA.md`** — install guide  
3. **`tvupdate.py` + `install_vidaa()`** — OTA self-update path

The mobile companion `/tv` shim injection (gap 4) is lower priority — only relevant for
the phone-as-backend use case.
