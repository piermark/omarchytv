# Changelog

## 2.27.0 (versionCode 41) — 2026-12-29

Includes all unreleased 2.26.1 fixes (guest/kiosk PIN dialog above numeric keyboard; on-demand SHA-256-verified Tokyo Night liftoff intro downloaded from the official omacom repo instead of bundled) plus community PRs, issue fixes, and the new Omarchy-style Photo & Video Slideshow.

### New Features
- **Omarchy-style Photo & Video Slideshow** (Android TV / Google TV only, not Tizen or webOS; off by default, can be enabled on the TV; see `docs/SLIDESHOW.md`):
  - Hyprland-like tiled frame using the active theme colors with live clock/date overlay (no Mac traffic-light dots), soft crossfade & optional Ken Burns (`reducedMotion` option).
  - **Phone upload via QR (no account, no PC required):** temporary LAN-only HTTP upload server protected by a fresh 6-digit PIN for each upload session, magic-byte validation (JPG, PNG, WebP, HEIC on Android 9+, MP4, WebM), size/count/quota/free-space checks, and safe generated filenames.
  - **Local folder** on the TV (`slideshow.folder`; limited to folders Android lets the app read, such as its own external files directory, because the app does not request storage permission), **LAN HTTP JSON manifest** (`slideshow.lanUrl`), and **Google Photos public shared-album link** (`slideshow.sharedAlbumUrl`, best-effort/unofficial, photos only; may stop working if Google changes its pages).
  - **Optional PC-side helper** (`omarchy-link photos`): supports the official **Google Photos Picker API** (requires your own Google Cloud OAuth client set up on the PC; OAuth secrets in owner-only `~/.config/omarchy-link/secrets.json`, never on the TV), shared-album links, local folders (EXIF-oriented & resized), and a LAN manifest server.
  - **Videos:** muted by default (press `M`/Mute to toggle), configurable max clip duration, graceful skip on unsupported codecs; weak TVs (<2.5 GB RAM) run light mode (downsampled images, no Ken Burns, videos skipped by default).
- **Classic Home custom widgets & startup widget page** (#210, thanks @maineref):
  - `homeStartPage` in `omarchytv.json` opens Home directly on a chosen widget page across launcher restarts.
  - Per-widget `classicHome: true` renders opted-in custom widgets in the Classic Home column.
- **Live widget refreshes & LAN URL screensaver** (#208, thanks @mrjbj):
  - `PATCH /v1/widgets/item/<id>` now updates widgets in-place without calling `Activity.recreate()` or snapping back to Classic Home; active widget page is also preserved across genuine recreates.
  - `image` widgets accept optional `refreshSec` (5–3600 s) for periodic in-place cache-busted snapshot reloads.
  - New opt-in `screensaver.mode = "url"` (`screensaver.url`) renders a LAN/tailnet dashboard URL in the isolated `:saver` WebView process and dismisses on any remote keypress.

### Community PRs & Fixes
- **Tizen & webOS** (thanks @marsmensch, PRs #211–#217):
  - Restored TV dock tile, hid LG-only controls on Tizen, and displayed HDMI `editName` labels (#211).
  - Chromium M76 CSS fallbacks, Night Dim (22:00–07:00) parity, and `OMARCHY_DEFAULTS` hook (#212).
  - Offline mode egress gate, Pulse hub backoff, DOM-XSS & hub URL validation, and `config.xml` build verification (#213).
  - Standalone Home Assistant Home Grid layouts, local webhook shortcuts, and Test Hub diagnostics (#214).
  - Localized remaining All Settings labels across all 23 languages (#215).
  - Configurable `dockVisibleCount`, `brand-*` tile classes, and tightened CSS sanitization for custom tile styles (#216).
  - Optional `OMARCHY_THEMES` filter in `tizen/build-wgt.py` for faster local builds (#217).
- **Prometheus widget pack** (thanks @tolixx, PR #219, closes #218):
  - Preserves commas inside PromQL `{...}`, `(...)`, `[...]` and quotes; supports spaces in labels; reports HTTP 400/422 per slot without marking the server unreachable; names multi-series rows by differing labels.
- **Screensaver status fix** (#208): returning to Home (`setHomeVisible(true)`) clears any stuck `screensaver: true` flag in `/v1/status` and `/v1/state`.
- **Audit & Tested TVs** (#209, #191): removed leftover default weather city placeholder in webOS/Tizen UI; added Samsung UN58NU710D (Tizen 4.0, @PaulzePirate) and Sony Bravia 4K 2015 (Android 7.0, @mrjbj) to Tested TVs and documented Tizen 4.0 error 118012 workaround.

## [2.26.1] — 2026-12-26 (`versionCode 40`; Android TV launcher, LG webOS, Samsung Tizen, the Omarchy Link plugin and `omarchy-tv`; Hisense VIDAA experimental)

Two targeted fixes following `2.26.0`: PIN dialog keyboard reachability on Android TV, and removing SpaceX footage from the bundled packages in favour of commit-pinned on-demand download.

### Fixed

- **Guest/kids profile and kiosk/show mode PIN dialog on TV**: the PIN dialog now positions itself at the top of the screen above the numeric keyboard (`Gravity.TOP` + `SOFT_INPUT_ADJUST_RESIZE` + `IME_FLAG_NO_EXTRACT_UI`) so the **OK** button stays visible while typing, and pressing the remote's **Enter** / **Numpad Enter** / **IME Done** key submits the PIN directly without needing to close the keyboard (verified on the Android 7.1 / API 25 emulator; Sony Bravia live check pending install approval).

### Changed / Licensing

- **Tokyo Night liftoff intro downloaded on demand from official upstream (not redistributed)**: removed `wallpapers/tokyo-night/01-liftoff-sunset.mp4` and `01-liftoff-sunset-light.mp4` from the Android APK and all webOS/Tizen/VIDAA/companion bundles because they contain SpaceX launch footage whose redistribution licence is unclear (while the `omacom/omarchy-themes-intros` repo/editing by yamz8 & DHH is MIT and Tom Ballard's painting is included with permission). Instead, OmarchyTV fetches `tokyo-night/0-liftoff.mp4` on demand from the pinned upstream commit (`a7f0308770fadf596b48825e1c4b7b0e7f8f14c4`), verifies its hardcoded SHA-256 (`717633d219fc87e822ff79eec764ff82ecd8acf6dbb969a398a616c384f5de83`), and caches it locally on the TV. If the TV is offline, offline mode is on, the download or checksum fails, or the TV is a weak/low-RAM device (upstream has no `-light` copy), OmarchyTV silently shows Tom Ballard's bundled still wallpaper with no error.

## [2.26.0] — 2026-12-26 (`versionCode 39`; Android TV launcher, LG webOS, Samsung Tizen, the Omarchy Link plugin and `omarchy-tv`; Hisense VIDAA experimental)

Unofficial, built on [Omarchy](https://omarchy.org) by DHH. Stability fixes (including Android 7 `SafeToast` and weak-TV Cumulus light loops), experimental Fire TV support from @GrendelRTG, twelve official Omarchy animated theme loops plus the Tokyo Night liftoff intro, Android TV visual polish (fast boot animation and blurred panels), PC-to-TV workflows over encrypted Omarchy Link, guest/kids profiles, kiosk/show mode, and opt-in scenes, monitoring widget packs, and LAN phone presence. **Every new optional feature is off by default.**

Tested on a real Sony Bravia Android TV (`blurPanels`, `fastBootAnim` auto-skipped on low-RAM hardware, kids profile, guest profile with PIN, kiosk slideshow and app mode, `pcRemote` toggle), the Android 7.1 (API 25) and Android 9 (API 28) TV emulators, and the webOS, Tizen, VIDAA, companion, `omarchy-link`, `omarchy-tv`, and Homewatch test suites. The external integrations (Philips Hue scenes, Prometheus / HTTP / Zabbix monitoring packs, and LAN phone presence) are tested against local mocks; PC-side Link commands are unit-tested and ready for live PC pairing. Reports and ideas are always welcome as [GitHub issues](https://github.com/piermark/omarchytv/issues).

### Fixed

- **Android 7.0/7.1 toast crash (`BadTokenException` in `Toast$TN.handleShow`)**: added `SafeToast`, routing Android 7 notices to a non-focusable in-app themed banner and catching `BadTokenException` on all versions without proxying the global `WindowManager` (verified on the Android 7.1 / API 25 emulator).
- **Cumulus animated wallpapers on 1–2 GB TVs**: added 540p/15fps `-light.mp4` copies for all four Cumulus clips so weak TVs animate them instead of falling back to a still image.
- **Mobile companion web launcher sync**: `mobile-companion/sync-webtv.py` now generates `mobile-companion/app/src/main/assets/webtv/` at build time from `webos/app/` (injecting `vidaa-shim.js` like `vidaa/build-tar.py`), with a drift test (`mobile-companion/test_webtv_sync.py`) that fails if they diverge.
- **Guest/kids profile and kiosk/show mode orientation on TV**: forced landscape orientation on the guest/kids profile and kiosk/show mode screens so Android TV never rotates them to portrait.

### Experimental

- **Fire TV support (EXPERIMENTAL, [#187](https://github.com/piermark/omarchytv/pull/187) / [#58](https://github.com/piermark/omarchytv/issues/58) — Matt Barr / @GrendelRTG)**: `HomeOverride` now moves OmarchyTV's existing task to the front (~1 s Home return on Fire OS without the 5 s background-start hold), keeps `android.settings.*` open, adds opt-in `READ_LOGS` detection for Home from inside Fire TV Settings, and adds `"fireButtons"` remapping for partner remote buttons. Marked experimental until validated by Fire TV owners.

### Added (all opt-in, off by default)

- **Open clipboard URL on TV (`omarchy-link tv open [URL]`)**: sends a copied YouTube, video or web URL from the PC clipboard to the paired TV over encrypted Link.
- **PC keyboard to TV text fields (`omarchy-link tv type`, `POST /v1/remote/text`)**: types text from the PC into the currently focused TV text field (OmarchyTV dialogs or other apps via the opt-in AccessibilityService).
- **Screenshot to TV (`omarchy-link tv screenshot [--region]`)**: captures the PC screen or selected Wayland region (`grim`/`slurp`), displays it fullscreen on the TV over encrypted Link, and removes the temporary file.
- **TV and PC lock together (`omarchy-link tv lock-sync`)**: on hyprlock/suspend puts the TV into the screensaver and restores the previous TV state on unlock.
- **Read-only PC terminal on the TV (`omarchy-link tv term`)**: streams a manually started PC command's text output in large theme-coloured monospace type to the paired TV with a visible PC indicator (Waybar JSON + desktop notification); strictly read-only and stops automatically when the command exits.
- **The TV as a dotfile (`omarchy-link tv config edit`)**: opens the TV's settings in `$EDITOR` with pairing tokens, API keys and secrets stripped out and preserved automatically on save; validates JSON/types with exact line numbers and keeps the previous config on error.
- **Omarchy release night (`omarchy-link tv release`)**: politely checks `basecamp/omarchy` GitHub releases with ETag/TTL caching (completely skipped in offline mode), shows a launch card with release notes on the TV, offers `omarchy-update` manually (never automatic), and celebrates or alarms on the TV after the update.
- **Omarchy-style fast boot animation (`"fastBootAnim": true`)**: terminal lines scroll and the unified pointed-V logo builds in under 2 seconds; skipped in light mode and on weak TVs (Android).
- **Blurred wallpaper behind tiled panels (`"blurPanels": true`)**: pre-blurs a downscaled wallpaper copy once on theme/wallpaper change (never per frame); off in light mode (Android).
- **Jade Horse "Carved Jade Horse" animated intro** (Android TV and LG webOS): the Omarchy intro for the bundled `02-carved-jade-horse` wallpaper (`omacom/omarchy-themes-intros`, MIT, (c) David Heinemeier Hansson) plays once when that wallpaper is shown, like the Cumulus and Last Horizon intros, and keeps moving only with "Always-animated wallpaper" or the opt-in moving theme wallpapers. A 960x540, 15 fps `-light` copy is used on weak TVs. H.264 1280x720 (386 KB) and 960x540 (214 KB).
- **Omarchy animated theme loops** (Android TV, LG webOS, Samsung Tizen, VIDAA): 11 loops from `omacom/omarchy-themes-loops` (MIT, (c) David Heinemeier Hansson) are bundled next to a still taken from each loop: Retro 82 "The Forgotten Boat" (upstream Afterglow), Catppuccin Latte "Color Fade", Catppuccin "Totoro", Ethereal "Cosmic", Hackerman "Synth Scape", Lumon "United in Severance", Lupine "Cherry Blossom Bokeh", Nord "City View", Ristretto "Launch", Vantablack "Dot Hands" and White "White". They are added after each theme's existing wallpaper, so the default wallpaper does not change. Like the Cumulus and Jade Horse intros, a loop plays once when its wallpaper is shown and keeps moving only with "Always-animated wallpaper" or the opt-in moving theme wallpapers. Weak TVs use the 960x540, 15 fps `-light` copy. Last Horizon "Eyes Wide" was already bundled.
- **Tokyo Night liftoff intro** (Android TV, LG webOS, Samsung Tizen, VIDAA): the Omarchy Tokyo Night `0-liftoff` intro plays once when the `01-liftoff-sunset` wallpaper is shown, like the Cumulus and Jade Horse intros, and keeps moving only with "Always-animated wallpaper" or the opt-in moving theme wallpapers. Weak TVs use the 960x540, 15 fps `-light` copy. Intro by yamz8 (z8), from `omacom/omarchy-themes-intros` (PR #4, MIT, (c) David Heinemeier Hansson); liftoff painting by Tom Ballard (included with permission); launch footage: SpaceX.
- **Scenes as text files (`omarchy-link scenes run NAME`)**: TOML or JSON scenes in `~/.config/omarchy-tv/scenes/` set the TV state (open a screen, launch an app, send a remote key, run a scene saved on the TV) and optionally Philips Hue lights/groups through the bridge's local HTTP API (stdlib only, LAN addresses only; tested with mocks). The Hue bridge address and key live in the separate owner-only `~/.config/omarchy-link/secrets.json`, never in a scene file or logs. Off by default (`omarchy-link scenes on`); `--dry-run` shows the steps without sending anything.
- **Monitoring wall widget packs (`omarchy-link monitor install`)**: three bundled widget packs for a monitoring wall on the TV: generic Prometheus instant queries (`prometheus`), simple HTTP up/down checks of home servers (`http-check`), and generic Zabbix through its JSON-RPC API (`zabbix`: `problem.get` with counts by severity and hosts up/down; tested with mocks). Stdlib only. The Zabbix API token and an optional Prometheus bearer token are read from the separate owner-only `~/.config/omarchy-link/secrets.json`, never from the editable config or a recipe, and never logged. Off by default (`omarchy-link monitor on`).
- **TV remote controls the PC (`omarchy-link pc-remote on`, TV `"pcRemote": true`)**: in PC control mode (toggle with Up Up Down on the remote; a "PC CONTROL" badge shows it) the D-pad, OK, Back and media keys are forwarded over Omarchy Link to the paired PC, which drives mpv through its JSON IPC socket and Hyprland through `hyprctl dispatch` from fixed action tables only. The PC acts only on keys in its allowlist (`pc_remote.allow`). Off by default on both sides (Android).
- **Guest and kids profile (TV `"guestProfile"`)**: while on, the TV shows only the apps listed in `allowedApps`, with no Settings or menu access; Back does not leave it. Leaving needs the PIN when one is set (kept only as a salted SHA-256 `pinHash`), otherwise the key combo Left Right Left Right. `"profile"`: `guest` or `kids`. Off by default (Android).
- **Show / kiosk mode (TV `"kiosk"`)**: locks the TV to one app (`"mode": "app"`), one web page (`"page"`, http/https only) or a wallpaper slideshow (`"slideshow"`) until exited with the PIN when one is set (salted SHA-256 `pinHash`) or the key combo Up Down Up Down; Back never leaves it. Off by default (Android).
- **Phone presence on the LAN (`omarchy-link presence watch`)**: watches one configured phone on the home LAN through the kernel neighbour table (ARP) and ping, with no cloud, and runs a scene from `~/.config/omarchy-tv/scenes/` when the phone arrives or leaves (leaving needs a few misses in a row; tested with mocks). Only LAN addresses are checked. Off by default (`omarchy-link presence on`).

## [2.25.0] — 2026-12-26 (`versionCode 36`; Android TV launcher, LG webOS, Samsung Tizen, the Omarchy Link plugin and `omarchy-tv`; Hisense VIDAA experimental)

Unofficial, built on [Omarchy](https://omarchy.org) by DHH. Nine community PRs merged, six open issues resolved,
Omarchy 4.6 MIT ports, moving theme wallpapers, visual polish across every platform, and a wave of opt-in features.
**Every new optional feature is off by default**, except automatic light mode, which is **on by default on 1 GB /
low-RAM TVs only** (bigger TVs are unchanged). Tested on a real Sony Bravia Android TV, the Android TV emulator,
webOS/Tizen/VIDAA test suites, and the `omarchy-link` PC plugin suite. Reports and ideas are always welcome as
[GitHub issues](https://github.com/piermark/omarchytv/issues).

### Added

- **Remote-controlled subtitle styling during Android TV casts**
  ([#206](https://github.com/piermark/omarchytv/pull/206), closes
  [#205](https://github.com/piermark/omarchytv/issues/205), thanks @smeshny): adjust subtitle text size, colour,
  background, opacity, and position with live preview and reversible reset using the TV remote, localized across
  Android TV locales, with playback controls kept clear of captions.
- **Radiomarchy station picker** ([#203](https://github.com/piermark/omarchytv/pull/203), fixes
  [#202](https://github.com/piermark/omarchytv/issues/202), thanks @RuneStone0): pick from Omarchy Radio, public
  presets, or your own custom stations right from the remote.
- **TV tile input picker** ([#204](https://github.com/piermark/omarchytv/issues/204), reported by @wielorzeczownik):
  let the TV tile open a chosen HDMI input (Live TV by default) on Android TV, LG webOS, Samsung Tizen, and Hisense
  VIDAA.
- **Moving theme wallpapers** (opt-in, off by default): Omarchy 4.6-style animated theme loops (including Last Horizon
  *01-eyes-wide*, original artwork by Erik Johansson @erikrjohansson, included with permission), extended across themes
  and automatically turned off in light mode or on low-RAM TVs. Tested on Sony Bravia with 0 dropped frames.
- **Omarchy 4.6 MIT ports**: menu search priority tie-breaking ported from `omacom/omarchy` #21612 (David Heinemeier
  Hansson, @dhh, MIT) so important menu entries win search ties, plus opt-in local/tailnet open-model support (off by
  default).
- **Automatic light mode for 1 GB TVs**: on by default and automatic only on low-RAM TVs (≤1.2 GB RAM or Android
  `isLowRamDevice`); bigger TVs are unchanged, and turning it off in Settings keeps it off.
- **Custom event countdown** (opt-in, off by default): count down to any custom event via voice, text, or Settings,
  reusing the New Year countdown view.
- **Curated community widget gallery** (opt-in, off by default): browse and install community widgets with pinned
  SHA-256 verification.
- **QR codes everywhere** (opt-in, off by default): phone pairing, theme sharing, guest Wi-Fi, and pre-filled GitHub
  issue QR codes.
- **TV diagnostics to PC & `omarchy-link doctor`** (opt-in, off by default): send redacted TV diagnostics to your
  paired PC over `omarchy-link`, plus a read-only `omarchy-link doctor` command to check pairing, Hyprland style, and
  TV mode keys.
- **Morning briefing CLI** (opt-in, off by default): `omarchy-link briefing` prepares and pushes a morning briefing
  to the TV's v2.22 Studio.
- **PC agent notice on Home** (opt-in, off by default): show a Home notice when a PC agent finishes, fails, or needs
  input.
- **On-air indicator** (opt-in, off by default): detect PC mic/webcam activity via PipeWire and show a TV banner (with
  optional Hue red light).
- **Night dim** (opt-in, off by default): dim the Home automatically between 22:00 and 07:00.
- **OLED panel care** (opt-in, off by default): periodic pixel shift and earlier screensaver.

### Changed & Polished

- **Omarchy small logo in the top bar**: the top-left menu button now uses Omarchy's small logo (MIT, David Heinemeier
  Hansson) tinted in the active theme colour on Android TV, LG webOS, Samsung Tizen, Hisense VIDAA, and the mobile
  companion's embedded web launcher.
- **Unified `OMARCHY TV` logo**: the pointed-V Home art is now used consistently across Home and the ASCII
  screensaver on every platform.
- **TV-distance & theme polish**: 170 ms eased workspace transitions (auto-off in light mode / low-RAM), glowing
  theme-colour focus ring with subtle tile scale-up, app-controlled dialogs, text inputs and toasts styled in the
  active theme, themed initial badges for tiles without a logo, minimum 15sp text size for viewing distance, and WCAG
  AA contrast on light themes.
- **Unpaired PC notice**: when no PC is paired, Home shows a single pairing QR notice and hides PC-only tiles.
- **Tizen 4.0 sideloading docs** ([#188](https://github.com/piermark/omarchytv/pull/188), thanks @tommygerry):
  hardware DUID (`0 getduid`) and sideloading lessons verified on Samsung The Frame (UE49LS03N).

### Fixed

- **`omarchy-link tv-keys` on Omarchy 4.6** ([#193](https://github.com/piermark/omarchytv/issues/193), reported by
  @mrjbj): auto-detects `hyprland.lua` so `Super+Alt+T` keybinds activate properly.
- **Pulse CPU widget on Android 9+** ([#195](https://github.com/piermark/omarchytv/issues/195), reported by
  @mikegrayton): falls back to loadavg/self ticks when `/proc/stat` is blocked instead of reporting 100%.
- **Aquarium screensaver audio** ([#201](https://github.com/piermark/omarchytv/pull/201), fixes
  [#200](https://github.com/piermark/omarchytv/issues/200), thanks @RuneStone0): keeps the aquarium synth silent while
  music is already playing.
- **AI credits on PCs without every agent** ([#199](https://github.com/piermark/omarchytv/pull/199), thanks
  @andersonleite): leaves out agents that are not set up on the PC.
- **Clean MCP stdio before pairing** ([#194](https://github.com/piermark/omarchytv/pull/194), thanks @chrisohearn):
  keeps `gum` diagnostics off MCP stdout when unpaired.
- **Launcher & PC agent monitor performance** ([#196](https://github.com/piermark/omarchytv/pull/196),
  [#197](https://github.com/piermark/omarchytv/pull/197), [#198](https://github.com/piermark/omarchytv/pull/198), thanks
  @chrisohearn): lazy WebView creation and clean detach in `TteSaver`, fewer redundant Link keep-alive starts and
  Home resume rewrites, and a faster PC agent monitor (partial-index T3 query, cached discovery/parses, calmer idle
  loop).
- **Theme loop stability**: avoid removing the video view from its own frame callback when a TV is too slow.
- **Locale-safe HDMI matching**: match HDMI labels with the root locale so Turkish does not add HDMI twice.
- **`omarchy-link` config**: restored `Pairing.set_tv` and `Pairing.forget` in `config.py`.

## [2.24.0] — 2026-12-10 (`versionCode 35`; Android TV launcher, LG webOS, Samsung Tizen, the Omarchy Link plugin and the `omarchy-tv` command 2.24.0; Hisense VIDAA experimental)

The end-of-year release: build the TV by talking, open widgets, AI themes, OmarchyTV Wrapped, the New Year countdown,
a winter screensaver pack, an offline mode and WireGuard. **Every new feature is off by default** (except Wrapped's
own counters, which never leave the TV); turn on what you like.

### Added

- **Build the TV by talking** ([docs/AI-MAKER.md](docs/AI-MAKER.md), `omarchy-link maker on`). Say *"make me a widget
  with the weather in Rome"*, *"bigger"*, *"undo"* on the remote; your PC's AI writes a small recipe (data, never
  code), the PC fetches the numbers, and the widget appears on the Home. Every new website is approved on the TV once.
- **AI themes, everywhere at once.** *"A cyberpunk theme in the rain"* or *"a theme from this photo"*: a checked
  palette (readable text), a wallpaper drawn on the PC, a Pulse scene, applied to the TV, the Omarchy desktop and the
  room's lights together, with undo. A named installed theme is used as it is.
- **Open widgets: widget packs** ([docs/WIDGET-PACKS.md](docs/WIDGET-PACKS.md)). Anyone can publish a data source or a
  ready-made widget, in any language: `omarchy-link widgets install | add | list | remove`, and share widgets as files
  with `widgets export | import`. The AI maker can use installed packs by name. Example pack: `github-repo`.
- **OmarchyTV Wrapped** (Settings › Screensaver › OmarchyTV Wrapped, `omarchy-link wrapped show | card`). The year in a
  few slides, computed on the TV: the apps you used most (Android's own usage stats, when OmarchyTV has usage access),
  hours of Pulse and screensaver, your theme, casts, Radiomarchy songs and agent questions. These counters start with
  2.24, stay on the TV and are on by default (Settings › Screensaver › *Wrapped: keep this year's summary* turns
  them off). The last card has a QR code: scan it with your phone and X opens with your summary ready to post.
  `omarchy-link wrapped card` saves a share card (PNG) in the theme's colours. Nothing
  leaves the TV unless your paired PC asks.
- **New Year countdown** (`omarchy-link newyear on`, or Settings › Screensaver on the TV). The last minute counted on
  the TV (the last ten seconds read aloud), then fireworks in the theme's colours, "Happy 2027!", and the lights flash
  along when Ambilight / lights are on. Each TV counts to its own local midnight (a PC in another time zone does not move it). The same
  countdown, small, sits in the Omarchy bar from 26 December.
  `omarchy-link newyear test` plays it now.
- **Winter screensaver pack**: *Winter · Snowfall*, *Winter · Aurora*, *Winter · Village*, drawn natively in the
  theme's colours (they follow your PC's Omarchy theme), light on 1-2 GB TVs.
- **Offline mode** (TV: Settings › Connect Omarchy Linux; PC: `omarchy-link offline on`). OmarchyTV and omarchy-link
  reach nothing outside the house; the AI uses only local models. See [docs/WIREGUARD.md](docs/WIREGUARD.md#offline-mode).
- **WireGuard, first class** ([docs/WIREGUARD.md](docs/WIREGUARD.md), `omarchy-link wireguard on`): reach the TV
  through your own WireGuard tunnel home, as well as over Tailscale. The TV accepts the tunnel's private networks only after
  you turn *Allow WireGuard networks* on, on the TV.
- **Hisense VIDAA, experimental** ([vidaa/README.md](vidaa/README.md), #179, port by @Egly443). Your PC serves the
  app (`omarchy-tv webos-serve --tv-app omarchytv-vidaa-<ver>.tar.gz`) and the TV's browser opens
  `http://<PC>:8765/tv/`: nothing changes on the TV. Pointer remote, no launch of the TV's own apps, no update via PC.
  The community method that installs it on the TV itself (it changes a firmware service) is in
  `vidaa/INSTALL-VIDAA-ADVANCED.md`, experimental and at your own risk.
- **Hide the Home app bar** (`homeWidgets.apps`, #181, thanks @AGA-Imports).
- **Apps without a TV banner show their icon** on the Home row, with their name under it (#184, thanks @ballrune).

### Security (the audit follow-up)

- **The LG/Samsung bridge (`omarchy-tv webos-serve`) no longer listens on every interface.** By default it binds to
  127.0.0.1, the PC's LAN address and, only with the `tailscale` switch on, the tailnet address. `--bind` still
  overrides it.
- **The bridge no longer answers every website (CORS `*`).** It accepts the TV apps (`null`, `file://`, `app://`), pages
  on localhost and on the LAN, and callers that send no Origin. A request from any other website gets
  `403 forbidden_origin`.
- **Mobile companion**: Android backup is off (`allowBackup="false"`), and there is no built-in default secret. The app
  asks for the TV's pairing secret or PIN before it sends anything; a saved old default is cleared.
- **Launcher (Link)**: the replay cache keeps each nonce for its lifetime (4 min), up to 50,000, instead of a fixed cap
  of 20,000; when it is full the TV answers `503 busy` instead of forgetting nonces early.

### Fixed

- **`tv_get_state` after a cast** ([#183](https://github.com/piermark/omarchytv/issues/183)): no more "Player is
  accessed on the wrong thread" until a restart. While the cast player or another app is in front, `screen` is `app`
  (not `unknown`); the cast reports `app.source: "cast"` and `nowPlaying` with `source: "cast"`.
- **The Pulse screensaver clock follows the TV's 12/24-hour setting**
  ([#182](https://github.com/piermark/omarchytv/issues/182)).
- **The `ai credits · pc` card no longer overlaps widget pages**
  ([#192](https://github.com/piermark/omarchytv/issues/192)).
- **Android 7: the OmarchyTV logo on the Home is straight again.** The system monospace font has no block characters,
  so the logo was drawn with a fallback font of another width and looked slanted; Android 7 and older now load the
  bundled CaskaydiaMono, like Android 8+.

- Native Home: an empty native AI pane no longer hides the AI credits of a paired PC, and Down from the AI box reaches
  Deploys (#190, thanks @chrisohearn).

### API

- `GET` / `PUT /v1/link/wireguard`, `POST /v1/newyear {inMs}`, `GET /v1/wrapped`, `POST /v1/wrapped/show` (paired PC);
  settings `screensaver.pulseScene`, `newYear`, `wrapped` in `/v1/settings`.

## [2.23.2] — 2026-12-03 (`versionCode 34`; Android TV launcher and the Omarchy Link plugin 2.23.2; webOS, Tizen and the `omarchy-tv` command's version stay 2.23.0)

Security release. It completes the Omarchy plugin marketplace security review
([#16147](https://github.com/omacom/omarchy-plugin-marketplace/issues/16147)): after 2.23.1 the control messages and
uploads were encrypted, but the PC could still serve a media file to the TV over plain HTTP by default. Now it never
does unless you turn that on. The plugin carries the fix and works with the 2.23.1 launcher; the 2.23.2 launcher only
adds a clearer message (below), so update both when you can.

### Security

- **A file the TV asks for (Cinemarchy › PC folders) is delivered encrypted, or declined.** Until now the PC served
  such a file over plain HTTP whenever it was larger than 8 MiB, or the TV had no upload capability. Now every file up
  to the TV's upload limit (64 MiB) goes as the encrypted `A256GCM-STREAM` upload and plays from the TV's disk; a bigger
  file is declined and Cinemarchy's list says why.
- **Unencrypted serving exists only as an opt-in of the PC user**: `"castServe": true` in `config.json` or `--serve`.
  It covers a file too big to upload, `cast --screen` (the screen mirror, a live stream), `omarchy-link console` and
  `omarchy-tv send`'s big files and local subtitles. Off by default, documented as unencrypted, and nothing the TV
  sends can enable it. The plugin fails closed: the server classes refuse to start without the explicit opt-in.
- **The LG/Samsung bridge (`omarchy-tv webos-serve`) serves no media unless the PC user allows it.** Its Cinemarchy
  routes (`/v1/media/list`, `/f/`, `/s/`) are plain HTTP, and webOS/Tizen cannot do Link's encryption, so they answer
  `403 plaintext_off` (shown in the TV's list) unless `"castServe": true`. Same single switch. No change to the webOS
  or Tizen apps was needed.
- Consequence to know: screen mirroring (including the bar's Mirror button) and `console` now do nothing, with a clear
  message, until `castServe` is turned on. Files above 64 MiB are declined by default.

### Changed

- **Android launcher**: when the PC declines a file, Cinemarchy's `[!]` row shows the whole reason (it was clipped to 24
  characters) and a second line (`errorDetail`). The decline works on launcher 2.23.1 too, with a shorter title.

### Omarchy Link plugin update (3 December 2026, plugin only, same version number)

A follow-up review of the marketplace ([#16147](https://github.com/omacom/omarchy-plugin-marketplace/issues/16147))
asked for sender-side limits on the encrypted upload. The plugin tarballs of this release were rebuilt with the fix;
the launcher, the `v2.23.2` tag and the APK are unchanged and no new version number was needed.

- **The PC bounds its own uploads.** A file is `stat()`ed before any byte is read and is sent only if it fits
  `min(64 MiB, what the TV's upload limit allows)`; otherwise it is declined with a reason, whatever the TV claims to
  accept. The TV's limit counts the 16-byte tag of each 64 KiB chunk, so a file a few KiB under 64 MiB may now be
  declined by the PC instead of being refused by the TV after the transfer.
- **One encrypted upload at a time** per plugin process: a second request is declined at once ("busy"), never queued
  or buffered, and the TV can have at most four `media_play` requests in flight.
- **No more whole-file buffering.** The file is hashed and encrypted from disk in 64 KiB `A256GCM-STREAM` chunks, so
  memory stays at about one chunk for any size (tested with a 48 MiB sparse file). The wire format is unchanged: it
  works with launchers 2.23.1 and 2.23.2. Text cards read at most 32 KiB of a file.

### Compatibility

- Plugin 2.23.2 with a 2.23.1 launcher: everything works (uploads are the same encrypted stream); a declined file shows a short title only.
- Launcher 2.23.2 with a 2.23.1 plugin: unchanged behaviour (the plugin still serves large files in plaintext, so update the plugin).

## [2.23.1] — 2026-12-03 (`versionCode 33`; Android TV launcher and the Omarchy Link plugin 2.23.1; webOS, Tizen and `omarchy-tv` stay 2.23.0)

Security release. It brings the Omarchy Link plugin in line with the security review of the Omarchy plugin marketplace
([#16147](https://github.com/omacom/omarchy-plugin-marketplace/issues/16147)): encryption is mandatory, file and theme uploads are encrypted, and the plugin's runtime directory
is safe. The launcher and the plugin change together, so **update the TV and the plugin together** (TV first).

### Security

- **Everything the PC sends to the TV is encrypted, and it is no longer optional.** The Omarchy Link plugin used
  AES-256-GCM only when the TV advertised it, left file uploads (cast files, theme ZIPs) signed but not encrypted
  (2.23.0), and sent event frames with an HMAC only. Now `python-cryptography` is required, there is no plaintext
  fallback and no `OMARCHY_LINK_ENCRYPT=0`, uploads go as authenticated 64 KiB AES-GCM chunks
  (`X-OTV-Enc: A256GCM-STREAM`, streamed to disk on the TV with bounded memory) and event frames are encrypted both
  ways. A TV that cannot decrypt is refused, not downgraded. Request paths, headers, sizes and timing are still
  visible on the LAN and there is no TLS; PROTOCOL.md §5.1 and §9 say exactly what is and is not covered.
- **The launcher decrypts those uploads and events** (new capabilities `enc-a256gcm-stream` and `enc-ws`). This is the
  real fix for the `415` of 2.13 to 2.22, replacing the 2.23.0 workaround. A launcher still serves signed
  requests that carry no `X-OTV-Enc` (the phone companion, third-party clients) and the 2.12 event frames of older
  plugins.
- **The pairing token is no longer a Bearer credential on `/mcp` and `/v1/mcp`.** It is the link's HMAC and
  encryption key and had no nonce or timestamp there. Use an app token (`omarchy-link token add NAME --scope
  read|notify|control`, revocable) or the paired PC's signed request (`omarchy-link mcp` already does).
- **The plugin's runtime directory fails closed**: created 0700, checked with `lstat` (a real directory, yours, not a
  symlink), tightened through an `O_NOFOLLOW` descriptor; `$XDG_RUNTIME_DIR` is used only when it is absolute, real,
  yours and 0700. Otherwise nothing is written and the command says why.

### Fixed

- **Omarchy Link popup**: the Remote tab no longer runs past the bottom of the card; the content scrolls (#180,
  thanks to @ozz1ee-dev for the diagnosis and the fix).

### Compatibility

- Update the TV and the plugin together: the review fixes (#16147) need both sides.
- Plugin 2.23.1 with a launcher older than 2.23.1: REST calls work from 2.13 on; cast files, theme ZIPs and the event
  socket are refused with "update the TV to 2.23.1" (never sent in the clear). Before 2.13 nothing works.
- Launcher 2.23.1 with a plugin from 2.12 to 2.23.0: unchanged.

## [2.23.0] — 2026-11-28 (`versionCode 32`; webOS 2.23.0, Tizen 2.23.0, PC plugins 2.23.0)

### The bar becomes the TV's remote

- **Arrows and OK on the whole TV** (Android 13+, the OmarchyTV remote service), the TV's settings and quick
  settings, **blank the screen** (not standby), the **TV's own microphone** from the PC (the words go to the ask).
- **Channels and inputs**: channel up / down and by number on TVs with a tuner (allow "Channels for the PC" in
  Settings › PC link), HDMI and other passthrough inputs. The **lights hub**: its status and "Paint now".
- **LG and Samsung: the TV's own remote.** `omarchy-tv native pair --lg | --samsung HOST` once (answer the TV's
  prompt), then the bar's Remote and Apps tabs drive the TV itself: arrows and OK in every app, volume, channels,
  number keys, other apps, typing into its search fields. The pairing secret and the pinned TV certificate stay in a
  0600 file on the PC.
- **TV mode**: SUPER+ALT+T and the PC keyboard is the remote until Esc (`omarchy-link tv-keys install --apply`).
- **Tell the TV**: "metti Netflix e abbassa le luci" becomes a plan you see before it runs; plain words work
  without an AI, the PC's AI plans the rest, and it can only use the remote's steps (never power).
- **Macros**: Cinema, Night, Party, Pause all and your own, one click in the bar or `omarchy-link macro run`.
- **Agents drive the TV**: MCP `tv_remote_steps`, `tv_macro_run` (control), `tv_remote_plan`, `tv_macro_list` (read).
- **Camera from the PC**: the webcam and microphone in an OmarchyTV call screen (Screen › Camera on the TV,
  `omarchy-link camera`). WebRTC straight from the PC's browser to the TV on the LAN, never recorded; the TV asks
  every call (Don't allow has the focus) and shows a red badge while it runs. Other TV apps do not see it.
- **More AIs**: Gemini, Hermes and Ollama bots in the GrokBot Office (no key, on the tools set up on the PC), on
  Android and webOS; DeepSeek and OpenRouter as ask entries of their own.
- `omarchy-tv adb-key`: one key over ADB, advanced and opt-in (CLI only).

### Fixed

- **Casting a photo or a file, and pushing a theme ZIP, failed on TVs with encryption on** (415, since 2.13): the PC
  sealed those uploads, but the TV writes them to disk as they arrive and never decrypts them. They now go signed,
  not sealed; everything else stays encrypted. PC side only: works with every OmarchyTV version.
- **Bar widget remote**: with MIC, SET and BLANK the top row had seven keys and ran off both sides of the remote;
  they now sit on a second row, and the four rockers (VOL, play, TRK, CH) fit the remote's width.
- **Home: the weather card is centred with Racing off** and the PC and Mac panels use aligned labels and the theme
  colours (#177, thanks to Chris OHearn, @chrisohearn).

### Protocol

`POST /v1/assistant/listen`, `GET /v1/lights`, `POST /v1/lights/push`, `GET/POST /v1/tv/channels|channel`,
`GET/POST /v1/tv/inputs|input`, `POST /v1/rtc`, `GET /v1/rtc`, `POST /v1/rtc/hangup`; keys `up` … `select`,
`settings`, `notifications`, `sleep_lock`; capabilities `lights`, `assistant:listen`, `tv:channels`, `tv:inputs`,
`media:camera-in`. The bridge: `/v1/native/*`. See `pc-plugin/omarchy-link/docs/PROTOCOL.md`.

## [2.22.0] — 2026-11-25 (`versionCode 31`; webOS 2.22.0, Tizen 2.22.0, PC plugins 2.22.0)

### The TV that runs your AI

- **AI LIVE, your agents as a TV broadcast**: Settings › Grok Bot & AI › AI LIVE (or `tv_open live`). The ● LIVE
  bug, the channel logo and the clock, the studios strip, one agent on camera (its avatar, what it does, the progress,
  the preview of its work on the studio monitor), a news lower third at every cut, the red BREAKING banner when an
  agent waits for your yes (OK opens its question), the NEWS ticker. The director cuts every 12 s to the next agent
  that is working; LEFT / RIGHT change camera. It goes on air by itself: every agent the PC's agent monitor reports
  (Claude Code, Codex, Grok, Hermes, Gemini, T3 Code, already redacted on the PC) is on it with its current step,
  and agents can say more with `tv_live_update` (a line, a progress, a preview). `POST/GET /v1/live`, `tv_live`.
- **See the work before you approve it**: a question can carry a preview (`/v1/ask` `preview`, or the agent's last
  `tv_live_update`): an image (https or LAN), a diff, a text or a few numbers, shown in the question dialog.
- **The night shift, the TV as a night worker**: an agent starts a shift (`tv_shift_start`: the tasks, the end, the
  wake-up time). All night the TV stays silent: notes go to the diary, nothing rings or speaks. Agents write the
  diary (`tv_shift_log`: ok / fail / info) and leave anything risky (push, merge, post, payment) for the morning
  (`tv_shift_queue`, then `tv_shift_decision`): only you answer it, on the TV (Deny has the focus, Approve waits
  1.5 s); there is no way to answer from the network. In the morning the TV opens the Night shift page (an alarm
  clock where exact alarms are allowed, otherwise the first Home after the wake-up time).
- **The VCR is back**: the night plays back like a tape (Night shift › Replay of the night, or `tv_open replay`),
  with the VCR's on-screen display (PLAY, ×2, ×4, PAUSE, STOP and the recording's date and time), the timeline with
  its highlights (failures in red, steps left for the morning in yellow), LEFT / RIGHT from one highlight to the
  next, and at the end the decisions that wait.
- **Talk to your agents**: the remote's microphone in "> agents" as before, and now the phone: Settings › Grok Bot
  & AI › Talk from the phone shows a QR to the Talk tab of the web settings (on, and the browser allowed on the
  TV): say it with the phone keyboard's microphone, or hold to talk where the browser has dictation, only while held.
  The answer is read aloud on the TV (silent during a night shift) and goes on AI LIVE.
- **Skills from the community**: Settings › Grok Bot & AI › Skills. A skill is data, never code: widgets on a page
  of its own (the same checks as `tv_widget_create`), the permissions it asks for, and instructions for your agent.
  Installing shows the permissions in plain words (Cancel has the focus, Install waits 1.5 s); removing takes its
  widgets and its page away. Three to start: Night shift, Homelab dashboard, Movie night. New skills arrive by pull
  request in `launcher/app/src/main/assets/skills/` (`SkillsTest` checks them). Signatures come later.
  `/v1/skills`, `tv_skill_list`, `tv_skill_install` (asks you on the TV), `tv_skill_remove`.
- **The morning briefing**: before the morning an agent prepares the news (`tv_briefing_set`: up to 8 sections of
  short lines, such as what happened overnight, today's calendar, the weather and what waits for you, plus a text to
  read aloud) and the wake-up time. At that time AI LIVE goes on air with ◆ MORNING. It shows one section after
  another on the studio monitor and the lower third, with all the lines in the ticker, and reads the text aloud
  (silent with the notes' sound off). LEFT / RIGHT change section; `tv_briefing_show` puts it on air at once. After
  a night shift it opens over the shift's page. `GET/POST /v1/briefing`, `POST /v1/briefing/show`.
- **The agents' debate**: one question and up to four agents' answers side by side on AI LIVE (◆ DEBATE), each with
  its text and an optional preview. You pick the winner with the remote: LEFT / RIGHT choose, and OK only counts
  1.5 s after the last move. Only the TV picks; agents read the result with `tv_debate_result`. `tv_debate_start`,
  `tv_debate_post`, `/v1/debate`, `/v1/debate/{id}`.
- **Scenes the AI composes**: "movie night for two" becomes a short list of the TV's own tools: Home Assistant
  scenes, an app, the theme, the radio, a key, a page, a note, the screensaver (12 steps at most, nothing else). The
  TV shows the steps in plain words, Cancel has the focus, and Run / Save waits 1.5 s. A saved scene then runs at
  once with `tv_scene_run {name}`, and the agent sees each step's result and, for a failed step, why it failed.
  `tv_scene_run`, `tv_scene_save`, `tv_scene_list`, `tv_scene_result`, `/v1/scene/*`, `/v1/scenes`.
- **Televideo AI**: agents publish text pages on the TV, like the teletext of old: page 101-899, a title and up to
  22 lines of 40 characters in the seven teletext colours (`tv_teletext_publish`). Page 100 is the index, made by
  the TV. Type three digits to jump to a page; ▲ ▼ or CH+ / CH- move between pages, and the four colour keys work as
  fastext (red previous, green next, yellow index, blue the Guide). A page that is not there says so and goes back
  to the index. It opens from Settings › Grok Bot & AI, `tv_open teletext`, or the remote's TEXT key on the Home.
  `/v1/teletext`, `/v1/teletext/{101-899}`.
- **The agents' Guide**: the agents' work as a TV schedule. Each agent's programmes (`tv_guide_add`: what and when;
  `tv_guide_update`: on air, done, failed), the night shift and the morning briefing appear with the agent as the
  channel, ● ON AIR, NEXT, ✓ or ✗. OK on a programme on air opens AI LIVE; on the night shift, its page or replay;
  on the briefing, the briefing. Settings › Grok Bot & AI, `tv_open guide`, or the remote's GUIDE key on the Home.
  `/v1/guide`, `/v1/guide/{id}`.
- **AI LIVE in the corner while you watch** (Android TV 8+): Settings › Grok Bot & AI › AI LIVE in the corner, off
  by default; "questions", or "always" to also show the agent at work. A small card in the corner of the film
  (another app or the cast player) turns red when an agent waits for your yes. The film keeps playing and keeps
  the remote. When a question arrives, the card takes the remote for 15 s: OK opens the question, BACK leaves it for
  when you are back on the Home, and any other key gives the remote back to the film (that press is lost). It needs
  "Display over other apps": the TV asks for it, or `adb shell appops set com.omarchytv.home SYSTEM_ALERT_WINDOW
  allow`. Off on the Home, on the screensaver and during a night shift.
- **GrokBot Office is the control room**: in the Office, the red key goes on air (AI LIVE), the blue key plays the
  night back, the yellow key opens the skills.
- **On LG and Samsung too**, through the PC bridge (`omarchy-tv webos-serve`, `ai_bridge.py`, the same rules and
  answers): Omarchy menu › AI LIVE, Night shift (with its replay) and Skills. The morning page and an agent's skill
  question open by themselves; only the TV answers the queue and installs. AI LIVE goes on air by itself here too:
  while `webos-serve` runs and `omarchy-link agents on` is set, the PC's agent monitor (redacted) feeds the channel
  every 5 s. In the Office: red → AI LIVE, green → the night's replay, yellow → skills (blue stays the Companion's).
  The morning briefing (read aloud where the TV's browser can) and the debate (the owner's pick only from the TV,
  `/v1/tvstudio/*`) too, and Televideo AI and the Guide (Omarchy menu). The corner over a film is Android TV only:
  an LG or Samsung app cannot draw over other apps. Not on LG / Samsung in 2.22: talking from the phone and scenes (they need the TV's own
  tools).

### Home widgets and pages

- **Home widgets an agent can manage** (#157, first part): typed widgets with a place and a size on a 12 × 6 grid per
  page, created, updated, moved, resized and removed through `/v1/widgets/*` and the MCP tools `tv_widget_types`,
  `tv_widget_list`, `tv_widget_create`, `tv_widget_update` (content only, a notify token is enough), `tv_widget_move`
  and `tv_widget_delete`, on the TV's MCP and both PC bridges. No overlap, `cell_taken` with free slots, or `push`.
  The PC's panes appear as read-only widgets. Asked in #157.
- **The widget grid on the Home** (#157, second part): widget pages are drawn natively on a 12 × 6 grid between the
  bar and the dock (`lines`, `stat`, `text`, `chart` sparkline / bars, `image`, `page` (OK opens it), `shortcuts`,
  `qr`); stale widgets dim after their ttl and hide after twice that. CH+ / CH- on the Home go from the classic Home
  through the widget pages, then on to the workspaces as before. A long press on a widget: Move, Resize, Remove with
  the arrows (only into free cells). Only the page on screen is built; images are decoded to the cell size.
- **Unlimited widget pages and a page navigator** (#158, #159): up to 1 000 pages, created on demand by number or id,
  named, reordered, hidden, rotated, removed (their widgets moved or not); empty pages leave by themselves after a
  day. `/v1/widget-pages` and `tv_page_list / current / create / rename / reorder / delete / show`. On the Home the
  navigator `⌂ ‹ 1 2 3 4 5 › 8 / 42 · name` (RIGHT past the last number shows the next five, a long press lists every
  page), CH± through the pages, `widget_page_changed` on `/v1/events`. Published LAN pages (`tv_publish_page`) are no
  longer stopped at 16 (200). The number keys keep switching workspaces.
- **Home Assistant on the Home** (#160): `homeassistant.scenes` widgets run scenes, scripts and automations with the
  remote (✓ / ✗ on the button, optional confirmation, `"items": "all"` for every scene), `homeassistant.entities`
  widgets show states live over the HA websocket while on screen (a 30 s poll as fallback) and toggle lights,
  switches, fans. `/v1/ha/*` and `tv_ha_status`, `tv_ha_list`, `tv_ha_run`. One HA setup (URL and token in Settings ›
  Ambilight & Lights, now also without the lights hub); the token never leaves the TV.
- **Widget pages on LG and Samsung** (#157, #158, #159, #160): the PC bridge (`omarchy-tv webos-serve`) keeps the
  widgets and pages with the same rules and answers as an Android TV, so an agent's `tv_widget_*` / `tv_page_*` calls
  (`omarchy-tv mcp --bridge`) work unchanged; the TV app reads them with its ask code. CH+ / CH- on the Home go ⌂ → 1 →
  2 … → ⌂, BACK returns, the navigator sits at the bottom, `tv_page_show` brings a page up, pages marked `rotate` turn
  (Settings › Home widgets › Rotate widget pages). Home Assistant scenes and switches run from the TV with the URL
  and token of Ambilight & Lights (`confirm` asks for OK twice). Not on LG / Samsung in 2.22: moving and resizing
  widgets with the remote (agents and the PC place them), the `tv_ha_*` tools, Android app and PC shortcuts.
### LG webOS

- **webOS 26** (#173, thanks to @Stargazer-ops; same approach as free-my-tv PR 285): webOS 26 closes the page's own
  connection to the TV's app list with 1008 "invalid origin". The ipk now carries a small JS service
  (`com.omarchytv.home.service`) that asks for the TV's apps with `Origin: file://` and only the READ_INSTALLED_APPS
  permission, after the TV's normal "allow" prompt. The app tries its own connection first (no second prompt on
  older TVs) and uses the service only where the TV refuses it.

### Plugins, settings and the Mac

- **Radio plugin** (#162, `plugins.radio`, off by default): the `♪ Radio` pill in the bar opens a mini panel (play /
  pause, next, previous, the radio's own volume, sleep timer, stations, Radiomarchy) without leaving the Home; a
  `radio` widget shows what plays with ⏮ ⏯ ⏭ ☰; an optional play / pause key (a colour key or PLAY_PAUSE). Internet
  stations next to Omarchy Radio: Icecast / Shoutcast MP3 or AAC, HLS, `.pls` / `.m3u` playlists, the ICY title in
  the bar; https://, http:// only on the LAN unless Settings allows it. `/v1/radio` gains `station`, `volume`,
  `sleep`; `/v1/radio/stations`; MCP `tv_radio_stations`, `tv_radio_station_add`, `tv_radio_station_remove`,
  `tv_radio_sleep`. `PUT /v1/plugins` from an older PC no longer drops switches it does not know. Android TV.
- **Web settings** (#163, off by default): Connect Omarchy Linux › Web settings (logo menu) turns on
  `http://<tv-ip>:47800/settings/` for a phone or a computer on the same network. Each browser is approved on the TV
  (Deny / Allow read-only / Allow, Deny has the focus; the QR on the TV carries a one-time code so the dialog says
  the request comes from it). The session is an app token in an `HttpOnly; SameSite=Strict` cookie, 30 days,
  revocable like any app token; changes need the session's CSRF value and the page's own Origin; the page must be
  opened by IP address (or a `*.ts.net` name), against DNS rebinding; strict CSP, no CORS. Theme, Home, screensaver,
  plugins, Home Assistant (the token is written, never read back), agents, and app tokens. One list of settings for
  the page, app tokens (`GET/PATCH /v1/settings`, `/v1/settings/schema`) and MCP (`tv_settings_get`,
  `tv_settings_set`): a request with one bad value changes nothing.
- **The agent skill from the TV** (#161): Settings › Grok Bot & AI › Get the agent skill shows the skills page as a
  QR, pinned to the installed version; "this TV" adds the TV's LAN address in the fragment (`#tv=…`, not sent to
  GitHub), never a token. `tv_skill_qr` and `tv_open` `skill`; `tools/skills-tarball.sh` packs the skills for a
  release. The `skill` preset of the `qr` widget shows the same page.
- **Native Home details for a paired Mac** (#164, PR #165 by Chris OHearn, thank you): the PC widget can show
  extra details, a new *omarchy · mac* widget shows the Mac's CPU / RAM and details, and AI credits move under the
  terminal at its width, with every account row (no more five-row cut) and scrolling when they do not fit. All from
  the reserved panes `native-pc-details`, `native-mac` and `native-ai` of the existing cached panes feed (no new
  endpoint or poller); those panes no longer also show in the lower row. The right-hand widgets scroll when they
  overflow. `homeWidgets.grokbot: false` hides the Grok Bot tile on Home (default on). Details:
  [docs/native-home-details.md](docs/native-home-details.md). Not taken from the PR: the date stamp in the bar.
### Agents, approvals and safety

- **`omarchy-link watch --only-fail`** (alias `--quiet-ok`): green runs stay off the TV, only failures show (as an
  alert, spoken with `--speak`). The exit code is passed through as before. The GitHub Actions example has a
  commented `if:` line that does the same for CI. Asked on X.
- **Filter agent messages with the remote** (Android TV): Settings › Grok Bot & AI › *Which agent messages show*:
  all, warnings and alerts, or alerts only, plus *Tones and voice for agent messages* on/off (until now only in the
  config file). A message below the level is dropped and the sender gets `200 {"filtered": true}`, not an error;
  `omarchy-link notify` prints a one-line hint. Strings in all 23 languages. Asked on X.
- **Approvals read aloud**: `omarchy-link agents approvals on --speak` makes the TV say who asks, the project, the
  tool and the whole command (up to 300 characters; the screen still shows the first ~110) before you press anything.
  `omarchy-link ask --speak`, `POST /v1/ask` `speak`/`say` and the MCP `tv_ask_user` `speak` do the same for any
  question. Silent when *Tones and voice for agent messages* is off. Asked on X.
- **The whole command on screen**: approvals now show the full command (or path, URL) in a box under the short
  question, up to 2000 characters and 40 lines, indentation kept. ↑ from the buttons focuses it, ↑ / ↓ scroll. Any
  question can carry it: `detail` in `POST /v1/ask` and MCP `tv_ask_user`, `omarchy-link ask --detail`. Asked on X.
- **A reflex OK never approves** (safety fix, found on X): the focus used to start on *Allow*, so an OK meant for the
  film approved. Now it starts on *On the PC* for Claude Code's approvals and never on Allow / Yes / OK / Approve for
  other questions, and OK is ignored for 1.5 s after a question appears.
- **The diff for file changes**: when Claude Code wants to edit or write a file (Edit, MultiEdit, Write), the box
  shows the path and the diff, `+` lines in the theme's green and `-` lines in its red. Read aloud it says only the
  file and the size ("app.py: 2 lines added, 1 removed. The diff is on screen."). Asked on X.
- **The owner decides how loud each agent may be**: `omarchy-link token add NAME --max-level info|warn` and
  `omarchy-link token level ID LEVEL`. The TV lowers a notification above the token's level, drops its voice and
  answers `capped`, for `POST /v1/notify` and MCP `tv_notify` alike (which now also always uses the token's name as
  the sender). The paired PC is never capped. Asked on X ("letting Claude pick its own severity would cry wolf").
  The PC's own MCP server does the same: `omarchy-tv mcp --max-level info|warn` (default `warn` through a tunnel,
  `alert` on the LAN or tailnet), since its calls reach the TV as the paired PC.
- **Risky requests are never approved from the couch** (asked on X): the PC sorts each Claude Code request; deletes,
  pushes (force push named apart), `git reset --hard`, `sudo`, `curl | sh`, disk writes, dropped data, `chmod 777`,
  shutdowns, publishing, infrastructure changes, and edits to secrets, system files or `.git/` reach the TV with a red
  frame, the reason ("⚠ deletes files") and only *Deny* / *On the PC*, and the voice starts with "Risky". The TV
  enforces it too (`risk` in `POST /v1/ask` removes every answer that approves), and the hook ignores an Allow for a
  risky request whatever comes back. Routine requests keep the one-press Allow.
- **One chatty agent never drowns out a red build** (asked on X): the TV's notification rate limit counted per PC;
  now it counts per sender (3 info / warn per 10 s each) and alerts have their own allowance (10 per 10 s per
  sender). Each token can also have its own floor: `token add --min-level warn`, `token floor ID LEVEL`
  (`minLevel`), next to the global one on the remote.
- **Nothing stays authed after the TV is gone** (found on X): `omarchy-link forget-tv [--dry-run] [--yes]` revokes
  the TV's app tokens, unpairs, removes the omarchytv MCP server from Claude Code (`claude mcp remove`), Codex and
  Hermes, every omarchy-link hook in Claude Code's settings, the Omarchy hook pack, the Tailscale switch and the PC
  MCP server's bearer token, backing up each config it edits, and says what is left (the tailnet node). App tokens
  now **expire** after 90 days without use (`token add --expire-days N`, 0 = never; tokens from 2.21 get 90).

### Docs

- **The 2.21.0 checksums in the webOS install guide** (PR #174 by Edney Matias, thank you): the SHA-256 of the
  2.21.0 ipk and PC plugin now match the release.

## [2.21.0] — 2026-11-19 (`versionCode 30`; webOS 2.21.0, Tizen 2.21.0, PC plugins 2.21.0)

Built on the published 2.20.0. The theme of this version: **OmarchyTV as the screen of your agents and dashboards**,
reachable from home, from your tailnet and, carefully, from the cloud.

### The screen of your AI agents

- **Notifications**: `omarchy-link notify "Build green" --from "Claude Code"` puts one line on the TV over
  whatever is playing. `--title`, `--level info|warn|alert`: *info* waits while a film or an app is on screen and
  shows when you are back on Home (do not disturb), *warn* and *alert* show at once. Text from stdin, `--quiet` for
  hooks. Shown only with agent alerts on; 3 per 10 s.
- **Questions you answer with the remote**: `omarchy-link ask "Merge the PR?" --choice Merge --choice Wait` prints
  your answer; MCP `tv_ask_user` waits for it. The question opens over what is playing, in the theme's colours
  (or waits for Home), with up to four answers. BACK answers later; Walker lists the questions still waiting.
- **Agent pages as Home tiles**: an agent publishes its page (`tv_publish_page`, `omarchy-link pages add`) and it
  becomes a tile in the app row, with a **badge** it can update (`tv_page_badge`: new replies, open tasks).
- **Pages full screen, or tiled like Hyprland**: `omarchy-link page URL [URL …]` or `tv_show_page` opens up to four
  LAN / tailnet pages side by side, with gaps, the accent border on the active window and the dwindle layout for
  three; 1-4 or the colour keys switch windows, BACK closes. Walker opens all your agent pages tiled in one go.
- **Live state and events**: `GET /v1/state` (home, app, screensaver or off; the app; the theme; the music) and
  `GET /v1/stream`, Server-Sent Events for pages (`state`, `theme`, `notify`, `ask_answer`).
- **The TV speaks and chimes**: `--speak` (and `"speak": true`, MCP `speak`) reads a notification aloud with the
  TV's voice; *warn* plays one short tone and *alert* two (`"link": {"notifySound": false}` silences the tones
  and the voice). LG and Samsung too, where the browser can.
- **`omarchy-link watch -- make release`**: runs any command and tells the TV how it went: ✓ or ✗ with the exit
  code, how long it took and the last line (an alert when it fails; `--speak` to hear it).
- **Hooks for every agent**: Claude Code (Stop, Notification), Codex (`notify = ["omarchy-link", "notify", …]`, its
  JSON event is understood), any script or cron job with an app token.
- **Hermes Agent, fully supported**: `docs/examples/hermes.md` has the `mcp_servers` entries for Hermes on the PC
  (`omarchy-link mcp`), on an always-on box straight to the TV (`/v1/mcp` with an app token: the token's scope is the
  set of tools), or over Tailscale; and an `omarchytv` skill that teaches it when to notify, when to ask before acting,
  and how to publish its pages as Home tiles in your theme. The dashboard a Hermes user built by hand is now three
  calls.
- **Ready-made examples** in `docs/examples/`: a GitHub Actions job that tells the TV when CI fails (over Tailscale),
  Home Assistant (doorbell → Radiomarchy paused, alert spoken aloud, camera full screen; washing machine done), agent
  hooks, and a dashboard page for the TV that follows the theme and the remote.
- **Radiomarchy and OmarchyTV for agents**: `tv_radio` (play, pause, next, previous, stop), `tv_radio_now`, `tv_open`
  (home, radiomarchy, cinemarchy, arcade, office); `omarchy-link radio …`, `omarchy-link open …`.
- **MCP everywhere**: new tools on the TV and on the PC, each with a scope; `omarchy-link mcp` gives desktop agents
  the TV's own MCP over the paired link (`claude mcp add omarchytv -- omarchy-link mcp`, no token to copy).
- **Diagnostics**: Settings › **System info** on the TV, `omarchy-link tv logs` / `tv diagnostics` and MCP
  `tv_diagnostics`: version, device, GPU, RAM, LAN and tailnet address, each PC with how it connects, the last 100
  Link log lines. No secrets. Calls from apps and agents are in the log too.

### One theme for every app, and a JavaScript SDK

- **The TV is the theme server for your other apps** (asked for by a Hermes user who ran a second server just for
  this): `GET http://<tv>:47800/v1/theme` returns `background`, `foreground`, `accent`, `accent2`, the full
  `colors.toml` palette and the wallpaper (`/v1/theme/wallpaper`). No token, read-only, LAN / tailnet only,
  `ETag`/`304`, CORS. The LG/Samsung bridge answers the same. Off switch in Settings › Connect Omarchy Linux.
- **`omarchytv.js`**, served by the TV at `/v1/sdk/omarchytv.js`: `followTheme()` (CSS variables `--otv-*`, live),
  `state()`, `on()`, `notify()`, `ask()`, `badge()`, and `OmarchyTV.remote()`: arrows move the focus between the
  page's buttons and links, OK clicks, colour and media keys by name, the focus outlined in the theme's accent.
- **App tokens**: a dashboard or an agent gets its own token with one scope, `read`, `notify` or `control`. Made on
  the PC (`omarchy-link token add "Kitchen" --scope read`) or on the TV (Settings › Connect Omarchy Linux › New app token,
  shown once as text and QR). Only a hash is kept; the last use is remembered; revoke one from the PC or all from
  the TV (a revoked token's live stream ends at once).

### LG and Samsung too

- The PC bridge (`omarchy-tv webos-serve`) keeps an inbox for the TV: notifications (mako style, in the theme's
  colours), a page full screen, questions answered with the remote. `omarchy-tv notify | page | ask` and
  `omarchy-tv mcp --bridge` use the same calls as an Android TV, so agents do not care which TV you have.
- Agents and the TV hold different keys on the bridge: agents post and wait with their own key
  (`~/.config/omarchy-tv/bridge-agent-token`), and only the TV, with its ask code, reads the inbox and answers. An
  agent can never approve its own question. The inbox routes accept this PC, the LAN, and the tailnet only with the
  switch on. Pages open in a sandboxed frame.

### Tailscale (optional, off by default)

- **Use OmarchyTV from anywhere over your tailnet**: pairing, theme, remote, Radiomarchy, notifications,
  questions, pages, MCP, casts and Remote panes. TV: install the official Tailscale app (Settings › Connect Omarchy Linux ›
  **Tailscale app** opens it or its Play Store page, or a QR code for the phone), then **Allow Tailscale (tailnet)**; the row
  shows the TV's tailnet address. PC: `omarchy-link tailscale on`; `discover` and `pair living-tv` find tailnet TVs
  and MagicDNS names through tailscaled; `tailscale status` shows each TV and whether the path is direct or relayed;
  `tailscale acl` prints a tagged policy. Casts warn when Tailscale goes through a relay.
- Only Tailscale's own addresses (`100.64.0.0/10`, `fd7a:115c:a1e0::/48`) are added, over IPv4 and IPv6 (the TV
  listens dual stack when the switch is on); `omarchy-link pair` takes IPv6 addresses and MagicDNS names, also the
  ones that look like hex (`cafe`, `beef`). No Funnel, no Serve, nothing opened to the internet; pairing, signing and encryption are
  the same.
- **Fixed: a VPN app on the TV broke Omarchy Link**: the TV listened on the VPN address and refused the PC on the
  same Wi-Fi. It now always finds the Wi-Fi or Ethernet network under the VPN.
- LG / Samsung, and Android TVs without the app: a Raspberry Pi subnet router (docs/TAILSCALE.md,
  docs/RASPBERRY-PI.md).

### Cloudflare Tunnel, for agents in the cloud

- `omarchy-tv mcp --cloudflare NAME --access-team TEAM --access-aud AUD`: the PC's MCP through a named Cloudflare
  tunnel on your domain, behind **Cloudflare Access**. The server verifies the Access JWT (RS256 signature against
  your team's keys, audience, issuer, expiry) before the Bearer token. Tools: read + notify unless
  `--scope control`. The TV's own port is never exposed.
- `omarchy-tv cloudflare setup NAME HOSTNAME` makes the tunnel and its DNS route (asks first);
  `omarchy-tv cloudflare service …` writes a systemd user unit. `omarchy-tv mcp --tunnel` (a temporary
  trycloudflare URL) also defaults to read + notify now.

### Home and Radiomarchy

- **Last Horizon "Eyes Wide" is the default Home again**: the eyes by Erik Johansson (@erikrjohansson) open and close
  in a loop, on Android TV, LG and Samsung. Only for new installs and for anyone still on the fractals that 2.20 set
  by default. A wallpaper or theme you picked yourself stays. The fractals remain in Settings › Wallpaper and in the
  screensaver. Weak TVs (2.5 GB or less, or a GPU like the Sony's) play a 540p, 15 fps copy of the loop (134 KB).
  A TV that can't keep at least half its frames goes back to the still image, and remembers it. Turning
  *Always-animated wallpaper* off and on again gives it another try. No music on Home.
- **Home is quiet**: the fractals wallpaper no longer starts music by itself. Radiomarchy › Settings › **Music on
  Home** brings it back for those who liked it. A song you started keeps playing and the fractals follow it.
- **Sleep timer** in Radiomarchy (15, 30, 60, 90 minutes), and the **song's page as a QR code** for your phone.
- **Fixed on LG: the music played once, then never again.** The song went only through the WebAudio graph that
  makes the fractals dance, and webOS can leave that graph suspended. Every key press and every return to the app
  now wakes it; if webOS keeps it asleep, the song moves to a plain player at the same second.

### Lighter fractals

- **Each fractal is now its own small shader**, built the first time it is needed (two during a cross-fade),
  instead of one big shader with all five (four times over with supersampling). Same picture, less work per pixel.
- **Auto quality stops at "high"**: "ultra" (2x2 supersampling, 500 iterations) only when you pick it.
- Same on Android TV, LG and Samsung.
- **Weak TVs stay light** (2 GB class or a GPU like the Sony's): the Radiomarchy demo after a minute without keys and
  the Radiomarchy screensaver show the still slides instead of live fractals, unless *Frattali animati* is *yes*.
  The demo after a minute is off by default there. Every quality choice uses the same 2.5 GB line.
- **No audio analysis nobody sees**: the music's bands are computed only while the equaliser, a live fractal or the
  screensaver is on screen. Radiomarchy playing behind the Home costs only the decoding.
- **Link after boot**: Settings › Connect Omarchy Linux › *Keep Link reachable after boot* (`"link": {"keepAlive": …}`).
  *auto* keeps the resident service of #144 only on TVs with more than 2.5 GB of RAM. On a 1-2 GB TV, Link answers
  while OmarchyTV is open. *on* forces it, *off* turns it off.

### Grok Bot diretto and GrokBot Office: replies that ntfy.sh does not block (#70)

- The reply topic is polled every 2 s only at first, then slower up to 10 s: about 14 requests per question instead
  of 45. On HTTP 429 the TV waits what the server asks (`Retry-After`, at most 30 s) and says that ntfy.sh is rate
  limiting it, with how to use your own reply server. Android TV, LG and Samsung.

### Also

- **Backup and restore** of the TV's settings: `omarchy-link tv backup [FILE]`, `tv restore FILE` (the TV keeps its
  own pairings and panes).
- Guides: **docs/INTEGRATIONS.md**, **docs/TAILSCALE.md**, **docs/CLOUDFLARE.md**, **docs/RASPBERRY-PI.md**,
  **docs/openapi.yaml**; PROTOCOL.md "Theme for apps" and "App API".
- **LG and Samsung**: *Arrange panels* now really reorders the Home widgets (OK moves one up, the order is kept;
  #5). The last English-only titles (themes, wallpaper dimming, Walker, lights, Pulse panels, Grok Bot & AI, web
  apps, pairing) follow the TV's language in all 23 languages.
- **Approve on the TV**: `omarchy-link agents approvals on` sends Claude Code's permission prompts to the TV
  (Allow / Deny / On the PC). No answer means Claude Code asks as usual: nothing is allowed by itself.
- **Omarchy hook pack**: `omarchy-link hook add all` adds post-boot ("PC is up"), post-update ("Omarchy updated"),
  battery-low (spoken, with the level) and font-set to the theme-set hook. All quiet and in the background.
- **Spoken reminders**: `omarchy-link remind 20m "Pizza"` (or `18:45`), a systemd user timer; MCP `tv_remind`.
- **Rooms on the Home**: `omarchy-link room post hermes "Backup done"` and MCP `tv_room_post`. A pane with a
  room's last 5 lines, for Hermes cron reports and other agents.
- **Couch console**: `omarchy-link console` shows a tmux pane or a log on the TV, read-only, until Ctrl+C (or
  SIGTERM). Only the paired TV's address may read it.
- **Fixed: panes pushed by the PC** (`omarchy-link push-widgets`, rooms) now show on the Home in the row under the
  widgets, after the fetched ones (up to 3). The 2.9 Home only drew fetched panes.
- **TV anywhere**: `omarchy-link token add NAME --remote` also prints the curl, Claude Code and Hermes setup for a
  machine elsewhere on your tailnet.
- **Theme intros on weak TVs**: only the light copy (Eyes Wide) plays; other themes show their still image. No
  720p video on a 2 GB TV.
- **Grok Bot: built for Tom Ballard's Agent Desktop v0.3.3** (was v0.2.0). The parts OmarchyTV uses
  (`grokbot-ask`, the IPC commands, the roster, the avatar shapes, palette and faces) are unchanged, so v0.2.0 and
  v0.1.0 checkouts still work.
- **From the PC**: `omarchy-link tv keepalive [auto|on|off]` shows or sets *Keep Link reachable after boot*.
  `omarchy-link tv home` says what the Home shows: theme, wallpaper, looping or still, the light copy, a stutter
  fallback. `tv diagnostics` carries both.
- **docs/INSTALL-TIPS.md**: ADB over the network, Hisense Ethernet ADB (#102), TCL Home and SmartConnect VPN (#75),
  turning accessibility back on after an update, Link after a reboot on 1-2 GB TVs (#143).
- **Fixed: Radiomarchy could crash on a slow GPU** with live fractals (screensaver or demo). The safety switch that
  turns them off ran on the wrong thread. It was in since 2.20.
- `omarchy-tv wg clean NAME` deletes the pushed WireGuard file from the TV's Download folder once imported (it holds
  the private key); `wg push` now says so.
- `notify`, `watch` and `ask` tell "agent alerts are off" apart from "this address is not allowed" (Tailscale switch
  off). On LG and Samsung a question answered or expired elsewhere leaves the screen, and `tv_status` works over
  the bridge (Android-only tools say so).

### Pull requests merged

- #155 Radiomarchy declares POST_NOTIFICATIONS and guards the now-playing notification.
- #152 omarchy-link cast: optional fixed port for the served file, `castPort`.
- #153 omarchy-link agents: T3 Code as a read-only agent source.
- #146 omarchy-link: a PC without an Omarchy theme (macOS) leaves the TV's theme alone.
- #149 Home: the widgets row is 1200 px with racing off too, so the AI panel stays on screen.
- #156 Home: AI credit rows keep what tells them apart.
- #144 Omarchy Link stays reachable after boot, an update and sleep.
- #147 One VoiceInput for every mic, the in-app recognizer first.

Thanks to the contributors of these pull requests.

## [2.20.0] — 2026-11-14 (`versionCode 29`; webOS 2.20.0, Tizen 2.20.0, PC plugins 2.20.0)

Built on the published 2.15.1: everything fixed there is in here.

### GrokBot Office (optional, off by default)

- **Your Grok Bot bots at their desks**: a pixel-art office (our own art, no logos) where every bot you have sits
  at a desk with its name, role and status, and walks in when it is hired. It is off until you turn it on.
  Android TV: Settings › Grok Bot & AI › **GrokBot Office (optional)** (Italian: Grok Bot e AI), then **Open
  GrokBot Office**, its banner in the TV's app row, Walker, or the key action `office`. LG and Samsung: Blue ›
  Companion settings, the same on/off row, then the Omarchy menu or the O key. At most 30 frames a second, and
  nothing is drawn while it is hidden or on its start screen.
- **The start screen fits 720p and 1080p TVs**: a column of half the panel (at least 560dp). The title
  "GrokBot Office" stays on one line (it shrinks if it must), the ask field fills that column, and the
  mic stays visible. The office, the answer, the hire card and the usage card use the same rule.
- **The usage card sits above the ask bar** on 720p and 1080p (mdpi, tvdpi and xhdpi), so it never
  covers "Anything else?" or the answer. The same stack is used on LG and Samsung.
- **Only real data**: the bots come from the PC (`omarchy-tv office push bots.json`) or from Grok Bot's own reply;
  no bots means an empty office with a hint, no numbers means no usage card.
- **Ask and Hire** through Grok Bot diretto (the same webhook, key and reply server): the request carries an
  `office` object and the routine's reply can change the list (docs/GROKBOT-DIRECT.md). The answer is shown and
  spoken.
- **Claude and ChatGPT too**: a chip in the Ask box picks who answers (Grok Bot is the default). Claude and ChatGPT
  answer from the paired PC (omarchy-link's assistant, Anthropic and OpenAI APIs); the keys stay on the PC.
  Android TV uses the encrypted link; LG and Samsung use the PC bridge with its ask code.
- **Hire a Claude or ChatGPT bot**: the PC checks the key with the provider, then saves the bot as an assistant
  entry (name, model, role as a system prompt, mode 600) and the TV shows it at its desk. A wrong or missing key
  says why; nothing is shown as hired. `omarchy-link office hire NAME --provider claude|chatgpt`, `fire`, `show`.
- **Real spend per provider**: this month's spend from the Anthropic and OpenAI Admin APIs, only when an admin key
  is set (`ANTHROPIC_ADMIN_KEY`, `OPENAI_ADMIN_KEY`, or ai.json); a percentage only when you set a budget.
  `omarchy-link office usage`.
- Every bot carries a `provider` (default `grok`), shown as a small text tag on its nameplate.
- English, Italian, German, French and Spanish.

### Radiomarchy: Omarchy Radio on the TV

- **A music app of its own**, like Cinemarchy (Android TV: its own banner in the TV's app row, the ♫ icon in the
  top bar, Walker, a remappable key action `radio`; LG and Samsung: the Omarchy menu and the R key). Omarchy's TUI
  style, three panes: radio · the list · now playing.
- **The community's songs** from [radio.omarchy.org](https://radio.omarchy.org): every song with the name of the
  person who made it and sent it in as a pull request, its address on the site, and its lyrics when there is a
  sheet (timed lines light up as they are sung). The music streams from the site; nothing is copied into the app.
- **Explicit songs are in**, with an E badge, as their makers labelled them; Settings (or the BLUE key) hides them.
- **Omarchy Stories**, the community podcast: every episode with its length and date, and it remembers where you
  stopped.
- **Random by default**: shuffle is on, "Play all" starts on a random song; repeat all / one / off.
- **It keeps playing** when you go back to Home, open another app or the screensaver starts (Android: a media
  playback service with a notification; LG/Samsung: one player for the whole app). Home's top bar shows what is
  playing and opens Radiomarchy again. Play/pause, next, previous, ⏪ ⏩ work from the remote everywhere (Android:
  a MediaSession, so TVs with a "now playing" card show it).
- **Media keys still work after another app takes the sound**: if YouTube (or similar) steals the sound
  and Radiomarchy pauses, coming back to Home keeps the MediaSession as the media-button receiver (Android) or
  claims the Media Session and wakes the AudioContext (LG/Samsung), so PLAY / PLAY_PAUSE resume the song
  without opening Radiomarchy again.
- A live 16-band spectrum and a tiny equaliser on the song that is playing.

### Fractals that dance to the music

- **Five 90s demoscene fractals** drawn live on the TV's GPU (OpenGL ES 2.0 on Android, WebGL on LG/Samsung, the same
  shader word for word): a Mandelbrot deep zoom, Julia, plasma, a tunnel and the kaliset. No video, no pictures.
- **Always random**: every scene (each 24–48 beats, with a cross-fade) is a different fractal with new random
  geometry — the Mandelbrot dive goes into a point picked at random on the set's edge, one that stays full of detail
  all the way down — and a new random palette (harmonious colours; or the Omarchy theme's, a Fractint rainbow, fire).
- **They are drawn by the music**: the bass swells and kicks the zoom, every beat pulses the picture and lights the
  tunnel rings, the mids bend the Julia set, the highs light the kaliset; palette cycling speeds up with the music.
  On Android the analysis reads the decoded audio (no microphone, no permission) and is matched to what you hear.
- **High resolution, fitted to the TV**: the fractal is drawn into a fixed buffer, never larger than 1080p (the
  Home UI is 1080p; a 4K panel must not get a 4K GL surface). `high` fills that 1080p cap; `medium` and `low` use
  a 720p floor. Mali-T8xx (the Sony KD-55XE9005's Mali-T860 among them), TVs with 2 GB of RAM or less, and
  older Mali-400/450 start at `light`: a small still of the fractal is baked once, then every frame only pans,
  zooms with the beat and cycles the palette (near-zero shader cost, 24 fps at 720p, still music-reactive).
  Capable GPUs start at `high` and keep the full live shader; Settings can still pin ultra/high/medium/low.
  `ultra` is the 1080p cap with 2×2 supersampling. The watchdog measures present cost (time between frames,
  including swap) and drops a level within a couple of seconds on GPU backpressure. Below the 720p floor the
  full shader is drawn into a 1/2 or 1/3 offscreen buffer and linearly upscaled, and Home can drop to 12 fps.
  A new GL frame is not queued while the previous swap is still owed, so the UI thread is not blocked on
  queueBuffer. A Choreographer stall over 500 ms during the first layout or the first seconds after Home is
  shown is ignored (a cold start on a Sony Mali-T860 is about 600 ms and is normal), but grace always ends
  after 8 s even if almost no frames were presented. After that, one stall drops a quality level; a stall
  over 2 s, or three consecutive presents over 1 s, already at the cheapest level (`light`, or `low` with
  the cheap FBO), or three stalls in about 20 s at that floor (including when quality is pinned and the
  live path cannot drop — the Sony "floor, reduce iters/fps cap=24 cheap=1" loop when opening Radiomarchy),
  fall back to a plain static theme background for the session (and the next session on that TV stays
  off live GL). Never a black screen, never an ANR.
  The full-screen Radiomarchy view and the fractals screensaver on a weak TV (Mali-T8xx, Mali-400/450,
  2 GB of RAM or less, or after a kill) never create a GL surface at all: they open on a plain static
  theme background, like Cinemarchy, so the app appears at once. Capable GPUs keep the live shader. Opening
  Radiomarchy does not parse the playlist or decode images on the UI thread; a `Radiomarchy start renderer=…`
  line logs the chosen path, the GPU if known, RAM, and time-to-first-frame. The audio analysis never
  blocks the UI thread. The Home fractals wallpaper starts the music (or keeps a current unpaused track
  audible), as the screensaver already did.
- **Demo mode**: RED (or a minute without keys while music plays) hides the panels: live fractals fill the screen
  with a sine scroller of what is playing, on every TV (weak ones included). On a weak TV the shader stays the
  full one, drawn at 720p (~18 fps, linear upscale, smooth time) so the picture stays rich; stalls step down,
  and a kill falls back to the high-quality still slideshow, never a black or text-only screen. ◀ ▶ another
  fractal, ▲ ▼ the colours. The normal Radiomarchy view stays a plain theme background on a weak TV (instant
  open), unless **Animated fractals** is set to yes. **Animated fractals** (auto / yes / no; default auto) lives
  in Radiomarchy settings and in Settings › Wallpaper: auto is plain on a weak TV and live on a capable one;
  yes turns live GL on even on a weak TV; no keeps the normal view plain and uses the still slideshow in demo.
  On a weak TV the equaliser bars and the progress redraw run at 12 fps (the audio analysis is unchanged).
- **Screensaver**: "Radiomarchy fractals" (Settings → Screensaver), with the music: it keeps playing, or starts a song if none is on, and stays audible (after another app or the saver itself had taken audio focus, or an AudioContext left suspended on LG/Samsung). Pulse stays the default screensaver.

### Home

- **Motorsport widget is wider**, so Grand Prix names and session times stay in full ("Las Vegas  sun 22 nov 05:00") instead of "Las…".
- **Now playing no longer covers the clock**: the song in the top bar sits to the right of the date, shrinks with an ellipsis to the space left by the icons (and SpaceX, or the racing countdown), and hides if there is no room.
- **Radiomarchy fractals is the default Home background** (Settings → Wallpaper): a slideshow of still fractal images (our own art, 12 frames at 1280×720) with a slow crossfade and a very gentle Ken Burns pan, and the music playing underneath. No live GL on Home — that stays in the Radiomarchy full-screen view and the fractals screensaver, with the adaptive budget (including `light` on Mali-T8xx). OmaFire stays selectable. A wallpaper you already picked is left alone (including OmaFire, a still, or "omarchy" with random locked off). The UI accent colours follow the current still's palette, with contrast kept readable against the theme background. The slideshow pauses when Home is not on screen (or a dialog is in front).
- **SpaceX TV is off by default** (the top-bar pill from the `com.sighmon.spacex-tv` plugin). Turn it on in Settings → Plugins; a setting already saved is kept.

### Pulse host (the vendored engine is unchanged)

- **Pulse stays the default screensaver.** The 2.20 host around Pulse (not the vendored engine) starts at Pulse 1.8's
  high look at full device pixels, so a 4K panel is not drawn at CSS size and looking soft. It measures frame time
  and steps down (CSS-upscale, never below a 720p floor). The fps cap is 30 at high, 20 after stutter, 15 at the
  floor (`OmarchyPulse` in logcat reports fps and this process's CPU). Home fractals and OmaFire do not keep
  running under the saver. Settings → Screensaver → Pulse graphics can still pin `low`, `medium` or `high`. The
  same wrapper is on Android TV, LG and Samsung.

### Pull requests

- #136, #138, #139 were already in 2.15.1; #140 is superseded by #139. #122 (readability tokens, draft) is rebased
  and builds, kept out of this release until it has its 1080p/720p screenshots.

## [2.15.1] — 2026-11-11 (`versionCode 28`; webOS 2.15.1, Tizen 2.15.1, PC plugins 2.15.1)

### Pulse 1.8 on the TV

- **Pulse on the TV is Pulse 1.8** (Android TV, LG, Samsung): the same Pulse 1.8 as on the PC (`pulse.js` and
  `pulse.css` are unchanged). The city that looks like one (towers lit by the real Sun and Moon, a far skyline,
  mist, reflections), rain with depth, the 1.8 clouds, planes with a tag you can read, a rocket and a Starlink
  train you can recognise.
- **Graphics that fit the TV** (`screensaver.pulseGraphics`, Settings → Screensaver → Pulse graphics on Android):
  `auto` (default) starts at Pulse 1.8's look on the PC (the 1.8 polish, full pixels) on every TV, then measures
  frame time and steps down when frames are slow, and steps back up when there is headroom; it no longer guesses
  from the browser version or a low-RAM flag. `low` is the plain look at a 720p floor, `medium` the 1.8 look at
  that floor, `high` the 1.8 look at full resolution. The 2.20 host around Pulse (not the vendored engine) is
  what keeps that floor, the measured fps cap, and full-device-pixel sharpness; see 2.20.0.
- **The plane tag is Pulse 1.8's**: the card with the route line (FCO → JFK, city names, ft/kt) fills in as soon
  as the lookup returns, and the TV page loads the same Caskaydia Mono weights the tag uses (regular and bold).
- **Pulse panels** (Android TV, LG, Samsung): Settings › Screensaver › Pulse panels turns each side panel on or off
  (weather, air, TV stats, sky tonight, space, launches, planes, earthquakes, racing, omarchy, PC panels). All start
  on, as before, except racing, which still follows the Home widget unless you set it. A panel you turn off frees
  space for the others, so racing and earthquakes can both show when there is room. `screensaver.earthquakes: false`
  still hides that panel (`screensaver.pulsePanels`).
- **Two new scenes**: `mars` (a colony with its own sky: the dome is the TV or the paired PC, rovers for the PC's AI
  agents, launch pads for its repos) and `monolith`. Each runs in its own frame, as on the PC; on a TV browser too
  old for that, the sphere stays. On LG and Samsung the frame keeps the same origin as the app (a unique origin
  closed the app on LG). They start at Pulse 1.8's quality on the PC (up to 2×dpr, 60 fps) and drop on their own
  if frames are slow (and climb back). A canvas that cannot be allocated is retried at a smaller backing store.

### Racing

- **The countdown moved into the panel**: the racing panel on Home now starts with the next session of any series you
  follow and its countdown. The bar no longer shows it unless you ask (`"racing": {"bar": true}`; Settings → Widgets).
- **Racing on Pulse** (Android TV, LG, Samsung): a `racing` side panel in the screensaver, the next sessions soonest
  first, each with its countdown, `● live` while it runs (`screensaver.racing`; on when the Home racing widget is on;
  Settings → Screensaver → racing panel on Pulse).
- **Racing on LG and Samsung** (Grant Charge's calendars, #123): the Home widget is the same one as on Android TV —
  the race weekends you follow (F1, MotoGP, Moto2, Moto3, NASCAR Cup, O'Reilly and Trucks, Formula E, WEC), the next
  session and its countdown, each series on or off in Settings › Home widgets. A bundled snapshot of the F1 and
  MotoGP calendars is there when the TV cannot reach a source (read with XMLHttpRequest, so file:// works).
  The Home widget is one compact line per series (a short countdown such as 9d 02h) so it fits beside weather
  at 1280×720 and 1366×768 without covering deploys, and on Android TV without covering the OMARCHY TV logo. Pulse's racing side panel follows the Home widget and
  the series picked there; on LG and Samsung the launcher hands those rows to the screensaver the same way
  Android does (and again by postMessage), because a file:// iframe can drop the URL hash.

### From the community

- **Planes** (Grant Charge, #136, #139): the planes panel shows the altitude, plain type names (737 MAX 8, A320neo),
  no stale routes; `screensaver.planesNm` looks further out (up to 250 nm, the nearest five); `screensaver.earthquakes:
  false` removes that panel; `screensaver.opensky` adds OpenSky as a second, opt-in plane feed.
- Tests: the iPhone remote supervisor test is skipped where `flock` is missing (Grant Charge, #138).

## [2.15.0] — 2026-11-09 (`versionCode 27`; webOS 2.15.0, Tizen 2.15.0, PC plugins 2.15.0)

### Omarchy Pulse on the TV, the new screensaver

- **Omarchy Pulse is the TV's screensaver now** (Android TV, LG, Samsung): Pulse 1.6's own page, with its scenes (the sphere by default), your city's skyline, the real sky over you (Sun, Moon, planets, stars, constellations, meteor showers), the planes passing overhead live, the ISS, Starlink trains, the next launches with their countdown, the weather and the air. **No PC needed**: the TV computes the sky itself (the hub's formulas, ported) and reads free public services.
- **The TV's own panels**: its CPU, RAM and network, sky tonight, space (ISS, Starlink, aurora Kp, next launch), the planes overhead, the air quality and pollen, the last day's earthquakes (nearest first), the latest Omarchy releases.
- **With your Omarchy PC it's the full Pulse**: your AI agents, workspaces, repos and panels, and the PC's theme colours, so TV and PC look the same (omarchy-link sends it while the TV's screensaver is on; notifications, private panels, calendar titles and LAN names never leave the PC).
- **Look up!**: three minutes before the ISS or a Starlink train passes over you at night, the screen tells you where to look (a compass arrow); a Go launch takes the screen at T-10 minutes.
- **Everyone switches to Pulse once**, with a note on Home; Settings › Screensaver › "Previous screensaver" puts back the one you had. The Live screensaver stays as an option (Omastorm needs it), and it is no longer cut at the edges.

### OmarchyTV Arcade: your phone is the gamepad, and games for two

- **Phones as gamepads** (Android TV): the arcade's sign shows a QR code; scan it and the phone's browser becomes a controller (D-pad, A, B), nothing to install. Two phones, two players. The TV serves the page itself, on your Wi-Fi only, with a random code, and only while the arcade is open.
- **PIPE DUEL**: two processes leaving pipes behind them; against a CPU that gets smarter every round, or a couch duel to five.
- **OMASLOT**: a slot machine with Omarchy's symbols, three marks for the jackpot. Points only: no money, nothing to buy.
- **PANE PONG**: two tiled windows are the paddles, a cursor is the ball, first to seven.
- **LAST WINDOW**: a card game with your theme's colours, workspaces 1-9 and Omarchy's moves (SUPER+W, FORK +2, THEME, OOM +4); against the CPU, or two on one TV with the hand hidden until its player presses OK.

### More on Home

- **Racing** (Android TV, by Grant Charge, #123): the race weekends left, with a countdown to the next session in the bar, live from official sources: F1, MotoGP, Moto2, Moto3, NASCAR Cup, O'Reilly and Trucks, Formula E, FIA WEC. Pick the series in Settings › Widgets; times in the TV's own time zone.
- **Grok terminal**: hold the mic key on Home and the Grok Bot TUI opens already listening; the answer types itself out. Also a key action ("terminal") for key remappers.
- **AI agent alerts** (Settings › Grok Bot e AI, off by default): when an agent on your PC starts waiting for you, the TV tells you over whatever is playing.
- **Five-day forecast** in the Weather widget (#126, patch by eprompc).
- **Remote panes can show a picture** (#115, asked by tolixx): a PNG or JPEG from your server, e.g. a graph, instead of text lines.
- **Clock over the Aquarium and the text screensaver** (#121, Grant Charge).
- **Random theme from every bundled theme** (#71, bkbtech), **weather presets for every capital and the big APAC cities** (#88, MrJazzMan), **"grokbot" key action** for Philips' Blue key and other remappers (#91, ghpo).

### Fixes and smaller things

- **Live screensaver fits the TV again** (#119), **OmaFire sound on Android TV** (#125), **Cinemarchy VHS and ASCII on Android TV**, **sharper ASCII on every TV**.
- **Cinemarchy shows only what really plays** (#120): the dead sample links are gone; four open movies from archive.org and Blender, and a built-in test clip (bars and tone, then a pattern) to check picture and sound.
- **Wallpaper intros play on MT9221 TVs** (#109): re-encoded at H.264 level 3.1.
- **Grok Bot direct: your own reply server** (#70), so ntfy.sh's daily quota can't stop the replies.
- **The ai credits pane updates as soon as the PC sends new credits** (#80).
- **`omarchy-link cast` says when ufw blocks the stream**, and how to fix it (#82).
- **The PC plugins read the live Omarchy theme and accept stock themes** (#128, PR #129 by Carter Steele).
- **Link: a refused request gets its 403/413 instead of a reset** (#124, Grant Charge).
- **Retro CRT fills more of the TV** (94%, was 88%). **The full Omarchy 4.5 palettes** in every bundled theme.
- **LG webOS**: the text screensaver runs on Chromium 38 (#97, OldJobobo); a **Developer Mode countdown** so the 1000-hour session doesn't remove the app by surprise, and the steps to EXTEND it (#131, idea by XanderHalloran); **1080p wallpapers on 1080p TVs**, about 4× faster to decode (#47, measured by tozes); what to do if the "read installed apps" prompt was missed (#127).
- **Seven more tested TVs** in the README.

## [2.14.1] — folded into 2.15.0

- **Live screensaver fits the TV again** (#119): the panes were measured before the bundled CaskaydiaMono had loaded, so on LG TVs they came out wider than the screen and were cut at the edges. The bundled fonts now come first, each frame shrinks to the box it really fills, and everything is measured again once the fonts are ready (webOS 4.x too). The small "OmarchyTV" label under the QR code keeps its size. Same file on Android TV, LG and Samsung.
- **OmaFire sound on Android TV** (#125): the fire was silent on Android (Google TV Streamer 4K) because the wallpaper never receives the remote's keys, and Android's WebView keeps web audio asleep until it does. The sound now plays natively, with the same files and the same mix: the loops follow the heat, logs and stokes land, crickets and frogs call across the lake, and it all fades out when you leave Home. LG and Samsung unchanged.
- **Cinemarchy VHS and ASCII on Android TV**: ▲ (or the blue key, Menu, V) in the player switches normal → VHS/CRT (scanlines, rolling tracking bar, PLAY ▶ and the SP counter) → ASCII (the film as live, theme-coloured characters), as on LG and Samsung. A stream the TV cannot read back goes back to the normal picture with a note.
- **Sharper ASCII mode on every TV**: each frame's contrast is stretched (the darkest parts become empty, the brightest the densest characters), so hazy or dull films show their figures instead of a sheet of `:;,`; black stays black, no flicker.

## [2.14.0-beta] — 2026-11-05 (pre-release, `versionCode 26`; webOS 2.14.0, Tizen 2.14.0)

### Cinemarchy, the new hub

- **LG and Samsung get the real Cinemarchy**: three panes in Omarchy style, in your theme's colours, with a built-in player (resume where you stopped), your IPTV playlists with groups and favourites, an Up-next queue, @dhh37, the streaming apps, X, the TV inputs and four open movies. Fast with huge playlists, light on old TVs.
- **Campfire, a theme made for OmaFire**: night lake, moonlight and fire colours, with the campfire burning as its wallpaper; also as an Omarchy PC theme (`omarchy-theme-install https://github.com/piermark/omarchy-campfire-theme`), so TV and PC match.
- **OmaFire joins the random wallpapers** on every TV: with "Random wallpaper" on, the campfire or the embers show up now and then.
- **The Arcade in the top bar**, next to the Cinemarchy icon, on every TV.
- **A remote key for Cinemarchy or the Arcade** (Android TV): the remote buttons page now offers both, and key remappers or adb can open them too (#94).
- **Your Omarchy PC's folders on the TV**: browse Videos, Music, Pictures and Downloads (their real, even localised, names) and play them on the TV with seeking and subtitles; read-only, shared only with your paired TV (`mediaFromTv` turns it off).
- **Things no other TV hub has**: ASCII mode (the film as live, theme-coloured ASCII), VHS/CRT tape mode, a surprise channel with a channel-change burst, an Omarchy-style sleep timer.
- **Android Cinemarchy, honest and faster**: real progress bars and resume points instead of made-up ones, demo films labelled as demo, a list that stays fast with thousands of channels, the PC's folders, X, and its words in 23 languages.

### OmarchyTV Arcade: five games of our own

- **OmarchyTV Arcade** on Android TV, LG and Samsung: a games room with a light-bulb marquee and cartridges (insert one and the channel changes), high scores, pause, in the active theme's colours and inside the Retro CRT set when that plugin is on. Arrows, OK and Back only, so nothing leaves the launcher. All text-mode and light, for old TVs too.
- **V-HOLD**: run through a terminal while the old TV falls apart: the picture rolls, leans, loses its colour or collapses into a line. Turn the blinking knob with ◀ ▶ until it locks, slap the set with OK OK. The more is broken, the more each metre is worth.
- **RICE WARS**: you only see the bugs of the theme you are ricing. OK re-themes the whole screen with a real Omarchy theme; every third level the BLOATWARE boss changes theme on you. Optional: a cleared level re-themes the Omarchy PC too (off by default; the PC's theme comes back when you leave).
- **FORK BOMB**: OK forks every process, the arrows move them all together; lead them out before the OOM killer, which hunts faster the more of you there are. The first maze is the Omarchy logo itself.
- **TILT**: the marble maze, but the TV tilts: the arrows really lean the whole picture and the ball rolls by gravity to the exit; the holes are /dev/null; the clock is your score.
- **HYPRMAZE**: the maze is a Hyprland desktop: the gaps between the windows are the corridors, and every window that opens, closes or flips (SUPER+J) reshapes it under you. Glide to the window marked SUPER+Q and close it before twelve windows fill the workspace.
- Sound effects synthesised live (on by default, "Arcade sound"); every string in 23 languages.
- **Share your record as a challenge**: at game over a QR code sits next to your score; point a phone at it and X opens with the post already written in the TV's language ("000804 at V-HOLD on #OmarchyTV. Can you beat me?"). You decide whether to send it; the TV never posts anything.
- **OmarchyTV QR code** (setting): small and in the theme's colours in the Live screensaver (default), optionally on the boot screen too; it opens the project's page. Never on the OmaFire wallpaper.

### Sounds: OmaFire and the boot screen

- **OmaFire sound** (Wallpaper settings, off by default: with it off you get only the animated wallpaper): Wes Grimes' own sounds and mixing, as in his plugin: the embers, crackle and roar loops follow the fire's heat, a log and a stoke land when the fire is fed, and crickets and frogs call across the lake. Only while Home is on screen.
- **Boot sound** (Launcher settings, on by default, quiet): the CRT's power-on thump and degauss hum, the POST beep, the memory count, a disk seek per systemd line, keystrokes as `omarchy-tv` is typed, and a whoosh with a soft chord when the wordmark appears. Synthesised live, no audio files; the same cues on Android TV, LG and Samsung.

### Live screensaver, Retro CRT set, liftoff in every language

- **Live screensaver** (Screensaver settings, off by default): a screensaver of its own, no art under it. Big glowing block clock, an animated ASCII sky (rain falls, the sun's rays turn, snow, storms), the PC's notifications, X mentions, GitHub, the PC's CPU/RAM bars and a turning ASCII radar, a ticker and a status line, on dark glass panels so everything stays readable. Behind them: theme-coloured glyph rain, a synthwave grid rolling in at the bottom and a refresh sweep. Every new notification or mention crashes in as an INCOMING banner across the bottom (shake + decrypt, never over the boxes), then settles in its box. Light: half-resolution backdrop, redraws only what changed, pauses when hidden, drops the rain on slow TVs by itself; drifts a few pixels a minute against burn-in.
- **Omastorm radar in the Live screensaver** (its own switch, off): every 90 s the PC takes a small snapshot of the real Omastorm window (it opens it if needed) and the TV shows it in the weather box.
- **Retro CRT, now unmistakable:** Home shrinks into a CRT set: dark body, a glowing rim in the theme's accent, an OMARCHY TV badge with a power LED, deeper scanlines, phosphor mask, vignette and a glass highlight; "strong" adds phosphor bloom and colour fringing (and the curved tube on Android 13+).
- **Liftoff in the TV's language:** title, the update's stages (downloading, checking, signing, installing, starting) and the exit code, in all 23 languages.

### Retro CRT, OmaFire wallpapers, Omastorm on the TV, livelier Living screensaver

- **Retro CRT plugin** (Plugins: off / light / strong): scanlines, phosphor mask, vignette, a gentle flicker and a thin rounded bezel in the active theme's colours (it follows every theme change). "strong" on Android 13+ also curves the picture like a tube.
- **OmaFire animated wallpapers** (Wallpaper: "OmaFire · campfire" / "OmaFire · embers"): Wes Grimes' OmaFire campsite (MIT) exactly as in his Omarchy bar plugin, the fire and the moonlit lake, full screen; kept burning (campfire) or low (embers). Runs only while Home is on screen.
- **Omastorm on the TV** (Plugins, Android TV, off by default): the real Omastorm radar window from your Omarchy PC (Wes Grimes, MIT), unchanged, streamed to the TV and driven by the remote (pan, frames, play, Pixels/Glyphs/Stipple, mosaic, aviation…). Needs Omastorm installed on the PC. LG/Samsung: next step (native view).
- **Living screensaver:** the boxes are typed in line by line and every new line decrypts in like the tte effects, then glows; colours from the active theme.

### Living screensaver and the X app (draft, Android TV + LG webOS + Samsung Tizen + PC)

- **Living screensaver** (Screensaver settings, off by default): next to the screensaver art, Omarchy-style ASCII boxes with the weather (ASCII sky), your GitHub activity (pushes, PRs, stars and forks on your repos), **every notification from the Omarchy PC** (its own switch, off by default) and **X mentions**, live while the screensaver runs. The newest item blinks when it arrives.
- **X on the screensaver:** off / "PC notifications" (free: X notifications your browser shows on the PC) / "X API" (opt-in, X charges per use: `omarchy-link x setup` stores your token on the PC only, polled only while the screensaver runs, only new mentions, stops at `xMonthlyUsd`, 1 USD a month by default).
- **X app:** x.com in OmarchyTV's own web view (nothing extra, so it stays light) with the remote mapped to X's shortcuts on Android TV: ▲▼ posts, OK opens, 1 like, 2 reply, 3 repost, 4 new post, 5 search, 0 home, 9 notifications, 8 messages (never while typing); videos wait for OK. In Walker as "X (x.com)"; on LG/Samsung first in Web apps (TV browser).
- Protocol: `living_prefs`, `living`, bridge `POST /v1/living`. Tests: `test_living.py` (incl. the D-Bus notification parser), `test_webos.py`, `webos/tests/living.test.js` (Android's copy of living.js must be identical).

### TV and PC together, updates from the TV, liftoff (draft, Android TV + LG webOS + Samsung Tizen + PC)

- **TV and PC power together** (Launcher settings, off by default). Android TV: turning the TV on wakes the Omarchy PC (Wake-on-LAN; the PC tells the TV its address over Omarchy Link), turning it off suspends the PC after 60 s, unless the TV comes back on or a build is running. LG: the PC follows the TV into sleep (needs "TV control" approved); waking from LG/Samsung is not possible, TV web apps can't send Wake-on-LAN. Samsung: not available. PC side: `powerFromTv`, `powerGraceS`.
- **Settings on/off:** Boot screen (at start / start and wake / off), "Also change the PC theme" and the power switch are now in Launcher settings (Android) and All OmarchyTV settings (LG/Samsung).
- **Update OmarchyTV (Android TV):** checks the official GitHub releases, and when a newer `omarchytv-release-<version>.apk` exists asks, downloads it, checks the release checksum, the package and that it is signed with the same key as the installed launcher, then hands it to Android's installer (Android asks to confirm; the first time it asks to allow installs from OmarchyTV).
- **Update via PC (LG/Samsung):** the TV asks the PC (`omarchy-tv webos-serve`); the PC downloads the newest official `.ipk` / `.wgt`, checks it and installs it: `ares-install` on LG, signed with your own Samsung certificate profile (`tizenProfile`) and `tizen install` on Samsung. PC side: `updateFromTv`.
- **Liftoff on the big screen:** `omarchy-link liftoff -- <build command>` and every update show an Omarchy-style rocket countdown on the TV: T-minus from the last run of the same build, stage and progress, LIFTOFF when it worked, a red blinking ABORT with the last lines and an alarm when it fails. Any key hides it.
- Protocol: events `pc_wol`, `tv_power`, `liftoff`; bridge `POST /v1/update/tv`, `POST /v1/power`, `liftoff` in `/v1/status` (PROTOCOL.md). Tests: `test_liftoff_power.py`, `test_tvupdate.py`, `test_webos.py`, `LiftoffScriptTest`, `webos/tests/liftoff.test.js` (Android and LG/Samsung checked against the same cases).

### Theme sync both ways (draft, Android TV + LG webOS + Samsung Tizen + PC)

- **Change the theme from the remote and the PC follows.** New switch in Themes: **"Also change the PC theme"** (off by default). With it on and a PC paired, picking a theme on the TV also runs `omarchy-theme-set` on the Omarchy PC; the PC then sends its palette back as usual, so TV and PC stay the same.
- **Safe by design:** the PC only accepts names of themes installed in `~/.config/omarchy/themes` (no shell, no paths), at most one switch every 2 s. A theme the PC doesn't have changes only the TV (LG/Samsung show "Not on the PC: only the TV changed"). The PC can refuse it entirely with `"themeFromTv": false` in omarchy-link's `config.json`.
- Android sends the new `theme_set` event over Omarchy Link; LG/Samsung call `POST /v1/theme/set` on `omarchy-tv webos-serve` with the same code as Grok Bot. Documented in PROTOCOL.md. Tests: `omarchy-link/tests/test_theme_set.py`, `omarchy-tv/tests/test_webos.py`.

### Twenty new languages (draft, Android TV + LG webOS + Samsung Tizen)

- **OmarchyTV now speaks 23 languages.** New: French, Spanish, Portuguese (Portugal and Brazil), Dutch, Polish, Swedish, Danish, Norwegian (Bokmål), Finnish, Czech, Hungarian, Romanian, Greek, Turkish, Ukrainian, Russian, Arabic, Chinese (Simplified) and Japanese, on top of English, Italian and German. Every launcher string on Android TV (about 400) and on LG/Samsung (about 85, plus weather, days and months) is translated.
- **Language menu:** Launcher settings → Language cycles Auto → English → Italiano → … → 日本語, each shown in its own name. "Auto" follows the TV's language (Brazilian vs European Portuguese, any Chinese → Simplified, "no" → Bokmål).
- **Dates:** Chinese and Japanese show "11月2日 周一"; Hungarian, Chinese and Japanese use their own date order on Android.
- **Arabic** is right-to-left text in the same terminal layout (the screens are not mirrored).
- **Voice and Grok Bot follow the language:** speech recognition and spoken replies use the matching voice (fr-FR, pt-BR, ja-JP …). On LG/Samsung, "Auto" now also follows the TV for voice (before it always used English unless a language was picked).
- The new languages are machine-translated from English: corrections from native speakers are very welcome (see CONTRIBUTING.md). Tests check that every language has every string with the same placeholders (`TranslationsTest`, `webos/tests/i18n.test.js`).

### Boot screen (draft, Android TV + LG webOS + Samsung Tizen)

- **Omarchy TV boot screen.** When OmarchyTV starts, the screen powers on like a CRT (a bright line that opens to full screen), runs a 90s BIOS POST with an OTV block badge top right, then systemd lines as Arch prints them, auto-logs in, types `omarchy-tv`, draws the OMARCHY TV block wordmark row by row (as on Home) and fades to Home. About 7 s; any key skips it and no key reaches Home while it plays. Theme colours, Caskaydia font, light scanlines and glow.
- **Real data from your TV:** launcher version, TV model, RAM (counting up), display mode, active theme, number of apps. The network and omarchy-link lines really wait for the TV while their `[ *** ]` spinner turns (up to 2.5 s): `Connected to Wi-Fi "<name>", <ip>.` / `Connected via Ethernet, <ip>.` and `omarchy-link: connected to <PC name>.`; if the answer doesn't come in time the line shows `[ WARN ]` with what is known. On webOS/Tizen the network line says online/offline (the web app can't read the Wi-Fi name or IP) and the model is the real one when the TV exposes it. The ads and Couch lines are jokes.
- **Settings:** `bootScreen` = `"boot"` (default: once per TV boot on Android, at app start on webOS/Tizen), `"wake"` (also when the TV comes back from standby) or `"off"`; `bootFx` = scanlines and glow (default on). Android: omarchytv.json; webOS/Tizen: saved settings `cfg.bootScreen` / `cfg.bootFx` (no menu entry yet).
- One script on all platforms: `launcher/.../BootScript.java` and `webos/app/boot.js` (Tizen packs the same file). Tests: `BootScriptTest`, `webos/tests/boot.test.js` (also checks both platforms say the same lines with the same timings, and that the block font matches `BlockFont.java`).

### Agent Desktop (formerly Grok Bot Desktop Companion) v0.2.0

A dependency update, not a behaviour change: the TV side works exactly as before.

- **Tom Ballard's companion is now [Agent Desktop](https://github.com/tcballard/omarchy-plugin-grokbot-desktop) v0.2.0.** He renamed the project in that release; the plugin id (`io.github.tcballard.grokbot-desktop`) and its settings paths stay the same, so an update keeps your bot, replies and appearance. The 14 avatar shapes, the 11-colour palette and the eye geometry the TV draws are unchanged in v0.2.0, so the vendored copy only moved its version header.
- **The name follows his:** Settings → Plugins, the companion dialog, the chat panel and the credits now say Agent Desktop. `omarchy-tv plugins grokbot "<message>"` and the `grokbot` alias still work.
- **`omarchy-link` is built against his v0.2.0 tag** (commit `b6933e5`). v0.1.0 checkouts are still accepted and relayed with the same contract, and `OMARCHY_GROKBOT_DESKTOP_REF` can pin either tag.

### Android TV

- **Remote panes URL from the TV.** Logo menu → Widgets → "Remote panes" sets `remotePanes.url` without editing
  `omarchytv.json`. On some boxes (Android 14, Homatics Box R 4K Plus) the app's external files dir is 0700 and
  adb can't read or write it, so the menu was the only way in. Empty turns the panes off; a URL `RemotePanes.urlAllowed`
  refuses is not saved. Saving fetches the panes right away instead of after `refreshSec`.

### Fixes

- **OmaFire's fire is visible on LG and Samsung again.** The app runs from `file://` on webOS and Tizen, so the campsite image loaded from disk tainted the canvas: `getImageData()` threw and the wallpaper kept a blank frame while the sound played. The art now travels as a `data:` URI (`vendor/omafire/omafire-art.js`, generated from `campsite-approved.webp`) and keeps the canvas clean on every platform; if a TV still refuses to read the pixels, the wrapper paints the still campsite instead of nothing, and retries another art if the image fails to decode. Wes Grimes' `fire.js`, `sound.js` and `night.js` are untouched.

- **The Live screensaver fits every TV.** It sized its font, the term offset, the banner and the refresh sweep in `vw`/`vh`, which on LG and Samsung measure the real window while the whole page is a fixed 1920×1080 stage scaled to the panel: on a 1080p TV the text came out oversized and the glass panels no longer sat under the boxes. Everything now comes from the host element's own box (the font is fitted so the 112-column grid fills 95% of the width and 92% of the height) and is recomputed when the box changes, so the screen is identical at 1920×1080, 1366×768, 1280×720 or anything else, and the small widget on the PC follows the same rule. **And it now keeps clear of the picture a TV crops.** Many sets cut the outer edge (overscan: the 32" LG cuts about 4% a side), which took the top of the clock and the prompt off the screen. The font is fitted to the inner box (the panel minus 5% each side and 5.5% top and bottom) and the scene sits inside it, so a cropped edge clips margin and never text; checked at 1366×768 with and without a 5% crop.

- **A theme picked from the launcher page stays picked.** The Theme row on the launcher page changed the theme but left Random theme on, so the next return to Home could rotate it away again. Picking a theme there is now a manual choice like the Themes page: it turns the rotation off and resets the background to the new theme's first one ([#92](https://github.com/piermark/omarchytv/issues/92)).
- **The screensaver Clock row does something.** LauncherConfig read `screensaver.clock` and the row wrote it, but the native saver passed a hardcoded `false`, so the row saved a value nothing on screen used. The native logo (the "never black" placeholder and the fallback when the WebView fails) now takes the value, and OmarchyDream inherits it. On the aquarium screensaver the toggle still does nothing: that saver draws its own HUD and no clock, and the WebView path never drew one either ([#83](https://github.com/piermark/omarchytv/issues/83)).
- **OK is reachable from the D-pad in the prompt and city dialogs.** On some TV keyboards (the TCL one, for instance) UP from the keyboard's top row never leaves it and its Enter key is not a confirm, so after typing in Prompt name, Host name or the weather city search neither OK nor Cancel could be reached. The keyboard's Enter/OK now presses OK, and DOWN from the field points at it ([#86](https://github.com/piermark/omarchytv/issues/86)).
- **A logo picked on the TV wins over the PC's `screensaver.txt`.** The PC pushes its own text to the screensaver; picking a logo on the TV now keeps it. The new key `screensaver.pcText` is true by default, so anyone who never touched the row sees exactly what they saw before, and a **Screensaver from PC** row appears only when the PC has really pushed a text, to hand it back ([#84](https://github.com/piermark/omarchytv/issues/84)).
- **MCP port and tool names in the AI-assisted setup guide.** `docs/AI-ASSISTED-SETUP.md` sent people to port 8999 (the TV listens on 47800) and listed the PC bridge's tools under the TV endpoint; each server now has its own port and its own tools ([#76](https://github.com/piermark/omarchytv/issues/76)).
- **`CONTRIBUTING.md` rewritten for OmarchyTV.** It was another project's guide; repo layout, code style, how to run the tests, remote buttons and translations are now OmarchyTV's own ([#77](https://github.com/piermark/omarchytv/issues/77)).
- **`omarchy-link` runs as a service.** `session --daemon` ignores stdin EOF and keeps the session up until SIGTERM, which is what systemd and `/dev/null` stdin need; without the flag nothing changes, because the bar widget's session must still end when its stdin closes. A user unit to copy is in `pc-plugin/omarchy-link/README.md`, with a test of its own ([#79](https://github.com/piermark/omarchytv/issues/79)).
- **The Waybar widget no longer runs over its neighbour.** The widget reported the width of the button it fills, which is an icon slot of 27 px whatever the label says, so with the app name on the text was painted past its own box and into the next widget. It now measures the label it draws, with the same font and size, and reports that width plus its margins; a vertical bar keeps the glyph alone. Checked with `qmllint` only: Waybar does not run on this machine, so the geometry is not yet verified on screen ([#81](https://github.com/piermark/omarchytv/issues/81)).

### LG webOS / Samsung Tizen 2.13.11 (draft, not released)

LG and Samsung only. Android TV is unchanged in this build: Android users stay on the current Android release (2.13.8); Android work resumes separately.

- **Weather: search any city (#88).** "Search city…" now uses what you type: it asks Open-Meteo's geocoding (no key, the same service and query as the Android launcher) and lists up to 6 matches. A curated list of 58 cities (world capitals and key APAC cities, plus the old 5) filters as you type and stays as the offline fallback.
- **Pair the PC you type (#5, point 4).** In "Pair Omarchy Linux PC", a valid typed `host[:port]` adds "Connect to …" as the first item. The old items are still there.
- **No placeholder data (#5, point 10).** The terminal pane shows OmarchyTV's real uptime (no fixed +42 min) and online/offline instead of a fixed "Wi-Fi"; the AI pane shows "—" instead of made-up amounts when the PC doesn't send them.
- **Screensaver fixes by @OldJobobo:** block art without glyph gaps ([#98](https://github.com/piermark/omarchytv/pull/98)), text effects across the full screen ([#100](https://github.com/piermark/omarchytv/pull/100)); top-bar clock vertically centred ([#99](https://github.com/piermark/omarchytv/pull/99)).
- **Docs:** webOS 25 reported working on an LG 55QNED80T6A by @Imacx-maria (#95).

### Earlier unreleased notes

- **Top bar focus loops.** ◀ on the menu logo goes to the last icon, and ▶ on the last icon goes to the menu logo (the floating companion, when shown, is still the stop after the last icon). Hidden items are skipped as before.
- **Home widgets keep one column.** With only one top-row widget on, it no longer stretches across the whole row.
- **webOS 4.0: dock and grids lay out in a row (#72).** compat.js now also rewrites the stylesheet when CSS grid is missing (Chrome 53), not only when CSS variables are; the stage is re-fitted after load for engines that report the window size late.
- **Tizen 5.5: HDMI inputs open the HDMI source (#87).** On Tizen 5.5 and older, selecting HDMI hides OmarchyTV instead of launching the TV viewer, which restored Samsung TV Plus. TV tuner and Tizen 6+ keep the viewer hand-off.

## [2.13.8] — 2026-10-31 (`versionCode 25`; webOS 2.13.8, Tizen 2.13.8)

Final 2.13.8 release for Android TV, LG webOS and Samsung Tizen. It is the `2.13.8-testing2` build that I tested on my Sony BRAVIA, with only the version number changed.

- **Grok Bot Direct mode, with the PC off.** When no PC is linked or the PC can't be reached, the TV asks your own Grok Bot webhook routine and gets the reply back through ntfy.sh on a random `otv-…` topic. Your webhook URL and key stay on your TV. Guide: [docs/GROKBOT-DIRECT.md](docs/GROKBOT-DIRECT.md).
- **Fix: the in-app mic.** Direct mode listens with the in-app SpeechRecognizer, so the words you say on Android 9 (Sony) now reach the chat. The old recognizer intent is the fallback.
- **Fix: video playback.** `play_video` plays the video the routine sends. When it only has a title or query, it becomes a YouTube search (`search_youtube`).
- **Spoken replies in your language.** The reply's `lang` picks the voice language.
- **Optional "Grok voice (xAI)"**, off by default: it reads replies with xAI's text-to-speech and falls back to the system voice on any error or after 8 s.
- **The Blue key launches Grok Bot.** The docs now explain PC mode (Tom Ballard's Grok Bot Desktop Companion on the PC, unchanged) vs Direct mode.
- **Lights / Ambilight tested on a Sony BRAVIA:** OmarchyTV finds the Philips Hue hub on the LAN, syncs the lights with the theme colour, and turns them off when you leave the launcher. How it works and how to connect it: [docs/LIGHTS.md](docs/LIGHTS.md).

### Testing builds that led to 2.13.8

Testing build `2.13.8-testing2` (`versionCode 24`, Android only): Grok Bot diretto now listens with the in-app SpeechRecognizer (`RECORD_AUDIO`, asked at first use) and shows "🎤 Listening…" with partial results. On Android 9 (Sony), Google's recognizer activity heard the words but never returned them. The old intent is still the fallback. On all three platforms, the reply's optional `lang` picks the voice language. A `play_video` with only a `query`/`title` becomes a YouTube search, `open_app` accepts `app` as an alias for `name`, and the chat shows a line when an action is dropped.
- Lights: tested on real hardware on Oct 31, 2026 (Sony BRAVIA 4K GB, Android TV 9, 2.13.7-testing). OmarchyTV finds the Philips Hue hub (bridge) on the LAN automatically and the lights sync to the active theme's colour; theme colour while the launcher is on screen, off when leaving OmarchyTV ("Quando esco dal launcher"). No other TV models tested yet.
- Grok Bot diretto: optional "Voce di Grok (xAI)" (off by default) on Android TV, webOS and Tizen; falls back to the system voice on any error or after 8 s.

Testing build `2.13.8-testing` (`versionCode 23`; webOS 2.13.8, Tizen 2.13.8).

- **Grok Bot diretto (senza PC)** on Android TV, LG webOS and Samsung Tizen. With no PC companion linked, the TV asks your own Grok Bot webhook routine and gets the reply back through ntfy.sh on a random `otv-…` topic. It shows and speaks the reply (a "Leggi risposte ad alta voce" toggle, on by default) and runs one action: `play_video`, `open_app` or `search_youtube`. Local app commands still run first. The PC companion, Ask and its agents are unchanged. The webhook URL and key stay on the TV, and the key is masked. Guide: [docs/GROKBOT-DIRECT.md](docs/GROKBOT-DIRECT.md). Privacy: anyone who knows the topic can read the replies on ntfy.sh.

Testing build `2.13.7-testing` (`versionCode 22`; webOS 2.13.7, Tizen 2.13.7). It is the first compiled build of the 2.14 work below. All 110 JUnit tests and 72 node tests pass.

- **Grok Bot is now OmarchyTV's default assistant, built on Tom Ballard's Grok Bot Desktop Companion v0.1.0.** Thank you, Tom ([@tcballard](https://x.com/tcballard)), for the companion and for the MIT licence that lets me bring it to the TV. I built against his tag `v0.1.0` (commit `a2efb00`).
  - **webOS and Tizen:** the companion in a corner now draws Tom's own avatar: his 14 shapes, his 11-colour palette and his capsule eyes. I vendored his `qml/shapes.js`, `palette.js` and `face.js` unchanged (MIT header) into `webos/app/vendor/grokbot/` (regenerate with `webos/tools/vendor-grokbot.py`). It bobs, blinks (sometimes twice), glances around, falls asleep after two idle minutes and drifts a few pixels to avoid burn-in. Settings: shape, colour (or follow the PC bot), size, corner, name badge, animation, agent, and on/off.
  - **Ask it from the TV:** Blue opens the chat, holding Blue opens it by voice (Web Speech API where the TV has it). On Tizen, the remote's Search/voice key opens it when the TV lets apps register that key. On webOS the Magic Remote mic stays with the system. Replies come from the Grok Bot on your PC through a new bridge endpoint (`POST /v1/grokbot/ask` on `omarchy-tv webos serve`, protected by an 8-character ask code printed by the bridge). The chat keeps per-bot history and shows an unread dot. You can switch bots from the PC roster. grok.com stays available as the other agent and as the fallback.
  - **Android TV, same avatar as webOS/Tizen:** the corner companion and the chat header now draw Tom's 14 shapes, 11-colour palette and eyes, with his poses (thinking while it waits, happy or alert on the reply). It bobs, blinks (sometimes twice), glances around, sleeps after two idle minutes (any key wakes it) and drifts a few pixels against burn-in. An unread dot shows replies and PC bubbles that arrived while the chat was closed. Settings → Grok Bot gains shape, colour (or follow the PC bot), size, name badge, animation and agent (Grok Bot or Ask). The geometry is generated from the same vendored files (`launcher/tools/gen-grokbot-avatar.py` → `GrokbotAvatarData.java`, MIT header kept), and `GrokbotAvatar.java` ports his `face.js`. `launcher/tools/test_grokbot_avatar.py` checks the data and the Java face math against his JS. The home tile keeps the orb unless it mirrors a PC bot.
  - **Android TV:** the mic/Search key now opens the companion by voice by default (`"voiceKey": "companion"`). `"launcher"` (Walker) and `"assistant"` (Google Assistant) are still one click away in Settings → Assistant. `VOICE_COMMAND` and `SEARCH_LONG_PRESS` now reach it too. The chat keeps the last 30 lines per bot. Ask and its AI providers (Claude Code, Codex, Hermes and the others) are unchanged.
  - **Everywhere:** "open Netflix", "apri YouTube" or "starte Spotify" opens a matching installed app right away, with fuzzy matching on the app names. When a reply contains a link you get a button for it: YouTube links play in the YouTube app (or in Cinemarchy's embed when that's on), other links open in the browser, and nothing opens until you press OK.
  - **PC (`omarchy-link`):** built against his v0.1.0 tag. It handles his exit code 10 (the webhook accepted the question and the answer arrives on the PC companion later; the TV says so), reads `grokbot-desktop.json` (webhook or agent dispatch), uses his new palette, returns the links in each reply, and adds `sync_roster()` for his `bin/grokbot-sync`. Tests for all of it.
- **Fix (Android TV): the home app row now follows Layout → App size.** The v2.x home row always showed 6 tiles; it now shows 4 / 5 / 6 / 7 (large / medium / small / compact), as the menu label says. Tiles stay 16:9, the app window gets lower with more per row, and the grokbot box stays just above it. ◀▶ still steps tile by tile and scrolls to apps past the edge. Test: `AppSizeTest.homeRowFollowsAppSize`. Thanks, @optip ([#67](https://github.com/piermark/omarchytv/pull/67)).
- **Fix (Android): ◀▶ in the top bar no longer gets stuck on the last workspace when some are hidden.** Hidden workspace slots are skipped, so with 4 workspaces ▶ from "4" now reaches the right-hand icons (Cinemarchy, Wi-Fi, Bluetooth, volume, inputs, screen). The 🚀 SpaceX TV link is now reachable with the D-pad too, between the workspaces and the icons, when the plugin is on. No wrap-around at the ends, as before. Test: `BarFocusTest`. Thanks, @optip ([#68](https://github.com/piermark/omarchytv/pull/68)).
- **Remote panes over LAN http:** `remotePanes.url` in `omarchytv.json` now also accepts `http://` to a literal private or link-local address (10/8, 172.16/12, 192.168/16, fc00::/7, link-local), the same rule as the web tiles, e.g. Node-RED at `http://192.168.1.20:1880/omarchytv/panes.json`. Host names and public addresses over http are still refused; HTTPS works as before. The rule is checked when the config is read and again before each fetch (`RemotePanes.urlAllowed`, `LanHttpDataSource.lanHost`, `RemotePanesUrlTest`). Thanks, @optip ([#69](https://github.com/piermark/omarchytv/pull/69)).
- **Android TV: the Blue key opens the Grok Bot companion chat, as on webOS/Tizen**, for remotes whose Menu key never reaches apps (Sharp's Tools key). If `"assistant": {"key": "blue"}` gives Blue to Ask, Ask keeps it. Test: `CompanionPlacementTest`. Thanks, @andersonleite ([#65](https://github.com/piermark/omarchytv/pull/65)).
- **Fix (webOS/Tizen): Weather → "Automatic (from IP)" really locates the TV now** instead of always setting Alessandria. It asks ipapi.co, then ipwho.is (the same services as Android, no key), keeps only the city and coordinates, and keeps your current city if both fail. Test: `webos/tests/geo.test.js`. Reported by @Gybra ([#5](https://github.com/piermark/omarchytv/issues/5)).
- **Fix (Android, Fire OS): the HomeOverride home button no longer gives up after two Home presses.** Fire OS sends two window events per press; events for the same home activity within 1 s now count once, and only a takeover that actually starts counts against the loop guard (4 in 15 s), so a burst of stock-home events no longer keeps it tripped. Test: `TakeoverGuardTest`. Reported by @podzpau ([#58](https://github.com/piermark/omarchytv/issues/58)).
- **webOS/Tizen app on other TV browsers:** after the Vestel/Novatek field report by ekollof1 ([#66](https://github.com/piermark/omarchytv/issues/66), GitLab #4), a platform script loaded before `app.js` can now set `window.OMARCHY_LAUNCH(app)` (its own app launcher), `window.OMARCHY_PREFERS_24H` (what Clock "auto" means when the browser says `en-US`) and `window.OMARCHY_FIT_SCREEN` (size the stage from `screen / devicePixelRatio` when `innerWidth` ignores the real viewport). None of them is set on webOS or Tizen, so nothing changes there. Test: `webos/tests/hooks.test.js`.

### Fixed (Sony BRAVIA / Android TV report)
- Cinemarchy YouTube: "Play DHH inside YouTube embed" is now on by default (it works on Sony; an explicit off stays off). Videos go to the YouTube TV app (watch URL, then `vnd.youtube:`), the phone app, SmartTube, any handler, then the in-app embed, then the WebApp. Queued, PC-library and "From PC" YouTube links no longer go to the video player.
- Video player: a YouTube or googlevideo source that answers HTTP 4xx (expired signed stream, 403/410) opens the YouTube app when the video id is known. Every other error now shows a readable, localized message instead of `io_bad_http_status`.
- YouTube embed: a WebView that fails to start, fails to load, or loses its renderer hands off to the YouTube app instead of crashing.
- Grok Bot companion: ▶ past the last top-bar icon selects the floating face (ring + "OK: chat") and OK opens the chat. The Blue key still opens it directly. The duplicate "companion · ask" home tile only shows when the floating companion is off.
- Top bar: the SpaceX TV pill is centred in the same 44 px row as the Cinemarchy and Wi-Fi icons, and ◀▶ reach it.
- webOS/Tizen: the YouTube embed is on by default, and without a YouTube app the video opens in the embed, then the browser, instead of a toast.

### Fixed (web apps on Android 9+)
- SpaceX TV "Launches & Streams", Euronews Live and the other web apps no longer crash on Sony BRAVIA (Android 9). The `:web` process now has its own WebView data directory (`WebView.setDataDirectorySuffix`, set in the new `OmarchyApp`), so it no longer clashes with the WebView used by the YouTube embed (crbug 558377). Web app cookies and logins persist in that directory, but logins saved before this change have to be entered again once.
- If a WebView still can't start, the web app shows a toast and opens the page in the browser instead of crashing.
- Cinemarchy entries that point to a direct stream (`.m3u8` HLS or plain media) play in the native player. The WebApp is kept for web pages.

### Added (themes)
- Four MIT themes by Erik Johansson (@erikrjohansson): Neon Glow (7 neon wordmark wallpapers), Norrsken, Green Mosaic and Blue Mosaic, on Android, webOS and Tizen. That makes 32 bundled themes. The wallpapers are WebP at 1920x1080, which adds about 0.4 MB per package. I reviewed the other community themes, but their artwork is not clearly MIT (SpaceX/Audi photos, Unsplash, uncredited art, GPL), so I left them out. They are listed in THIRD-PARTY.md.

### Added (wallpaper)
- New "Always-animated wallpaper" setting, off by default. When it is off, the animated wallpaper plays once and then settles on the still image, as before. When it is on, it loops while Home is on screen and pauses behind video, Cinemarchy, the screensaver and other apps. Android: Settings → Wallpaper. webOS/Tizen: All settings.

### Changed (lights hub)
- Hue / Home Assistant lights now carry the active theme's colour only while OmarchyTV is on screen. Leaving it, whether for another app (Netflix, the YouTube app), screen off or standby, applies the new "When leaving the launcher" setting: Turn off (default), Restore previous (the state read before OmarchyTV painted them; off when none was read) or Keep on. On Android, Cinemarchy, the player and the other launcher screens count as inside, and a 2.5 s debounce covers the hand-over between them. On webOS/Tizen it follows visibilitychange, pagehide and relaunch. Nothing happens when Ambilight is off, and the Philips Ambilight TV LEDs are unchanged.

## [2.13.0-beta] — 2026-10-29 (pre-release, `versionCode 21`)

Artifacts: `omarchytv-release-2.13.0-beta.apk` (Android TV), `omarchytv-webos-2.13.0-testing.ipk` (LG webOS), `OmarchyTV-tizen-2.13.0-beta-unsigned.wgt` (Samsung Tizen, unsigned testing), `omarchytv-mobile-2.13.0-beta.apk` (phone), `omarchy-tv-pc-plugin-2.13.0-beta.tar.gz` plus separate `omarchy-tv` and `omarchy-link` tarballs, and `SHA256SUMS`.

- **PC plugin update (2.13.0-beta tarballs refreshed): Send to TV (Cinemarchy) in the Omarchy menu:** I added a "Send to TV (Cinemarchy)" row to the Omarchy menu (`Super+Alt+Space`, Omarchy 4.5+). It opens a file picker (zenity, kdialog or yad, otherwise a list of your newest videos in the Omarchy menu), finds a subtitle file with the same name (`.srt`, `.vtt` or `.ass`, which I convert to SRT) and runs `omarchy-tv send`; the result arrives as a notification. `share/install-file-manager.sh` adds it and `--uninstall` removes it, or use `omarchy-tv menu-entry install | remove | status`. I only touch my own `omarchytv-send` id in `~/.config/omarchy/extensions/omarchy-menu.jsonc`: your other entries stay, a `.bak` is kept, and a file that does not parse is left alone. Only the PC plugin changed.
- **README:** new "See it in action" section with an Aquarium GIF, a short clip with audio, and Android TV, webOS and Tizen screenshots (`docs/media/`).
- **Fix (webOS/Tizen): the Companion chat no longer opens the TV keyboard on open.** Focus starts on 🎤 Speak (or Send when the TV has no voice); the keyboard opens only when you move ▲ onto the text field. Other menus with a text field (Walker, city, PC address) still focus the field right away.
- **Tizen:** the page title now says Tizen instead of webOS.
- **Mobile 2.13.0-beta (`versionCode 21300`):** the TV address field accepts `IP:port` for Android 11+ Wireless debugging, a clearer message when the TV asks for ADB TLS, and the updater looks for `omarchytv-release-2.13.0-beta.apk`.
- **NOTICE:** credits brought in line with THIRD-PARTY.md (Last Horizon "Eyes Wide" permission from Erik Johansson, Tokyo Roadster wallpapers by Tom Ballard, Grok Bot ball mark, SpaceX TV plugin, Aquarium homage).

- **Cinemarchy 0.1.0-alpha (preview):** Cinemarchy now carries its own version inside OmarchyTV v2.13.0-beta, shown as an ALPHA badge next to the wordmark on Android, webOS and Tizen. It's an early preview: if something breaks or you'd like a feature, I'd love your feedback in a GitHub issue. — Marco

- **@dhh37 in Cinemarchy, live from the channel feed:** the old @dhh37 rows only opened the YouTube channel. Cinemarchy now reads DHH's public uploads feed (`youtube.com/feeds/videos.xml?channel_id=UCUkM9uMpWatT7gVWShgtKFw`) on open and every 6 h, caches it, merges it with a curated list of real uploads and marks videos since the last visit `NEW`. Offline it shows the cache or the curated list. Links and metadata only; nothing is downloaded. Android (`DhhFeed.java`) and webOS/Tizen (`webos/app/dhh.js`, new `[1] @dhh37` tab; the fake "Continue: Blade Runner…" rows and fake snippets are gone). Tests against a saved sample feed (`DhhFeedTest`, `webos/tests/dhh.test.js`).
- **Optional "Play inside Cinemarchy" (default off):** the official YouTube IFrame embed (`YoutubeEmbedActivity` on Android, an iframe overlay on webOS/Tizen) with a chapter rail (Start/25/50/75 %, ±30 s, keys 1-4) via `seekTo`. When YouTube refuses the embed (errors 101/150/153 and others) or it does not start in 20 s, it opens the YouTube app instead. No stream extraction. Toggle: Settings row, `:embed on|off`, or Cinemarchy `[4] Player & tools`; config `cinemarchy.embedPlayer`.
- **Grok Bot Companion (TV), experimental:** a floating bot in a launcher corner (mirrored shape and colour from the PC, idle blink, a 4 dp bob). It never takes D-pad focus by itself: on Android long-press Menu arms it, OK opens the chat, any other key disarms; on webOS/Tizen the Blue key or a click opens it. Settings: on/off, corner, offset (`plugins.companionOverlay`, `companionCorner`, `companionOffsetX/Y`). The chat panel takes the on-screen or a Bluetooth keyboard and, on Android, voice through the system speech recogniser. Answers come from Tom Ballard's companion through omarchy-link when the PC companion is present, otherwise from my Ask screen. On webOS/Tizen there is no omarchy-link channel, so questions open grok.com in the TV browser; voice there only works if the TV's web engine has the Web Speech API, otherwise keyboard only.
- **Grok Bot ball mark:** the floating companion, the chat header and the home tile now show Grok Bot's round orange ball with capsule eyes that blink and narrow when idle, in the active bot's colour when bridged. Redrawn from Tom Ballard's MIT `grokbot-desktop.svg` (credit in THIRD-PARTY.md).
- **Fix: Android crash when the wallpaper intro stops** (`stopWallpaperIntro` re-entered from the TextureView callback during `removeView`).
- **webOS build script:** `build-ipk.sh` reads the version from `appinfo.json` instead of a hard-coded 2.11.0.
- **PC bridge to Tom Ballard's Grok Bot Desktop Companion (experimental, tracks @tcballard's in-development branch):** `omarchy-link` detects his companion, mirrors the selected bot to the TV tile, relays TV questions over his IPC and returns the answers. Written against his v0.1.0: the version is read from his `manifest.json` or `VERSION`, and both the current branch and v0.1.0 are accepted. `OMARCHY_GROKBOT_DESKTOP_REF` re-points it to the `v0.1.0` tag when it is published. Tests use mocked IPC.
- **webOS/Tizen fixes:** placeholder text removed (fake SpaceX countdown, "approved on X" line in the companion dialog); `appinfo.json` version 2.13.0; Cinemarchy digit keys 1-4 now work; feed titles are HTML-escaped; Tizen `config.xml` gains `<access>` and the internet / application.launch privileges.
- **Android polish:** the Companion chat no longer pops the on-screen keyboard on open (focus starts on 🎤 Speak; the keyboard opens when you select the text field; typing on a Bluetooth keyboard jumps into the field). The fake "Starship · T-02:14:00" countdown in the top bar is gone: the SpaceX TV plugin link now just reads "🚀 SpaceX TV".
- **Fix:** Grok Bot rows on Android passed the question to Ask under the wrong extra, so it arrived empty.
- **A personal homage:** I made the ASCII Aquarium as my personal homage to the 1990s demoscene and to Future Crew's *Second Reality* (1993). All of the code, graphics and audio are original. Nothing was taken from their demo. — Marco Porro
- **Aquarium homage, "asciiquarium × Second Reality":** I rebuilt the default Aquarium (`webos/app/saver/homage.js`, `launcher/.../AquariumHomage.java`) as a demo in five parts (Surface, Descent, Mid waters, Abyss with a glenz vector, end credits with greetz to Future Crew, Kirk Baucom, DHH, @erikrjohansson, @tcballard). It has 8+ fish species, bubbles, a shark that eats fish, a moving OMARCHY castle, a porthole lens, copper bars, a VGA 8×16 scroller, Omarchy theme colours, depth lanes with parallax, and one depth value shared by the header and the ruler. It runs at a 30 fps cap; the web build uses a glyph atlas. Audio is an original tracker-style song at 48 kHz stereo with L R R L panning, attack/release envelopes, a part-dependent lowpass and reverb, rare arpeggios, and VU meters from real levels. Anti burn-in: slow pixel shift, HUD fade, nothing static. Inspired by asciiquarium by Kirk Baucom (GPL, no code/art copied).
- **Aquarium Classic kept:** the previous aquarium and its ST3 tune are still selectable as `aquarium-classic` ("Aquarium Classic") on Android TV, webOS and Tizen, with only bug fixes: full OMARCHY logo, removed the green `[OMARCHY · ABYSS CORE]` text, no overlaps (ST3 line on its own row, ticker/copper/scroller separated), sonar column dimmed behind the fish, creatures clipped before the ruler, anti burn-in pixel shift and HUD fade.
- **Fix: Aquarium `ABYSS CORE` logo missing the final `Y`:** the half-block art in `SUNKEN_TERM` (`AsciiSaverView.java`, `webos/app/saver/index.html`) had only 6 glyphs (`OMARCH`). I added the `Y` glyph and widened the frame so the full `OMARCHY` now renders on Android TV, webOS and Tizen.
- **Fix: webOS/Tizen Aquarium never started:** unescaped backslashes in the sprite strings of `webos/app/saver/index.html` were a JavaScript syntax error, so the web Aquarium showed a black screen. All sprite backslashes are now escaped.
- **Official Omarchy plugin catalog (browse-only):** `omarchy-tv plugins catalog [QUERY] [--url URL]` reads the real desktop registry `https://plugins.omarchy.org/catalog.json` (`stateSchemaVersion` 2). Entries are Omarchy desktop plugins, so they are listed with repo link and their PC install command (`omarchy plugin add … --enable`) only. By default only TV-relevant entries (media/visual tags or a TV manifest) are shown; desktop-only bar/shell/quickshell plugins are hidden unless `--all`. An entry is marked `TV ✓` only when a TV manifest with the same id exists (built-in or `plugins add`). Unknown fields are ignored and bad entries skipped. Tested against a saved sample (`pc-plugin/omarchy-tv/tests/fixtures/omarchy-catalog-sample.json`).
- **Subtitles for queued Cinemarchy items:** `omarchy-tv send URL --queue --sub FILE.srt|.vtt|URL`. Subtitle links are stored with the queue item; a local subtitle file is sent inline (max 1 MiB) and saved on the TV, because the PC is not serving it later. Queue playback and CH+/CH- skipping load each item's own subtitle track (Media3).
- **Wireless debugging pairing (Android 11+):** `omarchy-tv adb-pair HOST:PAIRPORT CODE [--connect HOST:PORT]` wraps platform-tools `adb pair` (6-digit code) and then `adb connect`.
- **Credits corrected:** SpaceX TV and Grok Bot companion descriptions now match the upstream READMEs (no invented stream lists); Tokyo Roadster wallpapers credited to Tom Ballard's MIT repo without the old review caveat.

### Added
- **Default Screensaver & Intro Wallpaper (`v2.13.0-beta`):**
  - Default screensaver is now **Second Reality Cyber-TUI Aquarium** (`saverMode = "aquarium"`, `saverArt = "aquarium"`) with **4-channel ScreamTracker 3 (`ST3·PM/FC`) procedural synth audio enabled by default** (`saverSound = true`, `M` to mute/unmute).
  - Initial default theme and intro wallpaper is **`last-horizon`** (`wallpapers/last-horizon/01-eyes-wide.webp` + `01-eyes-wide.mp4`, credited to **Erik Johansson** `@erikrjohansson` with explicit permission on X, Oct 26, 2026).
  - Added two independent toggles in **Settings → Themes** and **Settings → Wallpaper**: **Random theme** (`randomTheme`, default `true`) and **Random wallpaper / intro** (`randomWallpaper`, default `true`), which rotate across the 5 bundled animated intros (`last-horizon` `01-eyes-wide` and `cumulus` `01..04`) on Home resume and automatically lock when a user manually picks a theme or wallpaper.
- **Sandboxed Declarative Plugin Engine (`omarchy-tv plugins` + TV `/v1/plugins`):**
  - Added `omarchy-tv plugins [list|enable|disable|add|remove|sync|items|play|grokbot]` and sandboxed TV HTTP endpoints (`GET/PUT /v1/plugins`, `GET/POST/PUT /v1/plugins/grokbot`).
  - **SpaceX TV (`com.sighmon.spacex-tv`):** Built-in plugin based on **sighmon's** (`@sighmon`) MIT Omarchy bar widget [`sighmon/omarchy-spacex-tv`](https://github.com/sighmon/omarchy-spacex-tv). It reads the same hosted cache (`sighmon.com/spacex-tv/x-cache.json`) and shows a top-bar countdown pill plus links to SpaceX launches, SpaceX on X and Starship pages on Android TV, LG webOS and Samsung Tizen. (sighmon's separate Apple TV app `sighmon/spacex-tv` has no licence file, so nothing was taken from it.)
  - **Omarchy Grok Bot Desktop Companion (`io.github.tcballard.grokbot-desktop`):** Built-in plugin named after **Tom Ballard's** (`@tcballard`) MIT repo [`tcballard/omarchy-plugin-grokbot-desktop`](https://github.com/tcballard/omarchy-plugin-grokbot-desktop) (approved on X Oct 27, 2026). That repo is currently an Omarchy plugin starter; the corner companion with blinking capsule eyes (`[ ◉ ◉ ]` / `[ ▬ ▬ ]`) is OmarchyTV's own code.
- **Universal Android TV & Fire TV Compatibility (`minSdk 24`):**
  - Lowered `minSdk` from `26` to `24` (Android 7.0 Nougat / Fire OS 6+) with API-guarded font loading (`CastUi.font(Context)`), so Fire TV Sticks on Fire OS 6/7/8, Sony Bravia, Google TV, Nvidia Shield, Xiaomi, TCL, Hisense, and Sharp AQUOS all work out of the box from a single APK.
- **Send to TV** (`omarchy-tv send FILE|URL [--sub FILE.srt|.vtt|URL] [--queue] [--title T] [--at MM:SS]`): casts local files or links with optional subtitles; `--queue` adds to the Cinemarchy "From PC" row. File-manager integration: `share/applications/omarchy-tv-send.desktop` (by Marco) and a Nautilus script, installed with `share/install-file-manager.sh` (`--uninstall` to remove).
- **Samsung Tizen build (experimental, untested on hardware):** `tizen/build-wgt.sh` packages the webOS app as a `.wgt` with a Tizen key/launch shim; see `tizen/INSTALL-TIZEN.md`. The Tizen app IDs for YouTube/Netflix are unverified.
- **webOS hidden apps:** the Hidden apps menu now has localized labels, a "Show all hidden apps" entry, and drops ids of apps that no longer exist.
- **Phone companion:** the TV address field accepts `IP:PORT`, so ADB can use a port other than 5555 (saved as `adb_port`). Android 11+ Wireless debugging pairing (SPAKE2/TLS) is not implemented; the app now explains how to pair from a PC instead.
- **`omarchy_tv.wireguard` module:** pushes a WireGuard `.conf` to the TV and toggles a tunnel via the official WireGuard app broadcasts (needs "Allow remote control apps"). Not yet wired into the `omarchy-tv` command.

### Fixed
- `omarchy-tv iptv add --epg URL` no longer also saves the EPG URL as a playlist.
- M3U parsing: titles with commas inside quoted attributes.

### Credits
- Corrected wallpaper credits: Cumulus (erikrjohansson/omarchy-cumulus-theme, MIT, © 2026 Erik Johansson) and Tokyo Roadster (tcballard/omarchy-theme-tokyo-roadster, MIT, © 2026 Tom Ballard). The Eyes Wide intro was marked REVIEW (since cleared with author permission; Tokyo Roadster confirmed as Tom Ballard's MIT work on Oct 29, 2026) in `launcher/WALLPAPER-PROVENANCE.csv` because their media licence is not established. Removed incorrect attributions to repositories that do not exist.

## [2.12.0-beta] — 2026-10-25 (versionCode 20 — 26 MIT Themes & Original Wallpapers, Grok Bot & AI Hub, Native MCP Server, Sharp AQUOS & Scrollable Menus)

### Release Artifacts (`v2.12.0-beta`)
- **Android TV Launcher APK (`omarchytv-release-2.12.0-beta.apk`):** `versionCode 20`, SHA-256 `9dedc335fb1150afa6027f4123bd295bec8241a4c654842a6be65caff993f035`
- **PC / Mac Plugin (`omarchy-tv-pc-plugin-2.12.0-beta.tar.gz`):** `2.12.0-beta`, SHA-256 `2aef33b30e38eba6eb4355ad597bf382bb5e7210be59d7070d6b5f509765bd0c`
- **Android Phone Companion (`omarchytv-mobile-2.12.0-beta.apk`):** `versionCode 21200`, SHA-256 `42bb62aa6169c52afacc9b477d25f6f95fffe2eeea9f779394606e1a4e5ad0a4`
- **Signing Certificate SHA-256:** `90aa68d9f45e623eadfd349ab1eb66042356f95ff6347a4568c3f3a78f8ea33d`

### Added
- **26 MIT-Only Themes & Original Bundled MIT Wallpapers:**
  - Added 3 new 100%-MIT community themes with their original MIT wallpapers:
    - **`jade-horse`** ([dhh/omarchy-jade-horse-theme](https://github.com/dhh/omarchy-jade-horse-theme), MIT, © 2026 David Heinemeier Hansson): `01-ink-horse.webp`, `02-carved-jade-horse.webp`, `03-mountain-horses.webp`, `04-omarchy.webp`.
    - **`year-of-the-horse`** ([dhh/omarchy-year-of-the-horse-theme](https://github.com/dhh/omarchy-year-of-the-horse-theme), MIT, © 2026 David Heinemeier Hansson): `01-ink-horse.webp`, `02-paper-horse.webp`, `03-mountain-horses.webp`, `04-omarchy.webp`.
    - **`hermarchy`** ([archer-clawbot/omarchy-hermarchy-theme](https://github.com/archer-clawbot/omarchy-hermarchy-theme), MIT, © 2026 Archer Clawbot): `01-hermarchy-command.webp`, `02-hermarchy.webp`, `03-hermarchy.webp`, `04-omarchy.webp`.
  - Generated 3840×2160 flat two-color Omarchy wordmark wallpapers (`01-omarchy.webp`) for `last-horizon`, `solitude`, and `starship` using each theme's exact MIT `background` and `accent` colors, so all **26 bundled MIT themes** have at least one bundled 100%-MIT wallpaper.
- **Native Grok Bot · Omarchy TUI (`AskActivity`) + AI WebApps:**
  - **Grok Bot Omarchy TUI on Home Shelf:** Clicking the **Grok Bot** tile (`grokbot@tv:~$ > GROK BOT [ omarchy · tui ]`) on the Home screen opens the native Omarchy-styled TUI window (`BoxView` 2 px border, `grok bot · omarchy tui [<theme>]` legend, live 4K `WallpaperView` backdrop, `grokbot@omarchytv:~$` prompt, D-pad quick-action chips, voice & keyboard input).
  - **Standalone Local TV Commands + Paired PC AI Bridge:** Control themes (`theme jade-horse`, `next theme`, `themes`), 4K wallpapers (`wallpaper`), ASCII screensavers (`screensaver`, `speed slow|normal|fast`), installed TV apps (`open YouTube`, `apps`), and system/MCP status (`status`) directly on the TV without a PC, or stream answers from a paired PC's CLI (`grok`, `claude`, `codex`, `gemini`, `hermes`, `ollama`) over `OmarchyLink`.
  - **Built-in AI WebApps (`[ 🌐 grok.com ]` / `[ 🌐 web ▾ ]`):** Open **Grok Web** (`grok.com`), **Grok (X)** (`x.com/i/grok`), **ChatGPT**, **Claude**, or **Hermes** in the sandboxed `:web` process (`WebAppActivity`) with persistent cookies/DOM storage and D-pad cursor.
  - **Grok Bot & AI Hub** reachable from the Main Menu, Workspace 4 (`PC`), Workspace 5 (`System`), and `AI & terminal`.
  - Added `grok` (`Grok Bot`) and `hermes` (`Hermes Agent`) CLI/API providers to `omarchy-link` (`AUTO_ORDER` and `clis.py`).
- **Native MCP Server (TV `:8999/mcp` + PC `omarchy-tv mcp`):**
  - **TV Native MCP Server (`POST /mcp` & `POST /v1/mcp` in `LinkServer.java`):** JSON-RPC 2.0 MCP endpoint (`protocolVersion: "2024-11-05"`) authenticated via `OTV1` HMAC or `Authorization: Bearer <token>`, exposing `tv_get_status`, `tv_list_themes`, `tv_set_theme`, `tv_send_key`, `tv_launch_app`, `tv_cast_media`, `tv_show_notification`, and `tv_open_ai_webapp`. Advertises `"mcp"` in `/v1/status` capabilities.
  - **PC MCP Bridge (`omarchy-tv mcp [--stdio|--http] [--port 8990]`):** Stdio and HTTP JSON-RPC 2.0 MCP server with 256-bit Bearer token auth (`~/.config/omarchy-tv/mcp-token`, `0600`) and strict TV-only tool whitelist.
- **Screensaver Effect Speed:** Added `"screensaverSpeed": "slow" | "normal" | "fast"` (`Effect speed` in the Screensaver menu), scaling both `tte.js` WebView effects and the native ASCII fallback.

### Fixed
- **Issue #3 — Bundled MIT Wallpapers Overwritten by PC Sync & Non-Scrollable Theme Menu:**
  - Wrapped `AsciiMenu` rows in a `<ScrollView>` (`popup_inputs.xml` + `AsciiMenu.java` `scrollIntoView`) so long menus (including the 26-theme list) scroll smoothly past `matte-black` all the way to the bottom on 1080p TVs.
  - Added `Sync PC wallpaper` toggle (`syncPcWallpaper`, default `false`) in the Themes and Wallpaper menus so PC pairing/sync never overwrites the TV's bundled MIT wallpaper unless explicitly enabled.
- **Issue #4 — Sharp AQUOS & Multi-Brand Live TV Detection:**
  - Expanded `live_tv_packages` (`com.sony.dtv.tvx`, `jp.co.sharp.av.android.aquostvapp`, `com.google.android.tv`, `com.android.tv`, `org.dtvkit.inputsource`, `com.tcl.tv`, `com.hisense.tv.livetv`, `com.philips.tv.tvapp`) and added explicit `jp.co.sharp.av.android.aquostvapp/.TvActivity` fallback when TIF returns only internal tuner services.
- **Issue #5 — App Hiding & Unhiding Broken:**
  - Fixed `appTileMenu()` storing `pkg/activity` instead of `packageAt(position)` when hiding apps from the Home shelf or grid, updated `LauncherConfig.isHidden()` and `hiddenPage()` to normalize legacy `pkg/activity` entries and support `web:<id>` WebApp tiles, and added a direct **Hidden apps** row to Workspace 5 (`System`).

### Thanks
- **Anderson Leite** ([@x_andersonleite](https://x.com/x_andersonleite) / [@anderson-leite](https://gitlab.com/anderson-leite)): Sharp AQUOS testing, Issue #3, Issue #4, Issue #5 reports, and MR !1.
- **David Heinemeier Hansson** ([@dhh](https://x.com/dhh)): `jade-horse` and `year-of-the-horse` MIT themes & wallpapers.
- **Archer Clawbot**: `hermarchy` MIT theme & wallpapers.

## [2.11.0-beta-mobile] — 2026-10-24 (OmarchyTV Mobile — Universal Smart TV Phone Installer & Companion)

### Added (`mobile-companion/` — `omarchytv-mobile-2.11.0-beta.apk`)
- **OmarchyTV Mobile (`com.omarchytv.mobile`, `2.11.0-beta`):** Official MIT-licensed Android smartphone companion and wireless installer for **Android TV / Google TV, LG webOS, Samsung Tizen, and Hisense VIDAA** (`minSdk 26`, `targetSdk 34`, signed with the official OmarchyTV release certificate `90aa68d9f45e623eadfd349ab1eb66042356f95ff6347a4568c3f3a78f8ea33d`).
- **Pure-Java Wireless ADB over TCP (`AdbTcpClient.java`):** 2048-bit RSA keypair generation, 524-byte Android `RSAPublicKey` struct encoding, `CNXN`/`AUTH` handshake over `:5555`, binary `sync:` (`SEND`/`DATA`/`DONE`/`OKAY`) `.apk` upload, `pm install -r`, and 1-tap default Home launcher pinning.
- **HMAC-SHA256 `omarchy-link` Client (`OmarchyLinkClient.java`):** Parallel `/24` LAN subnet scanner (`:8999`, `:5555`, `:47800`, `:8001`), dual-header HMAC-SHA256 signing (`Authorization: OTV1` + `X-Omarchy-Signature`), live switching across all **23 official Omarchy themes**, tactile D-Pad & media remote, AI/terminal prompt sender, custom wallpaper upload, and custom app banner upload.
- **Safe Reversible Brand Debloat (`DebloatProfiles.java`):** Non-destructive `--user 0` bloatware disable & 1-tap restore profiles for **Sony Bravia**, **Google TV Streamer**, **Sharp AQUOS**, **TCL**, **Hisense**, and **Xiaomi**, guarded by a hardcoded `PROTECTED_PACKAGES` denylist.
- **LG webOS Phone Bridge & Universal WebTV Server (`WebOsBridgeServer.java`):** Embedded `:8765` HTTP bridge server implementing `/v1/status`, `/v1/themes`, `/v1/wallpaper`, `/omarchytv.ipk` (with Debian `!<arch>` and `appinfo.json` inspector), and `/tv` Universal 1080p HTML5/Canvas OmarchyTV Launcher for Samsung Tizen (`:8001` SmartView auto-launch) and Hisense VIDAA TVs.
- **Dual-Mirror Release & Theme Client (`GitLabReleaseClient.java`):** Resolves `.apk` and `.ipk` releases and live `omarchy_themes.json` across both GitLab (`projects/87958120`) and GitHub (`piermark/omarchytv`) with SHA-256 verification.

All OmarchyTV releases stay available on both [GitHub Releases](https://github.com/piermark/omarchytv/releases) and [GitLab Releases](https://gitlab.com/piermark/omarchytv/-/releases).
Every APK is signed with the same certificate (SHA-256 `90aa68d9f45e623eadfd349ab1eb66042356f95ff6347a4568c3f3a78f8ea33d`),
so each version installs over the previous one.

## 2.11.0-testing (LG webOS Edition) — 24 October 2026

Experimental **`testing`** release (not beta) bringing OmarchyTV `2.11.0` to **LG webOS TVs** as an `.ipk` package (`com.omarchytv.home`), along with an updated dual-platform PC plugin (`omarchy-tv-pc-plugin-2.11.0-testing.tar.gz`). The Android TV `2.11.0-beta` release is unchanged. Community feedback from LG webOS TV users is welcome!

- **LG webOS App (`omarchytv-webos-2.11.0-testing.ipk`)**:
  - All 23 official Omarchy themes (`omarchy_themes.json`), Tom Ballard's *"Liftoff Sunset"* default wallpaper for Tokyo Night, and the 20 MIT Omarchy wordmark wallpapers.
  - Workspaces `1`–`5` (`home`, `tv`, `apps`, `pc`, `sys`), animated ASCII `OMARCHY` logo, and all 37 `tte.js` screensaver effects.
  - Includes all `2.11.0` improvements: `°C / °F` temperature unit switch in the Weather menu, full English / Italian / German localization (`weather`, `omarchy · pc`, `ai credits · pc`, `system`, `theme`, `up`), and non-overlapping top box titles.
  - Native LG webOS Luna Bus (`luna://com.webos.applicationManager/launch`) app launching and full Magic Remote (D-pad, pointer/cursor, number keys `1`–`5`, and webOS Back `461`) support.
- **PC Plugin (`omarchy-tv-pc-plugin-2.11.0-testing.tar.gz`)**:
  - Added `.ipk` package validation and `ares-install` support to `omarchy-tv update`.
  - Added `omarchy-tv webos-serve` (`--port 8765`) LAN HTTP + CORS bridge (`/v1/status`, `/v1/themes`, `/v1/wallpaper`) for live PC telemetry and theme sync on LG webOS TVs.
  - Full details and installation guide: [webos/INSTALL-WEBOS.md](webos/INSTALL-WEBOS.md) and [webos/RELEASE-2.11.0-testing-webos.md](webos/RELEASE-2.11.0-testing-webos.md).

## 2.11.0-beta — 23 October 2026 (versionCode 19)

Defaults are unchanged from 2.10.2-beta: every new option is off until you turn it on. Same bundled wallpapers as
2.10.2-beta (default: Tom Ballard's "Liftoff Sunset" for Tokyo Night).

### Fixes
- **Apps missing on Android 11+ TVs** (issue #2): the manifest now declares `<queries>` for `MAIN` + `LEANBACK_LAUNCHER`
  and `MAIN` + `LAUNCHER`, so Netflix, Prime Video, Disney+ and other apps show in the dock and grid on Android 11+.
  No `QUERY_ALL_PACKAGES`. No change on Android 8/9.
- **Google TV Wi-Fi**: `com.google.android.tungsten.setupwraith` is never disabled; `tools/disable.sh` / `disable.ps1`
  skip it even if a list includes it, and docs/DEBLOAT.md lists it as "never touch". Home is set with
  `cmd package set-home-activity`. DNS / `private_dns_*` are never touched.
- **TV tile**: `"tv": {"enabled": false}` now also hides the TV tile in the home row.
- **Translations**: the "weather", "system", "theme" and "up" labels were hard-coded in Italian; they now follow the
  TV language (English, Italian, German). An English TV shows no Italian text.
- **Box titles**: the titles of the top boxes (weather, omarchy · pc, ai credits · pc) no longer overlap the border line.

### New (off by default)
- **°C/°F**: Weather menu → "Temperature unit" (`"tempUnit": "F"` in omarchytv.json; default °C). Works with the
  manual city ("Search city…"); "Automatic (from IP)" stays the default.
- **Custom app banners**: `banners/<package>.png` in `Android/data/com.omarchytv.home/files/`, or pushed from the PC with
  `omarchy-tv icons list | push | delete` (PNGs in `~/.config/omarchy-tv/banners/<package>.png`). TV endpoints
  `PUT/DELETE /v1/banners/<package>`, `GET /v1/banners`, capability `banners`. Without a file the app's own banner is used.
- **Pane timestamps**: `PUT /v1/widgets` panes may carry `"at"` (unix seconds); without it the push time is used, as before.
- **PC plugin**: Italian/English UI following the system language (or the `language` config key); the new
  `icons` subcommand. All other commands are unchanged; with an older launcher the plugin says banners are unsupported.

### Unchanged
- Default theme, wallpapers, layout, menus, screensaver, Omarchy Link protocol and all existing settings.

### Thanks
- Michael Pfeifer ([@TheFifeDawg](https://x.com/TheFifeDawg)): Google TV feedback, the setupwraith Wi-Fi issue, the
  `<queries>` diagnosis and the TV tile bug.
- [@ilafayajose](https://gitlab.com/ilafayajose): issue #2 report (Noblex/Hisense, Android 11), diagnosed by @TheFifeDawg.
- @wielorzeczownik: the box title / border overlap report.

## Older versions
- 2.10.2-beta, 2.10.1-beta, 2.10-beta: see [launcher/docs/RELEASE-NOTES-2.10-beta.md](launcher/docs/RELEASE-NOTES-2.10-beta.md).
