# OmarchyTV

**OmarchyTV is an Omarchy-style home screen (launcher) for your TV.** It replaces the stock home screen with a keyboard-and-remote friendly interface inspired by the Omarchy desktop: Hyprland-style tiled panels, Omarchy themes and wallpapers, and Omarchy Pulse as the screensaver. It is for people who run [Omarchy](https://omarchy.org) on their PC and want the same look on the TV, and for anyone who wants a clean, themeable TV home screen.

It runs on Android TV and Google TV (Android 7+). LG webOS, Samsung Tizen and Hisense VIDAA builds are experimental. With the optional PC plugin it links the TV to your Omarchy PC or Mac, and a native MCP server lets AI agents talk to the TV.

OmarchyTV is an **unofficial community project built on Omarchy** by David Heinemeier Hansson ([@dhh](https://x.com/dhh)). It is not affiliated with or endorsed by Omarchy.

Highlights: Omarchy Pulse as the screensaver (the real sky over you, live), an arcade where your phone is the gamepad, a native Omarchy TUI Grok Bot assistant, 33 MIT themes with TV wallpapers, a desktop link to your Omarchy PC / Mac, a native MCP server, and an Android smartphone wireless installer.

Created by **[Marco Porro](https://www.marcoporro.it)** ([x.com/MarcoPorro](https://x.com/MarcoPorro) · [www.marcoporro.it](https://www.marcoporro.it))

Official Synchronized Repositories: **[GitHub (`github.com/piermark/omarchytv`)](https://github.com/piermark/omarchytv)** · **[GitLab (`gitlab.com/piermark/omarchytv`)](https://gitlab.com/piermark/omarchytv)**

Published: **26 December 2026 (latest release: 2.26.0 — Android TV launcher, LG webOS, Samsung Tizen, the Omarchy Link plugin and `omarchy-tv`; Hisense VIDAA experimental)** (`versionCode 39`) · Mobile Companion **2.13.0-beta** · Cinemarchy **0.1.0-alpha** · License **MIT**

[![OmarchyTV 2.21: your TV, wired into your AI agents. Click to watch the 68-second video](docs/media/omarchytv-2.21.png)](docs/media/omarchytv-2.21.mp4)

https://github.com/user-attachments/assets/13760cd7-a92b-41d0-9f0f-252ed7c78f7c

*OmarchyTV 2.21 in 68 seconds: click the picture for the video (MP4, 6 MB, with music; also on the [v2.21.0 release](https://github.com/piermark/omarchytv/releases/tag/v2.21.0)). Your AI agent asks the TV and you answer with the remote, builds and agent pages on the big screen, one theme for everything, MCP built in, lighter on 2 GB TVs. The 2.15 video (Pulse and the arcade) is [here](docs/media/omarchytv-2.15.mp4). Everything new in this release is in [What's New in 2.21.0](#whats-new-in-2210-versioncode-30), and earlier in [What's New in 2.20.0](#whats-new-in-2200-versioncode-29), [What's New in 2.15.1](#whats-new-in-2151-versioncode-28) and [What's New in 2.15.0](#whats-new-in-2150-versioncode-27).*

> [!WARNING]
> **Beta software.** Tested on Sony BRAVIA (Android 9), Google TV Streamer (Android 14), Sharp AQUOS, Noblex/Hisense (Android 11), LG webOS and the Android TV emulator. Some features may be missing on some TVs. It never roots or uninstalls anything, and you can always switch back to your stock home screen (see [INSTALL](launcher/docs/INSTALL.md)).

## Quick install

The latest release is **2.26.0**. All files and their SHA-256 checksums are in [Release Downloads & Checksums](#release-downloads--checksums-v2260).

| Your device | Get | Guide |
|---|---|---|
| Android TV / Google TV (Android 7+) | [`omarchytv-release-2.26.0.apk`](https://github.com/piermark/omarchytv/releases/download/v2.26.0/omarchytv-release-2.26.0.apk) | [Install with ADB or from your phone](#1-install-on-android-tv--google-tv--sony-bravia--sharp-aquos-2260) · [launcher/docs/INSTALL.md](launcher/docs/INSTALL.md) |
| LG webOS (experimental) | [`omarchytv-webos-2.26.0-testing.ipk`](https://github.com/piermark/omarchytv/releases/download/v2.26.0/omarchytv-webos-2.26.0-testing.ipk) | [webos/INSTALL-WEBOS.md](webos/INSTALL-WEBOS.md) |
| Samsung Tizen (experimental, unsigned) | [`OmarchyTV-tizen-2.26.0-unsigned.wgt`](https://github.com/piermark/omarchytv/releases/download/v2.26.0/OmarchyTV-tizen-2.26.0-unsigned.wgt) | [tizen/INSTALL-TIZEN.md](tizen/INSTALL-TIZEN.md) |
| Hisense VIDAA (experimental, served by your PC) | [`omarchytv-vidaa-2.26.0.tar.gz`](https://github.com/piermark/omarchytv/releases/download/v2.26.0/omarchytv-vidaa-2.26.0.tar.gz) | [vidaa/README.md](vidaa/README.md) |
| Omarchy Linux / macOS (PC plugin) | [`omarchy-tv-pc-plugin-2.26.0.tar.gz`](https://github.com/piermark/omarchytv/releases/download/v2.26.0/omarchy-tv-pc-plugin-2.26.0.tar.gz) | [PC plugin & MCP server](#4-pc--macos-plugin--mcp-server-omarchy-tv-pc-plugin-2260targz) · [pc-plugin/README.md](pc-plugin/README.md) |

Shortest path on Android TV, from a PC or Mac with `adb`:

```bash
adb connect <tv-ip>:5555
adb install -r omarchytv-release-2.26.0.apk
```

No PC? The [OmarchyTV Mobile](#option-b--install-wirelessly-from-your-android-smartphone-omarchytv-mobile-no-pc-needed) phone app installs it over Wi-Fi. Prefer a walkthrough? The [OmarchyTV Installer](https://x.ai/bot/kkVjmjPKhIb2atxHQPsfp) Grok Bot guides you step by step. TV-specific notes: [docs/INSTALL-TIPS.md](docs/INSTALL-TIPS.md).

## Contents

- [Quick install](#quick-install)
- [Screenshots and videos](#screenshots-and-videos)
- [Features](#features)
- [Release Downloads & Checksums](#release-downloads--checksums-v2260)
- [Installation & Usage Guide](#installation--usage-guide)
- [Compatible Devices](#compatible-devices) · [Tested TVs](#tested-tvs)
- [What's New](#whats-new-in-2260-versioncode-39) (release by release, newest first)
- [Cinemarchy 0.1.0-alpha](#cinemarchy-010-alpha-preview)
- [Themes](#all-33-bundled-mit-themes--repositories)
- [Documentation](#documentation)
- [Trademarks](#trademarks) · [Thanks](#thanks) · [Credits and Third-Party Software](#credits-and-third-party-software) · [Support](#support) · [License](#license)

---

## Screenshots and videos

![OmarchyTV 2.13.8 home on a Sony BRAVIA: Tokyo Roadster theme, Grok Bot companion, SpaceX TV pill, app row](docs/screenshots/home-sony-bravia.png)

*OmarchyTV 2.13.8 on my Sony BRAVIA: Tom Ballard's ([@tcballard](https://x.com/tcballard)) Tokyo Roadster theme and wallpaper (MIT, see [Credits](#credits-and-third-party-software)), Grok Bot companion and the SpaceX TV plugin by Simon Loffler ([@sighmon](https://x.com/sighmon)).*

**Animated wallpapers come alive when you open the launcher or press Home** (artwork and animations by [Erik Johansson](https://github.com/erikrjohansson), MIT). Click a frame to play the clip:

| Eyes Wide (Last Horizon) | Cumulus: Airship | Cumulus: Lighthouse |
|---|---|---|
| [![OmarchyTV home with the animated Eyes Wide wallpaper](docs/media/webos-home-eyes-wide-video.jpg)](https://github.com/piermark/omarchytv/raw/main/docs/media/webos-home-eyes-wide.mp4) | [![OmarchyTV home with the animated Cumulus airship](docs/media/webos-home-cumulus-airship-video.jpg)](https://github.com/piermark/omarchytv/raw/main/docs/media/webos-home-cumulus-airship.mp4) | [![OmarchyTV home with the animated Cumulus lighthouse](docs/media/webos-home-cumulus-lighthouse-video.jpg)](https://github.com/piermark/omarchytv/raw/main/docs/media/webos-home-cumulus-lighthouse.mp4) |

| Workspace 2 · TV | Workspace 4 · PC | Workspace 5 |
|---|---|---|
| ![TV](docs/screenshots/ws2.svg) | ![PC](docs/screenshots/ws4.svg) | ![Workspace 5](docs/screenshots/ws5.svg) |
| **Logo menu** | **Screensaver (tte effects)** | **Workspace 3** |
| ![Menu](docs/screenshots/menu.svg) | ![Screensaver](docs/screenshots/screensaver.png) | ![Workspace 3](docs/screenshots/ws3.svg) |

*Screenshots from the Android TV emulator (API 28, 1920×1080, English UI). The app
tiles (Netflix, Prime Video, YouTube, CHILI, RaiPlay) are the real app icons captured on a Sony KD-55XE9005 running
OmarchyTV; see [Trademarks](#trademarks).*

### See it in action (`2.13.0-beta`)

![Omarchy Aquarium: my homage to Future Crew's Second Reality, running on the webOS build](docs/media/aquarium-homage.gif)

*The new default screensaver, my Aquarium homage to Future Crew's* Second Reality *(all code, art and audio are mine).*

**🔊 [Watch the screensaver with sound (MP4, 0.9 MB)](https://github.com/piermark/omarchytv/releases/download/v2.13.0-beta/omarchytv-aquarium-demo-with-sound.mp4)** · [view in the repo](https://github.com/piermark/omarchytv/blob/main/docs/media/aquarium-homage-demo.mp4)

<video src="https://raw.githubusercontent.com/piermark/omarchytv/main/docs/media/aquarium-homage-demo.mp4" controls width="720"></video>

| Android TV · Home | Android TV · Cinemarchy 0.1.0-alpha | Android TV · Agent Desktop companion |
|---|---|---|
| ![Android TV home](docs/media/android-home.jpg) | ![Cinemarchy on Android TV](docs/media/android-cinemarchy.jpg) | ![Companion chat on Android TV](docs/media/android-companion-chat.jpg) |
| **LG webOS · Home** | **LG webOS · Cinemarchy** | **LG webOS · Plugins** |
| ![webOS home](docs/media/webos-home.jpg) | ![Cinemarchy on webOS](docs/media/webos-cinemarchy.jpg) | ![Plugins on webOS](docs/media/webos-plugins.jpg) |
| **Aquarium (homage, default)** | **Aquarium Classic** | **Samsung Tizen · Companion** |
| ![Aquarium homage](docs/media/webos-aquarium-homage.jpg) | ![Aquarium Classic](docs/media/webos-aquarium-classic.jpg) | ![Companion on Tizen](docs/media/tizen-companion-chat.jpg) |
| **OmarchyTV Arcade** | **OmaFire as a wallpaper** | **Live screensaver** |
| ![OmarchyTV Arcade game select](docs/media/webos-arcade.jpg) | ![OmaFire campfire wallpaper](docs/media/webos-omafire.jpg) | ![Live screensaver](docs/media/webos-live.jpg) |

*Android screenshots come from the Android TV emulator (API 28, 1920×1080). webOS and Tizen screenshots come from the web app in headless Chrome with a Tizen shim, not from a real TV. The Arcade, OmaFire and Live shots are rendered at 1920×1080 from the shipped app assets, which is the same code that runs on Android TV, LG and Samsung.*

---

## Features

### 1. Android TV Launcher (`com.omarchytv.home`)

#### Home screen, apps and Live TV

- **Authentic Omarchy Desktop Look on TV**: Hyprland-style windows (`BoxView` 2 px borders with `btop`-style cut-out legends), Waybar-style top bar, Walker-style fuzzy search (`long OK` or `Search`), and `CaskaydiaMono` font.
- **Workspaces 1–5**: `1` Home, `2` TV & Inputs, `3` All Apps, `4` PC Link & AI, `5` System & Settings. Switch workspaces with number keys `1–5` or the top bar.
- **One-Press Live TV & HDMI Inputs**: Supports Sony BRAVIA, Sharp AQUOS, Google TV, AOSP TV, DTVKit, TCL, Hisense, Philips, and standard Android TV Input Framework (`TIF`) channels.
- **Customizable Home Panels**: Toggle individual panels (Clock, Weather with `°C / °F` switch and auto-location, PC Stats, AI Credits, Deploys, Terminal) and move them on a **12×8 grid** with **Arrange panels**.
- **App Shelf & Hidden Apps Manager**: Reorder or pin favorite apps, hide unwanted system tiles (including optional Sony bloatware toggle), restore hidden tiles in Workspace 5 (`System → Hidden apps`), and push custom 16:9 PNG app banners (`omarchy-tv icons push`).
- **Racing widget (2.15)**: F1, MotoGP, Moto2, Moto3, NASCAR, Formula E and WEC weekends live from the official sources, with a countdown to the next session in the panel (2.15.1), and as a side panel of the Pulse screensaver (Android TV, LG, Samsung). In 2.20 the Motorsport column is 382 px, so Grand Prix names stay in full.

#### Themes and wallpapers

- **33 Bundled MIT Themes & 4K Wallpapers**: Instant live theme switching with bundled 4K WebP backgrounds, `"next wallpaper"` cycling, custom image support, procedural aurora fallback, and custom theme packs pushed from your PC.

#### Screensavers

- **Omarchy Pulse screensaver (2.15–2.20)**: Pulse's scenes with your city's skyline and the real sky over you (Sun, Moon, planets, stars), the planes overhead, the ISS and Starlink ("look up!"), launch countdowns, weather, air quality, earthquakes and the TV's own CPU/RAM/network, with no PC; the full Pulse (AI agents, workspaces, repos, panels, colours) with your Omarchy PC paired. Pulse stays the default in 2.20. The 2.20 host starts at full device pixels and steps down, never below 720p.
- **37 `tte.js` ASCII Screensaver Effects**: Runs all 37 `TerminalTextEffects` / `tte.js` animations in a dedicated `:saver` process with configurable idle timeout (`1 / 2.5 / 5 / 10 min` or `Never`), **Effect speed (`Slow / Normal / Fast`)**, native fallback for legacy WebViews, and Android Daydream (`OmarchyDream`) support.

#### Media, radio and games

- **Radiomarchy (2.20)**: Omarchy Radio on the TV, still-fractal Home wallpaper (the default in 2.20; since 2.21 Home is Last Horizon "Eyes Wide" again if you never picked a wallpaper), live fractals in the full-screen view and as a screensaver, demo mode with live beauty fractals on every TV. See [What's New in 2.20.0](#whats-new-in-2200-versioncode-29) and the [2.20 guide](docs/OMARCHYTV-2.20-GUIDE.md).
- **OmarchyTV Arcade (2.14–2.15)**: nine text-mode games, four of them for two players (PIPE DUEL, OMASLOT, PANE PONG, LAST WINDOW); on Android TV your phone is the gamepad (scan the QR in the arcade's sign, nothing to install).
- **Cast to TV (opt-in)**: Send videos, audio (Media3 ExoPlayer), images, text, and links from your paired PC/Mac directly to the TV.

#### Grok Bot and AI agents

- **Native Grok Bot · Omarchy TUI (`AskActivity`)**: Built-in terminal assistant on the Home shelf supporting standalone local TV commands, voice recognition, paired PC CLI streaming, and 1-click launch of full AI WebApps (`Grok Web`, `Grok (X)`, `ChatGPT`, `Claude`, `Hermes`).
- **GrokBot Office (2.20)**: optional, off by default. Your Grok Bot bots at their desks; Claude and ChatGPT through the paired PC, keys only on the PC. [docs/GROKBOT-DIRECT.md](docs/GROKBOT-DIRECT.md), [pc-plugin/omarchy-link/docs/OFFICE.md](pc-plugin/omarchy-link/docs/OFFICE.md).
- **The screen of your agents and dashboards (2.21)**: the TV is the theme server for your other apps (`GET /v1/theme`), with app tokens, live state and events, a JavaScript SDK, notifications and questions you answer with the remote, LAN pages full screen, diagnostics, and MCP from your tailnet or, behind Cloudflare Access, from the cloud. [What's new](docs/WHATS-NEW-2.21.md) · [docs/INTEGRATIONS.md](docs/INTEGRATIONS.md) · [Tailscale](docs/TAILSCALE.md) · [Cloudflare](docs/CLOUDFLARE.md) · [Raspberry Pi](docs/RASPBERRY-PI.md).
- **AI agents on the TV (2.21)**: approve Claude Code's actions with the remote, room panes and spoken reminders for Hermes and other agents, the Omarchy hook pack, a read-only couch console. [Remote access and AI agents guide](docs/REMOTE-AND-AI-GUIDE.md) · [2.21 user guide](docs/OMARCHYTV-2.21-GUIDE.md).

#### Plugins

- **SpaceX TV plugin (2.20)**: the top-bar pill is off by default. Turn it on in Settings › Plugins (SpaceX TV · Grok Bot); a setting already saved is kept.

#### Remote access

- **Tailscale (2.21)**: optional, off by default. Pair and use the TV over your tailnet; LG and Samsung through a Raspberry Pi subnet router. [docs/TAILSCALE.md](docs/TAILSCALE.md).

#### Safety and recovery

- **Crash Watchdog & Safe Debloat**: Independent `:watchdog` process that restores the stock launcher if 3 crashes ever occur within 5 minutes; safe debloat scripts use only reversible `pm disable-user --user 0` (never `pm uninstall`, never touching DNS or `setupwraith`).

### 2. PC / macOS Plugin (`omarchy-tv` + `omarchy-link`) — [pc-plugin/](pc-plugin/README.md)
- **SPAKE2 Pairing**: Pair with a 6-digit code shown on the TV; every request, response and event is signed with a per-PC `OTV1` HMAC-SHA256 token over LAN. On Android TV, since 2.23.1 the plugin encrypts everything it sends to the TV (AES-256-GCM, mandatory, no plaintext fallback): REST bodies, cast files and theme ZIPs (streamed in authenticated 64 KiB chunks) and WebSocket events, including AI questions and answers; it needs `python-cryptography` and a launcher 2.23.1 or newer for files and events. Request paths, headers, sizes and timing stay visible on the LAN, and URL or `--serve` cast streams are fetched by the TV from their source. On LG webOS and Samsung Tizen, `omarchy-tv webos serve` is plain HTTP protected by the ask code, with no encryption. See [PROTOCOL.md §9](pc-plugin/omarchy-link/docs/PROTOCOL.md#9-security-notes-and-limits-of-v1).
- **Live PC Telemetry**: Pushes CPU, RAM, active media player (`playerctl`), and deploy status every 5 seconds only while the TV Home screen is visible.
- **Theme Sync & Custom Theme Push**: Syncs your active Omarchy desktop theme to the TV (`omarchy-tv themes push` uploads custom themes & 4K wallpapers, up to 50 MB total on TV).
- **Zero-API-Cost AI CLI Bridge**: Answers prompts from the TV's **Grok Bot · Omarchy TUI** using your already-signed-in desktop CLIs (`grok`, `claude`, `codex`, `gemini`, `hermes`, or local `ollama`).
- **Native MCP Server (`omarchy-tv mcp`)**: Exposes your TV to desktop AI agents over stdio (`--stdio`) or localhost HTTP (`--http --port 8990`, bound to `127.0.0.1` with a 256-bit Bearer token in `~/.config/omarchy-tv/mcp-token`).
- **Low-Latency H.264 Desktop Screen Mirroring ("PC Screen")**: Streams your Linux desktop to the TV via `gpu-screen-recorder` or `wf-recorder`.
- **Wireless Updater (`omarchy-tv update`)**: Updates Android TV via `adb` (verifying signing certificate and versionCode) and LG webOS via `ares-install`.

### 3. Android Smartphone Companion (`OmarchyTV Mobile`, `178 KB`) — [mobile-companion/](mobile-companion/README-MOBILE.md)
- **No-PC Wireless TV Installer**: Scans your `/24` Wi-Fi LAN, downloads the latest release from GitLab/GitHub, verifies its SHA-256 checksum, performs a pure-Java 2048-bit RSA Wireless ADB handshake (`:5555`), installs OmarchyTV (`pm install -r`), and pins it as your default Home launcher in one tap.
- **Live Theme Switcher & Touch Remote**: Switch all **33 MIT themes** in real time, control the TV with a tactile D-Pad and media keys, upload custom phone photos as TV wallpapers, and run safe 1-tap reversible brand debloat (`pm disable-user --user 0` / `pm enable`).
- **LG webOS & Universal Smart TV Bridge (`:8765`)**: Serves themes/wallpapers to LG webOS TVs and hosts the full 1080p HTML5 OmarchyTV Web Launcher (`http://<phone-ip>:8765/tv`) for **Samsung Tizen** and **Hisense VIDAA** TVs.

---

## Release Downloads & Checksums (`v2.26.0`)

I sign every Android APK with the OmarchyTV release certificate (`SHA-256: 90aa68d9f45e623eadfd349ab1eb66042356f95ff6347a4568c3f3a78f8ea33d`), so `adb install -r` upgrades over `2.25.0` and earlier and keeps your settings. Everything is at 2.26.0 except the phone companion. The Hisense VIDAA package is experimental: your PC serves it to the TV's browser, see [vidaa/README.md](vidaa/README.md). The checksums of the files of a release are also in `SHA256SUMS` on it.

| File | Download | Platform | Version | Size | SHA-256 |
|---|---|---|---|---|---|
| **`omarchytv-release-2.26.0.apk`** | **[GitHub](https://github.com/piermark/omarchytv/releases/download/v2.26.0/omarchytv-release-2.26.0.apk)** · **[GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.26.0)** | Android TV / Google TV / Fire OS (experimental) (`com.omarchytv.home`, `minSdk 24`, `targetSdk 34`) | `2.26.0` (`versionCode 39`) | `22.0 MB` | `3e9d0ef7d1ef0f18916e4ed3832f40cc752bf7badfe634caca483fda79ce200d` |
| **`omarchytv-webos-2.26.0-testing.ipk`** | **[GitHub](https://github.com/piermark/omarchytv/releases/download/v2.26.0/omarchytv-webos-2.26.0-testing.ipk)** · **[GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.26.0)** | LG webOS TV (`com.omarchytv.home`, experimental) | `2.26.0` | `18.7 MB` | `864e716786421204cfbeb91d2285f8db31d0637cb77dc8ac68757cb86c6fc925` |
| **`OmarchyTV-tizen-2.26.0-unsigned.wgt`** | **[GitHub](https://github.com/piermark/omarchytv/releases/download/v2.26.0/OmarchyTV-tizen-2.26.0-unsigned.wgt)** · **[GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.26.0)** | Samsung Tizen TV (unsigned testing build, sign it with your own Samsung certificate in Tizen Studio; see [INSTALL-TIZEN.md](tizen/INSTALL-TIZEN.md)) | `2.26.0` | `18.9 MB` | `9bfd82deb91733de8674ef202fde2c192903a943647ab001108691e493dd2329` |
| **`omarchytv-vidaa-2.26.0.tar.gz`** | **[GitHub](https://github.com/piermark/omarchytv/releases/download/v2.26.0/omarchytv-vidaa-2.26.0.tar.gz)** · **[GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.26.0)** | Hisense VIDAA (experimental, served by your PC to the TV's browser: `omarchy-tv webos-serve --tv-app`; see [vidaa/README.md](vidaa/README.md)) | `2.26.0` | `18.9 MB` | `646e49ad86d89c272c84372ffbfd831e1e59cd1d6e0b2c49abcddcb501719c00` |
| **`omarchy-tv-pc-plugin-2.26.0.tar.gz`** | **[GitHub](https://github.com/piermark/omarchytv/releases/download/v2.26.0/omarchy-tv-pc-plugin-2.26.0.tar.gz)** · **[GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.26.0)** | Omarchy Linux / macOS (`omarchy-tv` + `omarchy-link`) | `2.26.0` | `2.6 MB` | `b0af1560eef55147ecd7aa1241d03ea106740232d178a24576aee0aa22f7edc4` |
| **`omarchy-tv-2.26.0.tar.gz`** | **[GitHub](https://github.com/piermark/omarchytv/releases/download/v2.26.0/omarchy-tv-2.26.0.tar.gz)** · **[GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.26.0)** | PC plugin `omarchy-tv` only | `2.26.0` | `145 KB` | `841912240b8a8e6ff810af8f36c5ddcd240051e39711f6965fcc9140bf89869f` |
| **`omarchy-link-2.26.0.tar.gz`** | **[GitHub](https://github.com/piermark/omarchytv/releases/download/v2.26.0/omarchy-link-2.26.0.tar.gz)** · **[GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.26.0)** | PC plugin `omarchy-link` only | `2.26.0` | `2.5 MB` | `934907314a2d7823f6b67810bb7bca42ae3000e4b6d3f81749c2dfc4a33577ee` |
| **`omarchytv-release-2.25.0.apk`** | **[GitHub](https://github.com/piermark/omarchytv/releases/download/v2.25.0/omarchytv-release-2.25.0.apk)** · **[GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.25.0)** | Android TV / Google TV / Fire OS (`com.omarchytv.home`, `minSdk 24`, `targetSdk 34`) | `2.25.0` (`versionCode 36`) | `15.1 MB` | `f5212d7e6f10213e7b716f20ccefa7be0209e19f8855a2792475d75eb863072c` |
| **`omarchytv-webos-2.25.0-testing.ipk`** | **[GitHub](https://github.com/piermark/omarchytv/releases/download/v2.25.0/omarchytv-webos-2.25.0-testing.ipk)** · **[GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.25.0)** | LG webOS TV (`com.omarchytv.home`, experimental) | `2.25.0` | `11.9 MB` | `7a87152f38ceb82a6731b2ee02dcba720ac74a102ea3b4892403cd49e2a3f876` |
| **`OmarchyTV-tizen-2.25.0-unsigned.wgt`** | **[GitHub](https://github.com/piermark/omarchytv/releases/download/v2.25.0/OmarchyTV-tizen-2.25.0-unsigned.wgt)** · **[GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.25.0)** | Samsung Tizen TV (unsigned testing build, sign it with your own Samsung certificate in Tizen Studio; see [INSTALL-TIZEN.md](tizen/INSTALL-TIZEN.md)) | `2.25.0` | `12.1 MB` | `ec8ffb95be9607d169e7b15c0f8912fb28eae8dd833242134ec65fb680793e52` |
| **`omarchytv-vidaa-2.25.0.tar.gz`** | **[GitHub](https://github.com/piermark/omarchytv/releases/download/v2.25.0/omarchytv-vidaa-2.25.0.tar.gz)** · **[GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.25.0)** | Hisense VIDAA (experimental, served by your PC to the TV's browser: `omarchy-tv webos-serve --tv-app`; see [vidaa/README.md](vidaa/README.md)) | `2.25.0` | `12.1 MB` | `8dea934b58f99a8638a483205afa8389cd57e5cf90260729c401f151f7504a17` |
| **`omarchytv-mobile-2.13.0-beta.apk`** | **[GitHub](https://github.com/piermark/omarchytv/releases/download/v2.13.0-beta/omarchytv-mobile-2.13.0-beta.apk)** · **[GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.13.0-beta)** | Android phone installer & companion (`com.omarchytv.mobile`, `minSdk 26`) | `2.13.0-beta` (`versionCode 21300`) | `177 KB` | `e45a5c0f7ccd662279d34e80ffbf4e9581061603012e8814e5941e8909b67f79` |
| **`omarchy-tv-pc-plugin-2.25.0.tar.gz`** | **[GitHub](https://github.com/piermark/omarchytv/releases/download/v2.25.0/omarchy-tv-pc-plugin-2.25.0.tar.gz)** · **[GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.25.0)** | Omarchy Linux / macOS (`omarchy-tv` + `omarchy-link`) | `2.25.0` | `2.6 MB` | `181bf7902c2d633453d1f209d368ecaf5dfd4bdcd26fe14d27190ef4f11951d3` |
| **`omarchy-tv-2.25.0.tar.gz`** | **[GitHub](https://github.com/piermark/omarchytv/releases/download/v2.25.0/omarchy-tv-2.25.0.tar.gz)** · **[GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.25.0)** | PC plugin `omarchy-tv` only | `2.25.0` | `144 KB` | `569bffbd1e60c06c3ebe37bcd96751cd720d5e4c556f1c10a1d1de55be2666f1` |
| **`omarchy-link-2.25.0.tar.gz`** | **[GitHub](https://github.com/piermark/omarchytv/releases/download/v2.25.0/omarchy-link-2.25.0.tar.gz)** · **[GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.25.0)** | PC plugin `omarchy-link` only | `2.25.0` | `2.5 MB` | `0a1b657a8381e85be17f4c4ec4684e5b2e27028a104059462a9477f368e35ed4` |

All releases are on **[GitHub Releases](https://github.com/piermark/omarchytv/releases)** and **[GitLab Releases](https://gitlab.com/piermark/omarchytv/-/releases)**. Full notes: **[CHANGELOG.md](CHANGELOG.md)**. Previous release: [v2.25.0](https://github.com/piermark/omarchytv/releases/tag/v2.25.0).

---

## Installation & Usage Guide

> **Want a hand?** I made [OmarchyTV Installer](https://x.ai/bot/kkVjmjPKhIb2atxHQPsfp), a Grok Bot that walks you through the install step by step on Android TV / Google TV, LG webOS or Samsung Tizen. It uses only the official releases from this repo, checks the SHA-256 with you, and follows the guides below. It never asks for passwords and has no access to my accounts or keys.

### 1. Install on Android TV / Google TV / Sony BRAVIA / Sharp AQUOS (`2.26.0`)

#### Option A — Install via ADB from a PC / Mac
1. On your TV, enable Developer Options: **Settings → Device Preferences → About → press Build 7 times**, then enable **USB debugging / Network debugging** in **Developer options** and note the TV's IP address.
2. Connect and install the signed release APK:
   ```bash
   adb connect <tv-ip>:5555
   sha256sum omarchytv-release-2.26.0.apk
   # Expected SHA-256: 3e9d0ef7d1ef0f18916e4ed3832f40cc752bf7badfe634caca483fda79ce200d
   apksigner verify --print-certs omarchytv-release-2.26.0.apk
   # Expected Signer #1 SHA-256: 90aa68d9f45e623eadfd349ab1eb66042356f95ff6347a4568c3f3a78f8ea33d
   adb install -r omarchytv-release-2.26.0.apk
   ```
3. **Set OmarchyTV as the default Home screen (optional):**
   ```bash
   adb shell cmd package set-home-activity --user 0 com.omarchytv.home/.MainActivity
   ```
4. **Set OmarchyTV as the system screensaver (optional):**
   ```bash
   adb shell settings put secure screensaver_components com.omarchytv.home/.OmarchyDream
   adb shell settings put secure screensaver_enabled 1
   ```

#### Option B — Install Wirelessly from Your Android Smartphone (`OmarchyTV Mobile`, no PC needed)
1. Install **`omarchytv-mobile-2.13.0-beta.apk`** (`177 KB`, SHA-256: `e45a5c0f7ccd662279d34e80ffbf4e9581061603012e8814e5941e8909b67f79`) on your Android phone.
2. Tap **Scan LAN** to auto-discover your TV on `:5555` / `:47800`.
3. Tap **1-Tap Install / Update OmarchyTV** — the phone downloads the release APK, verifies the SHA-256 digest, performs a 2048-bit RSA Wireless ADB handshake, installs the APK via `pm install -r`, and pins OmarchyTV as your Home screen.

Grok Bot without a PC: **[docs/GROKBOT-DIRECT.md](docs/GROKBOT-DIRECT.md)** (your own webhook routine, replies through ntfy.sh on a random topic).

Full step-by-step guide: **[launcher/docs/INSTALL.md](launcher/docs/INSTALL.md)** · Safe debloat: **[docs/DEBLOAT.md](docs/DEBLOAT.md)** · AI-assisted setup: **[docs/AI-ASSISTED-SETUP.md](docs/AI-ASSISTED-SETUP.md)**.

---

### 2. Using the TV Launcher & Remote Controls

- **Switch Workspaces (`1–5`)**: Press number keys `1`–`5` on your remote, or press **▲ Up** to focus the top Waybar and select `1` (Home), `2` (TV & HDMI Inputs), `3` (All Apps), `4` (PC Link & AI), or `5` (System & Settings).
- **Open the Main Omarchy Menu**: Click the `[ ☰ ]` icon on the top-left of the Waybar, or press the **MENU** key on your remote.
- **Open Walker Fuzzy Search**: Long-press **OK / Center** on the Home screen (or press the Search key) to search apps, themes, settings, and AI commands (`> grok bot`, `> ask`).
- **Switch Themes & 4K Wallpapers**: Open **Menu → Themes** (scrolls smoothly through all 33 MIT themes with D-pad ▲/▼) or **Menu → Wallpaper → Next background** (`Sync PC wallpaper` is off by default so your TV's bundled 4K MIT wallpapers are preserved).
- **Customize App Tiles & Hidden Apps**: Long-press **OK** (or press **MENU**) on any app tile to move it, pin/unpin it from the Home row, or select **Hide from launcher**. To unhide any app later, open **Workspace 5 (`System`) → Hidden apps**.

---

### 3. Using the Native Grok Bot · Omarchy TUI on Your TV

Click the **Grok Bot** tile (`grokbot@tv:~$ > GROK BOT [ omarchy · tui ]`) on the Home shelf — or open **Menu → Grok Bot & AI → Grok Bot (Omarchy TUI)** — to launch the native Omarchy terminal assistant.

You can interact using the **1-click D-pad quick-action chips** at the top of the window, your **TV voice remote (`[ 🎤 voice ]`)**, or the **`grokbot@omarchytv:~$` command prompt**:

| Command / Action | What It Does (Works Offline on the TV!) |
|---|---|
| `theme <name>` (e.g. `theme jade-horse`, `theme year-of-the-horse`, `theme hermarchy`) | Immediately switches the active Omarchy theme and loads its bundled 4K MIT wallpaper |
| `next theme` / `[ ⏭ next theme ]` / `[ 🎨 themes ▾ ]` | Cycles to the next MIT theme or opens the 33-theme popup selector |
| `themes` | Lists all 33 bundled MIT themes in the terminal transcript |
| `wallpaper` / `next wallpaper` / `[ 🖼 wallpaper ]` | Cycles through the bundled 4K wallpapers for the current theme |
| `screensaver` / `[ ✦ screensaver ]` | Starts the 37-effect `tte.js` ASCII screensaver immediately |
| `speed slow` · `speed normal` · `speed fast` | Sets the screensaver animation speed |
| `open <app>` (e.g. `open YouTube`, `open Netflix`, `open TV`) | Launches any installed Android TV app by name or opens Live TV |
| `apps` / `[ 📦 apps ]` | Lists all installed TV apps in the terminal window |
| `status` / `mcp` / `[ 📊 status ]` | Displays TV hardware, Android/SDK version, active theme/wallpaper, and the TV MCP endpoint (`http://<tv-ip>:47800/mcp`) |
| `web` / `grok.com` / `chatgpt` / `claude` / `hermes` / `[ 🌐 grok.com ]` / `[ 🌐 web ▾ ]` | Opens the full browser WebApp in the isolated `:web` process (`WebAppActivity`) with persistent login and D-pad cursor |
| *Any open-ended question* (when paired with a PC via `omarchy-link`) | Streams the answer from your PC's authenticated AI CLI (`grok`, `claude`, `codex`, `gemini`, `hermes`, `ollama`) with optional TTS readout |

---

### 4. PC / macOS Plugin & MCP Server (`omarchy-tv-pc-plugin-2.26.0.tar.gz`)

```bash
tar -xzf omarchy-tv-pc-plugin-2.26.0.tar.gz
cd pc-plugin
mkdir -p ~/.local/share ~/.local/bin
cp -r omarchy-link ~/.local/share/omarchy-link
cp -r omarchy-tv   ~/.local/share/omarchy-tv
ln -sf ~/.local/share/omarchy-link/bin/omarchy-link ~/.local/bin/omarchy-link
ln -sf ~/.local/share/omarchy-tv/bin/omarchy-tv     ~/.local/bin/omarchy-tv

# Pair with your TV (open Logo menu or Workspace 4 on TV → Connect Omarchy Linux):
omarchy-link pair <tv-ip> --code 123456
omarchy-tv

# Start the MCP server for Grok Bot / Claude Desktop / Cursor / Hermes:
omarchy-tv mcp --stdio                 # stdio MCP mode (JSON-RPC 2.0, protocolVersion 2024-11-05)
omarchy-tv mcp --http --port 8990      # HTTP MCP mode (127.0.0.1:8990, token in ~/.config/omarchy-tv/mcp-token)
```

On Omarchy the **bar widget** is the easiest way in: `omarchy plugin add https://github.com/piermark/omarchytv-plugin.git`, then `omarchy plugin enable com.omarchytv.link`. Install, pairing, the 11 tabs, troubleshooting and uninstall are in the **[widget guide](pc-plugin/omarchy-link/docs/GUIDE.md)**.

Full PC plugin documentation: **[pc-plugin/README.md](pc-plugin/README.md)** and **[pc-plugin/omarchy-tv/README.md](pc-plugin/omarchy-tv/README.md)**.

---

### 5. LG webOS and Samsung Tizen TVs — Experimental (`2.26.0`)
- **LG webOS:** `omarchytv-webos-2.26.0-testing.ipk`. Install guide: **[webos/INSTALL-WEBOS.md](webos/INSTALL-WEBOS.md)**.
- **Samsung Tizen:** `OmarchyTV-tizen-2.26.0-unsigned.wgt` is unsigned: sign it with your own Samsung certificate in Tizen Studio before installing. Guide: **[tizen/INSTALL-TIZEN.md](tizen/INSTALL-TIZEN.md)**.
- Both share the same web app (`webos/app`): Omarchy Pulse as the screensaver, the Arcade (nine games), Cinemarchy, the **Settings > System > Text size** option (90/100/115/130%), Cinemarchy 0.1.0-alpha, the Grok Bot companion (Blue key), the plugin marketplace and both Aquariums.

---

### 6. Feature guides

Every command below comes from `omarchy-tv --help` in this release. I tested these features with the unit tests, the Android TV emulator and the webOS/Tizen simulator, not yet on every real TV.

| Ambilight & Lights (webOS) | Grok Bot companion in a corner | Random theme / wallpaper toggles |
|---|---|---|
| ![Ambilight & Lights menu](docs/media/webos-lights.jpg) | ![Companion moved to the bottom-left corner](docs/media/webos-companion-corner.jpg) | ![Themes list with Random theme and Random wallpaper / intro](docs/media/webos-themes-random.jpg) |

| Tokyo Roadster by [@tcballard](https://github.com/tcballard): Wall Ride | Starlight | Ramp |
|---|---|---|
| ![OmarchyTV home with Tokyo Roadster, Wall Ride wallpaper](docs/media/webos-tokyo-roadster-wall-ride.jpg) | ![OmarchyTV home with Tokyo Roadster, Starlight wallpaper](docs/media/webos-tokyo-roadster-starlight.jpg) | ![OmarchyTV home with Tokyo Roadster, Ramp wallpaper](docs/media/webos-tokyo-roadster-ramp.jpg) |

#### Wireless Extended Display (PC → TV, Hyprland, experimental)
```bash
omarchy-tv screen extend                 # 1920x1080@30 by default
omarchy-tv screen extend 1280x720@30 --audio
omarchy-tv screen stop                   # removes the virtual monitor and stops the stream
omarchy-tv screen start [--audio]        # mirror instead of extend ("Schermo PC")
```
`screen extend` runs `hyprctl output create headless`, sizes the new monitor (`hyprctl keyword monitor NAME,WxH@FPS,auto,1`) and streams it to the TV as H.264 MPEG-TS over `omarchy-link` (gpu-screen-recorder or wf-recorder). Move windows to it with `Super+Shift+arrow` or `hyprctl dispatch movewindow mon:NAME`. It needs Hyprland with `hyprctl output` and a paired TV.

#### Ambilight and Hue / Home Assistant follow the theme
- **Android TV:** `Settings → Ambilight & Lights`. On Philips TVs I use the local JointSpace API (`TV IP (JointSpace)`, `Auto-detect TV`, `Test connection`). Modes: `theme colours`, `theme + follow video`, `follow video`, `cinema (dim)`, plus `Brightness`. Opening an app or a video switches back to follow video. Under `Lights hub` you choose a Philips Hue Bridge or Home Assistant, then `Test hub` and `Apply theme colours now`.
- **LG webOS / Samsung Tizen:** `Settings → Ambilight & Lights`. Cycle `Lights hub` (off → Philips Hue → Home Assistant). For Hue: `Find Hue Bridge` (or type the IP), press the bridge button, then `Pair`. For Home Assistant: enter the URL, a long-lived token and the `light.` entity id(s).
- When you change theme, the lights take the theme's accent colour; Cinemarchy dims them.
- Step-by-step setup and troubleshooting: [docs/LIGHTS.md](docs/LIGHTS.md).
- **Tested on real hardware:** on Oct 31, 2026 I tested this on a Sony BRAVIA 4K GB (Android TV 9) running 2.13.7-testing. OmarchyTV found the Philips Hue hub (bridge) on the LAN automatically and connected to it, and the lights synced to the active theme's colour. They show the theme colour while the launcher is on screen and turn off when you leave OmarchyTV (the `When leaving the launcher` → `Turn off` setting, in Italian `Quando esco dal launcher`). I haven't tested other TV models yet.

#### Plugin Engine and the plugins.omarchy.org catalog
- **On the TV:** `Settings → Plugins (SpaceX TV · Grok Bot)` turns each plugin on or off and opens it (SpaceX TV launches & streams, Agent Desktop companion).
- **From the PC:**
```bash
omarchy-tv plugins list                  # installed plugins, on/off
omarchy-tv plugins enable|disable <ID>   # e.g. com.sighmon.spacex-tv
omarchy-tv plugins add my-plugin.json    # a declarative TV manifest -> ~/.config/omarchy-tv/plugins/
omarchy-tv plugins remove <ID>
omarchy-tv plugins sync                  # push the enabled set to the TV
omarchy-tv plugins items <ID> | play <ID> <N>
omarchy-tv plugins catalog [QUERY] [--all]
```
`plugins catalog` reads [plugins.omarchy.org/catalog.json](https://plugins.omarchy.org/catalog.json). By default I only show TV-relevant entries (media, themes, wallpapers, screensavers, ambience, or entries with a TV manifest); `--all` also shows desktop-only bar/shell plugins. The catalog is browse-only: each entry shows its repo and its PC install command, and only entries with an OmarchyTV TV manifest (`TV ✓`) can be added to the TV.

#### IPTV (your own playlists)
```bash
omarchy-tv iptv add https://example.com/my.m3u --name "My TV" --epg https://example.com/guide.xml
omarchy-tv iptv list
omarchy-tv iptv remove "My TV"
```
Playlists are M3U, with an optional XMLTV guide (`--epg`). They show up in Cinemarchy (IPTV source; in its command bar you can also type `:iptv <url>`). OmarchyTV bundles no channels: use only playlists you have the right to watch.

#### Send a video from the PC to the TV
```bash
omarchy-tv send ~/Videos/film.mkv                     # encrypted upload to the TV (up to its upload limit, 64 MiB)
omarchy-tv send ~/Videos/big.mkv --sub big.srt --serve # UNENCRYPTED stream from this PC (one-time URL), opt-in; a local subtitle needs it too
omarchy-tv send https://example.com/clip.mp4 --queue  # adds a link to Cinemarchy's Up-Next queue
omarchy-tv send film.mkv --title "Film" --at 12:30
```
Subtitles can be a local `.srt`/`.vtt`/`.ass` or a URL. A local one is streamed from this PC unencrypted, so it needs `--serve` (or `"castServe": true` in Omarchy Link's `config.json`); without it a subtitle you named is refused and one found next to the video (`film.srt`, `film.vtt`, `film.ass`) is skipped, with a note. With `--serve` it is picked up automatically, and `.ass` is converted to SRT on the PC. Run `pc-plugin/omarchy-tv/share/install-file-manager.sh` once: it adds **Send to TV (Cinemarchy)** to the Omarchy menu (`Super+Alt+Space`, Omarchy 4.5+), plus **Open With → Send to TV (Cinemarchy)** and **Scripts → Send to TV** in the file manager (`--uninstall` removes all three). The menu entry opens a file picker (zenity, kdialog or yad if installed, otherwise a list of your newest videos in `~/Videos`, `~/Downloads` and `~/Movies`) and runs `omarchy-tv send --pick`; the result shows up as a notification. On its own: `omarchy-tv menu-entry install | remove | status`. It only adds or removes its own `omarchytv-send` row in `~/.config/omarchy/extensions/omarchy-menu.jsonc`, keeps your other entries and leaves a `.bak` copy.

#### Grok Bot companion on the TV (experimental)
- **Android TV:** long-press **Menu** on the remote to select the floating bot, then **OK** opens the chat with keyboard and voice input. In `Settings → Grok Bot & AI` pick `Companion corner` (bottom-right, bottom-left, top-right, top-left), or switch `Floating companion on the home screen` off: the Grok Bot logo then disappears.
- **LG webOS / Samsung Tizen:** the **Blue** key opens the chat; the on-screen keyboard opens only when you select the text field.
- If Tom Ballard's ([@tcballard](https://github.com/tcballard)) MIT [Agent Desktop](https://github.com/tcballard/omarchy-plugin-grokbot-desktop) (formerly Grok Bot Desktop Companion) runs on the PC, I route the questions to it through `omarchy-link` (also `omarchy-tv plugins grokbot "<message>"` from the PC). Without it, answers come from Ask (Android) or grok.com in the TV browser (webOS/Tizen).

#### Random theme and wallpaper rotation
In the Themes list (and in the Wallpaper list) you find **Random theme** and **Random wallpaper / intro**, both on by default. While on, I rotate through the animated intros (`last-horizon` Eyes Wide and `cumulus`) when you come back to Home. Picking a theme or a wallpaper by hand turns rotation off and keeps your choice.

#### Aquarium vs Aquarium Classic
Both are in the screensaver picker. **Omarchy Aquarium (homage)** (`saverArt = "aquarium"`) is the new default: my five-part homage to Future Crew's *Second Reality* with a 4-channel tracker tune (`M` mutes it). **Aquarium Classic** (`saverArt = "aquarium-classic"`) is the previous Cyber-TUI aquarium with its ST3 tune.

#### WireGuard on Android TV
```bash
omarchy-tv wg push wg0.conf --tv 192.168.1.9:5555   # copies the .conf to /sdcard/Download on the TV
omarchy-tv wg clean wg0 --tv 192.168.1.9:5555  # after the import: deletes the .conf (it holds the private key)
omarchy-tv wg up wg0  --tv 192.168.1.9:5555
omarchy-tv wg down wg0 --tv 192.168.1.9:5555
```
It uses the official WireGuard app (`com.wireguard.android`, not bundled). Import the pushed file once in the app (**+ → Import from file**) and enable **Allow remote control apps** in its Advanced settings. On the TV, `Settings → WireGuard VPN` toggles the tunnel. I never print the private key.

#### Wireless debugging pairing and ADB lock
```bash
omarchy-tv adb-pair 192.168.1.9:37000 123456 --connect 192.168.1.9:5555   # Android 11+ pairing code
omarchy-tv adb-lock --tv 192.168.1.9:5555                                 # close network ADB when done
omarchy-tv adb-key input --tv tv.local:5555 --lock                        # advanced: one key over ADB, then close it
```
`adb-pair` wraps the platform-tools `adb pair` (the pairing port and code are shown in the TV's Wireless debugging screen). `adb-lock` runs `adb usb`, so the TV stops listening on port 5555 until you turn network debugging on again in Developer options.

---

## Compatible Devices

| Platform | Status | Notes |
|---|---|---|
| Android TV and Google TV (Android 7+) | Works | Tested on Sony KD-55XE9005 (Android 9), Google TV Streamer (Android 14), Philips 55OLED718 (Android 14), Sharp AQUOS, and Noblex/Hisense (Android 11). Needs network debugging / adb. |
| LG webOS TVs | Experimental (`testing`) | webOS 3.x+ via Developer Mode / `webOS Dev Manager` or `ares-install`; see [webos/INSTALL-WEBOS.md](webos/INSTALL-WEBOS.md). |
| Samsung Tizen TVs | Experimental (unsigned `.wgt`) | Sign the widget with your own Samsung certificate; see [tizen/INSTALL-TIZEN.md](tizen/INSTALL-TIZEN.md). Also reachable in Universal WebTV Browser Mode via `OmarchyTV Mobile` (`http://<phone-ip>:8765/tv`). |
| Hisense VIDAA | Experimental | Served by your PC to the TV's browser; see [vidaa/README.md](vidaa/README.md). Universal WebTV Browser Mode via `OmarchyTV Mobile` (`http://<phone-ip>:8765/tv`). |
| Amazon Fire TV (Fire OS, Android-based) | Experimental | Community reports on Fire TV Stick HD (see [Tested TVs](#tested-tvs) and [docs/INSTALL-TIPS.md](docs/INSTALL-TIPS.md#fire-tv)). Fire TV Stick 4K Max / 4K Plus: untested. |
| Projectors with Android TV (e.g. JMGO global versions) | Untested | |
| Fire TV Stick 4K Select (Amazon Vega OS, not Android), Roku, Apple TV | Not supported natively | |

## Tested TVs
| TV | Android | WebView | OmarchyTV | Status | Notes |
|---|---|---|---|---|---|
| Sony KD-55XE9005 (2017) | 9 | 138 | 2.12.0-beta | ok | primary development & test TV |
| Android TV emulator (API 28, x86) | 9 | 66 | 2.12.0-beta | ok (software rendering) | tte.js needs WebView ≥ 72: fallback used |
| Google TV Streamer | 14 | ? | 2.11.0-beta | ok (community) | tested by @TheFifeDawg |
| Sharp AQUOS Android TV | 11+ | ? | 2.12.0-beta | ok (community) | Live TV `jp.co.sharp.av.android.aquostvapp` & scrollable menus added; reported & tested by @x_andersonleite |
| Noblex TV (Hisense platform) | 11 | ? | 2.11.0-beta | ok (community) | tested by @ilafayajose |
| Philips 55OLED718/12 | 14 | ? | 2.13.0-beta | ok (community) | Google TV Home lock: works with the HomeOverride accessibility workaround (no root, survives reboot); OmarchyDream + ASCII Aquarium verified; physical remote Home not verified. Tested by @sevos ([#22](https://github.com/piermark/omarchytv/issues/22)) |
| LG 32LQ63006LA (2022) | webOS 22 | — | 2.13.2-testing (webOS) | ok | installed with Developer Mode + `ares-cli`; Cinemarchy YouTube playback, dock apps, Grok Bot companion and SpaceX TV verified with the remote; 2.13.2 retested by Marco |
| Samsung UN65CU7000FXZA (2023) | Tizen 9.0 | — | 2.13.0-beta (Tizen .wgt) | ok (community) | installs and launches on a retail Samsung, signed with a Samsung certificate; tested by Wes (@wesleygrimes) ([#60](https://github.com/piermark/omarchytv/issues/60)) |
| LG 55QNED80T6A | webOS 25 (10.3.2-33) | — | 2.13.9 (webOS) | ok (community) | first webOS 25 report: installs and runs; tested by @Imacx-maria ([#95](https://github.com/piermark/omarchytv/issues/95)) |
| Samsung UN58NU710D (2018, Kant-M2, fw 1350) | Tizen 4.0 | — | 2.26.0 (Tizen web app) | ok (community) | installs & runs full assets without root; error 118012 resolved by pushing matching `device-profile.xml` to `/home/owner/share/tmp/sdk_tools/`; Home still opens Smart Hub; tested by @PaulzePirate ([#209](https://github.com/piermark/omarchytv/issues/209)) |
| Sony Bravia 4K (2015) | 7.0 (API 24) | 119 | 2.23.2 | works (community) | installs & runs via adb; `cmd package set-home-activity` unavailable on Android 7.0, HomeOverride works (brief stock home flash); tested by @mrjbj ([#191](https://github.com/piermark/omarchytv/issues/191)) |
| Samsung UN65AU7000 (AU7000, 65", 2021) | Tizen 6 | — | 2.13.6-testing (Tizen web app) | ok (community) | working; reported as "UN65AU67000FXZX" (likely UN65AU7000FXZA); community report via X |
| TCL 40S5400A (MT9221, 1 GB RAM, 1280x720) | 11 | ? | 2.13.8 | ok (community) | first TCL report: installs and runs, and works as Home once the stock launcher is disabled (`pm disable-user`), because the Home preference is not kept otherwise; TclAppBoot needs `APP_AUTO_START` to bring the launcher back after boot; its keyboard trapped D-pad focus in text dialogs (see [#86](https://github.com/piermark/omarchytv/issues/86)); reported by GrantCharge ([#75](https://github.com/piermark/omarchytv/issues/75)) |
| Amazon Fire TV Stick HD AFTSSS | 9 (Fire OS 7.7.1.8) | 138 (Amazon WebView) | 2.23.2 + Fire TV Home fixes | ok (community) | HomeOverride: Home back to OmarchyTV in about 1 s from apps, and from Fire TV Settings with `READ_LOGS` granted ([INSTALL-TIPS](docs/INSTALL-TIPS.md#fire-tv)); settings opened from OmarchyTV stay open; survives reboot |
| Amazon Fire TV Stick HD AFTSS | 9 (Fire OS 7.7.1.3) | 138 (Amazon WebView) | 2.13.0-beta | works (community) | installs and launches; HomeOverride works but has Fire OS quirks (double Home events, accessibility reset on reboot); tested by @podzpau ([#58](https://github.com/piermark/omarchytv/issues/58)) |
| Amazon Fire TV AFTTIFF43 "brandenburg" | 9 (Fire OS 7.7.1.9) | 138 (Amazon WebView) | 2.26.0 | works (community) | Not a Stick. HomeOverride took over: Amazon home still up at a 2 s check, wall up by about 6 s, not stopwatched. `pm disable-user com.amazon.tv.launcher` refused as a protected package. Reboot not tested; validated by @monerostar ([#58](https://github.com/piermark/omarchytv/issues/58)) |
| LG 65SK8500PLA (2018, 4K) | webOS 4.4 | — | 2.14.0 (webOS) | ok (community) | unrooted, Developer Mode; installed TV apps listed and launched after the permission prompt (missed once on first boot, fixed with Re-pair with TV); reported by @postmanpat-303 ([#127](https://github.com/piermark/omarchytv/issues/127)) |
| LG OLED77B4PUA | webOS 25 (10.3.2) | — | 2.14.0 (webOS) | ok (community) | Developer Mode; runs daily; reported by @XanderHalloran ([#131](https://github.com/piermark/omarchytv/issues/131)) |
| Hisense 65U8QG (Google TV) | 14 | 156 | 2.13.0-beta | ok (community) | ADB over Ethernet needs Wi-Fi debugging first, see the steps in [#102](https://github.com/piermark/omarchytv/issues/102); reported by @KeroZelvin |
| Philips Google TV TA1 (PH1M_WW_9972) | 12 | ? | 2.13.8 | ok (community) | the firmware gives the Blue key to the TV manual when another app is open: bind it to the `grokbot` action ([#91](https://github.com/piermark/omarchytv/issues/91)); reported by @ghpo |
| Sony XBR-75X900H | 9 | ? | 2.13.8 | ok (community) | reported by @bkbtech ([#71](https://github.com/piermark/omarchytv/issues/71)) |
| Coocaa / Skyworth SWTV-21AE (720p) | 14 | ? | 2.14.0-beta | ok (community) | small text at 720p, readability work in [#122](https://github.com/piermark/omarchytv/pull/122); reported by @henrikklee |
| Telefunken D65U546A (Vestel MB230, Novatek) | not Android: Vestel Linux, Opera/OMI browser (Chromium 67) | — | 2.13.2-testing (web app) | ok (community, rooted) | the shared web app served by the TV itself; uses the `OMARCHY_LAUNCH`, `OMARCHY_PREFERS_24H` and `OMARCHY_FIT_SCREEN` hooks; field report by @ekollof1 ([#66](https://github.com/piermark/omarchytv/issues/66)) |

Tested yours? Open an issue with the "TV report" template.

TV-specific install notes (ADB, Hisense, TCL, accessibility after updates, Link after reboot): [docs/INSTALL-TIPS.md](docs/INSTALL-TIPS.md).

---

## What's New in `2.26.0` (`versionCode 39`)

**Stability fixes (Android 7 `SafeToast`, weak-TV Cumulus light loops, companion web launcher sync), experimental Fire TV support, twelve official Omarchy animated theme loops plus the Tokyo Night liftoff intro, Android TV visual polish, PC-to-TV Link workflows, profiles, kiosk/show mode, and opt-in scenes, monitoring widget packs, and LAN phone presence.** Every new optional feature is **off by default**. Full list in the [CHANGELOG](CHANGELOG.md).

- **Stability & fixes**: `SafeToast` fixes the Android 7.0/7.1 `BadTokenException` toast crash with an in-app banner fallback (verified on Android 7.1 / API 25 emulator); 540p/15fps `-light.mp4` copies for all four Cumulus animated wallpapers on 1–2 GB TVs; build-time sync and drift test for the mobile companion's `webtv/` assets; forced landscape orientation on guest/kids profile and kiosk/show mode screens.
- **Experimental Fire TV support (#187 / #58, thanks @GrendelRTG)**: faster ~1 s Home return on Fire OS, Settings stay open, opt-in `READ_LOGS` Home detection from Settings, and `"fireButtons"` remote button remapping. Marked **EXPERIMENTAL** until validated by Fire TV owners.
- **Animated theme loops & intros**: Jade Horse "Carved Jade Horse" intro (`omacom/omarchy-themes-intros`, MIT, (c) David Heinemeier Hansson), 11 official Omarchy animated theme loops (`omacom/omarchy-themes-loops`, MIT, (c) David Heinemeier Hansson), and the Tokyo Night liftoff intro by yamz8 (z8, PR #4; liftoff painting by Tom Ballard included with permission; launch footage by SpaceX) — all with 540p/15fps `-light` copies for weak TVs.
- **Visual polish (opt-in, Android)**: Omarchy-style fast boot animation (`"fastBootAnim": true`, <2 s, skipped on weak TVs and in light mode) and pre-blurred wallpaper behind tiled panels (`"blurPanels": true`, off in light mode).
- **PC-to-TV workflows over encrypted Link (opt-in)**: `tv open` (clipboard URL to TV), `tv type` (PC keyboard to TV text fields), `tv screenshot [--region]`, `tv lock-sync` (hyprlock/suspend screensaver sync), `tv term` (read-only terminal mirror with PC indicator), `tv config edit` (secret-stripped dotfile editor with validation), and `tv release` (polite `basecamp/omarchy` release night card, manual update only).
- **Profiles, kiosk & smart-home / wall packs (opt-in)**: guest and kids profiles (`"guestProfile"`), kiosk/show mode (`"kiosk"` — app, web page, or slideshow), TV remote controls the PC (`pc-remote`, Up Up Down toggle), text-file scenes with Philips Hue local HTTP API (tested with mocks), Prometheus / HTTP / Zabbix monitoring wall widget packs (tested with mocks), and local ARP/ping LAN phone presence (tested with mocks).

---

## What's New in `2.25.0` (`versionCode 36`)

**Nine community PRs merged, six issues fixed, Omarchy 4.6 MIT ports, moving theme wallpapers, and visual polish across every platform.** Every new optional feature is **off by default**, except automatic light mode, which is **on by default on 1 GB / low-RAM TVs only** (bigger TVs are unchanged). Full list in the [CHANGELOG](CHANGELOG.md).

- **Community contributions**: remote-controlled subtitle styling editor with live preview during Android TV casts (#206, closes #205, thanks @smeshny), Radiomarchy station picker with public presets (#203, fixes #202, thanks @RuneStone0), aquarium screensaver stays silent while music is playing (#201, fixes #200, thanks @RuneStone0), AI credits hide unconfigured PC agents (#199, thanks @andersonleite), clean MCP stdout before pairing & launcher/agent-monitor performance (#194, #196, #197, #198, thanks @chrisohearn), and Tizen 4.0 sideloading docs (#188, thanks @tommygerry).
- **Issue fixes**: TV tile input picker across Android TV, webOS, Tizen and VIDAA (#204, reported by @wielorzeczownik), `omarchy-link tv-keys` auto-detects `hyprland.lua` on Omarchy 4.6 (#193, reported by @mrjbj), and Pulse CPU fallback when `/proc/stat` is blocked on Android 9+ (#195, reported by @mikegrayton).
- **Omarchy 4.6 & visual polish**: moving theme wallpapers (opt-in, off by default; tested on Sony Bravia with 0 dropped frames), Omarchy 4.6 menu search priority tie-breaking (#21612 by David Heinemeier Hansson, @dhh, MIT) and opt-in local/tailnet open-model support, Omarchy's small logo in the top bar across every platform, unified pointed-V `OMARCHY TV` logo, eased workspace transitions, glowing focus ring, themed dialogs/toasts, 15sp minimum viewing text, and WCAG AA contrast on light themes.
- **Opt-in features (all off by default)**: custom event countdown, curated community widget gallery with pinned SHA-256 verification, QR codes (phone pairing, theme share, guest Wi-Fi, GitHub issues), redacted TV diagnostics to PC & `omarchy-link doctor`, `omarchy-link briefing` CLI, PC agent finish/input notice, PipeWire on-air banner (+ optional Hue red light), night dim, and OLED panel care.
- **Automatic light mode for 1 GB TVs**: on by default on low-RAM TVs (≤1.2 GB RAM or `isLowRamDevice`); bigger TVs are unchanged, and turning it off in Settings keeps it off.

---

## What's New in `2.24.0` (`versionCode 35`)

**The end-of-year release.** Every new feature is off by default, except Wrapped's own counters, which never leave the TV. Full list in the [CHANGELOG](CHANGELOG.md).

- **Build the TV by talking** ([docs/AI-MAKER.md](docs/AI-MAKER.md), `omarchy-link maker on`): your PC's AI writes a small recipe (data, never code) and a widget appears on the Home; every new website is approved on the TV once. AI themes from words or from a photo are applied to the TV, the Omarchy desktop and the room's lights, with undo.
- **Open widget packs** ([docs/WIDGET-PACKS.md](docs/WIDGET-PACKS.md)): anyone can publish a data source or a ready-made widget, in any language.
- **OmarchyTV Wrapped**: the year on the TV, computed on the TV, with a QR code on the last card to post it on X. Its counters are **on by default** and stay on the TV (Settings › Screensaver › *Wrapped: keep this year's summary* turns them off).
- **New Year countdown** with fireworks on the TV and, small, in the Omarchy bar (`omarchy-link newyear on`), and a **winter screensaver pack**.
- **Hisense VIDAA, experimental** (#179), **offline mode**, and **WireGuard** ([docs/WIREGUARD.md](docs/WIREGUARD.md)).
- **Security audit follow-up**: the LG/Samsung bridge no longer listens on every interface, no more CORS `*`, the phone companion has no backup and no built-in secret, and the launcher's replay cache keeps each nonce for its lifetime.
- **Fixes**: `tv_get_state` after a cast (#183), the Pulse clock follows the TV's 12/24-hour setting (#182), the AI credits card on widget pages (#192), the Home logo on Android 7, and contributions by @chrisohearn (#190), @AGA-Imports (#181) and @ballrune (#184).
- Not seen on real hardware yet: the Omarchy bar countdown, Hue lights and a real Hisense. Reports are welcome as GitHub issues.

---

## What's New in `2.23.2` (`versionCode 34`)

**A second security release for the Android TV launcher and the Omarchy Link plugin**, completing the Omarchy plugin marketplace review ([#16147](https://github.com/omacom/omarchy-plugin-marketplace/issues/16147)). Full list in the [CHANGELOG](CHANGELOG.md).

- **The PC no longer serves media in plaintext by default.** A file the TV asks for in Cinemarchy › Omarchy PC goes as the encrypted upload (up to 64 MiB) and plays from the TV's disk; a bigger file is declined, and the TV's list says why.
- **Unencrypted serving is an opt-in of the PC user** (`"castServe": true` in Omarchy Link's `config.json`, or `--serve`), off by default, documented as unencrypted: files above 64 MiB, the screen mirror, `omarchy-link console`, big files and local subtitles of `omarchy-tv send`, and the LG/Samsung bridge's media routes. Nothing the TV sends can turn it on.
- **Heads-up**: the screen mirror and files above 64 MiB are therefore off until you turn `castServe` on.
- **The launcher** shows the whole reason when the PC declines a file (it was clipped to 24 characters).
- **Plugin refreshed on 3 December 2026 (same 2.23.2 number):** the PC now checks a file's size against its own 64 MiB cap before reading it, sends one encrypted file at a time, and encrypts from disk in 64 KiB chunks instead of loading the whole file (the marketplace review's follow-up). Launcher and APK unchanged.
- I checked it on the Android TV emulator with the traffic captured: a 12 MiB film chosen on the TV plays through the encrypted upload with none of its bytes on the wire, and a 72 MiB one is declined with nothing sent. Reports from real TVs are welcome as GitHub issues.

---

## What's New in `2.23.1` (`versionCode 33`)

**A security release for the Android TV launcher and the Omarchy Link plugin**, made for the Omarchy plugin marketplace review. Full list in the [CHANGELOG](CHANGELOG.md#2231--2026-12-03-versioncode-33-android-tv-launcher-and-the-omarchy-link-plugin-2231-webos-tizen-and-omarchy-tv-stay-2230).

- **Everything the PC sends to the TV is encrypted, and it is no longer optional.** Files (cast photos, videos, theme ZIPs) go as authenticated 64 KiB AES-256-GCM chunks, and the event socket is encrypted both ways. There is no plaintext fallback: a TV that cannot decrypt is refused, not downgraded. The plugin needs `python-cryptography`.
- **The launcher decrypts those uploads and events.** This is the real fix for the `415` on files and theme ZIPs, replacing the 2.23.0 workaround.
- **The pairing token is no longer accepted as a Bearer credential** on `/mcp` and `/v1/mcp`: use an app token (`omarchy-link token add NAME --scope read|notify|control`).
- **The plugin's runtime directory fails closed** (0700, owned by you, never a symlink).
- **Fixed**: the Remote tab of the bar popup scrolls instead of running past the card (#180).
- **Compatibility**: plugin 2.23.1 with an older launcher still does REST calls (2.13 and newer) but refuses files and events with "update the TV to 2.23.1"; a 2.23.1 launcher still serves older plugins and the phone companion.

I checked the PC plugin against the real launcher on the Android TV emulator: pairing, a photo and a video, a theme ZIP, the event socket and the remote, with the network traffic captured to confirm that no body goes out in the clear. Reports from real TVs are very welcome: please open a [GitHub issue](https://github.com/piermark/omarchytv/issues).

---

## What's New in `2.23.0` (`versionCode 32`)

**The bar becomes the TV's remote.** The OmarchyTV widget in the Omarchy bar now drives the whole TV: arrows and OK in every app, channels, inputs, the TV's own microphone, your webcam on the TV, and words that become remote steps you see before they run. Everything is in the [CHANGELOG](CHANGELOG.md#2230--2026-11-28-versioncode-32-webos-2230-tizen-2230-pc-plugins-2230).

| The bar as the remote | Camera on the TV, from the bar | The TV asks before the camera starts |
|---|---|---|
| ![The OmarchyTV bar widget: arrows and OK, MIC, SET, BLANK, CH, Tell the TV](docs/media/omarchytv-2.23-bar-remote.jpg) | ![The Screen tab: second monitor, mirror, camera on the TV](docs/media/omarchytv-2.23-bar-camera.jpg) | ![Camera from the PC: Don't allow has the focus, Allow waits 1.5 s](docs/media/omarchytv-2.23-camera-ask.jpg) |

- **Arrows and OK on the whole TV** (Android 13+, with the OmarchyTV remote service on), the TV's **settings** and quick settings, **blank the screen** (not standby) and the **TV's own microphone** from the PC (the words go to the ask).
- **Channels and inputs**: channel up / down and by number on TVs with a tuner (allow "Channels for the PC" in Settings › PC link), HDMI and other passthrough inputs, and the **lights hub** with "Paint now".
- **LG and Samsung: the TV's own remote.** `omarchy-tv native pair --lg | --samsung HOST` once, then the bar's Remote and Apps tabs drive the TV itself: arrows and OK in every app, volume, channels, number keys, inputs, other apps and typing into the TV's field.
- **Camera from the PC**: your webcam and microphone in an OmarchyTV call screen. The TV asks its owner every call (Don't allow has the focus, Allow waits 1.5 s), shows a red badge, and Back, Home or hang up ends it.
- **TV mode** (SUPER+ALT+T, your keyboard drives the TV), **Tell the TV** ("metti Netflix e abbassa le luci" becomes a plan shown before it runs), **macros** (Cinema, Night, Party, Pause all and your own) and MCP tools for your agents. One closed list of steps, never power. See [docs/REMOTE.md](pc-plugin/omarchy-link/docs/REMOTE.md).
- **AIs**: Gemini, Hermes and Ollama bots in the GrokBot Office (Android and webOS), DeepSeek and OpenRouter as ask entries of their own. ![Hiring a Gemini bot in the GrokBot Office](docs/media/omarchytv-2.23-office-gemini.jpg)
- **Fixed**: sending a photo or a theme ZIP from the PC to a TV with encryption on (`415` since 2.13).
- **Omarchy bar plugin**: the widget now lives in its own repository too, **[piermark/omarchytv-plugin](https://github.com/piermark/omarchytv-plugin)** ([GitLab](https://gitlab.com/piermark/omarchytv-plugin)), with a full [guide](pc-plugin/omarchy-link/docs/GUIDE.md). It is an unofficial community plugin, built on Omarchy.

Still open: typing into other apps' fields on Android TV and arrows on Android 12 and older need the accessibility service to read the screen, which it does not do today. Ideas and reports are welcome in [GitHub issues](https://github.com/piermark/omarchytv/issues).

## What's New in `2.22.0` (`versionCode 31`)

**The TV that runs your AI.** Once there was the VCR; now the TV shows your agents' work live, keeps the diary of their night and asks you only what matters. Everything is in the [CHANGELOG](CHANGELOG.md#2220--2026-11-25-versioncode-31-webos-2220-tizen-2220-pc-plugins-2220).

| AI LIVE · your agents on air | The morning briefing | The agents' debate |
|---|---|---|
| ![AI LIVE](docs/media/omarchytv-2.22-ai-live.jpg) | ![Morning briefing](docs/media/omarchytv-2.22-briefing.jpg) | ![Debate](docs/media/omarchytv-2.22-debate.jpg) |
| **Televideo AI** | **The agents' Guide** | **A scene the AI composed** |
| ![Televideo AI](docs/media/omarchytv-2.22-televideo.jpg) | ![Agents' Guide](docs/media/omarchytv-2.22-guide.jpg) | ![Scene](docs/media/omarchytv-2.22-scene.jpg) |

- **AI LIVE**: your agents as a TV broadcast, with the LIVE bug, the studio monitor, the lower third, BREAKING when an agent waits for you and the NEWS ticker. The director cuts between agents.
- **The night shift and the VCR**: an agent works at night, the TV keeps the diary and the decisions for the morning, and the night plays back like a tape (PLAY, ×2, PAUSE, STOP).
- **See the work before you approve it**: a question can carry a preview (an image, a diff, a text, a chart).
- **The morning briefing** read aloud at your wake-up time, **the agents' debate** where you pick the winner with the remote, and **scenes** the AI composes from the TV's own tools, which run only after your OK.
- **Televideo AI** (pages 101-899, like the teletext of old) and **the agents' Guide**, their work as a TV schedule.
- **AI LIVE in the corner while you watch** (Android TV 8+, off by default): a small card over the film, red when an agent waits for your yes. ![AI LIVE in the corner](docs/media/omarchytv-2.22-corner.jpg)
- **Talk to your agents from the phone**, **skills from the community** (data, never code), and the **GrokBot Office as the control room** (red AI LIVE, blue replay, yellow skills).
- **Home widgets and pages** an agent can manage (#157–#160), Home Assistant on the Home, the radio plugin (#162), web settings from the phone (#163), the agent skill from the TV (#161).
- **LG and Samsung**: AI LIVE, the night shift, skills, the briefing, the debate, Televideo and the Guide through the PC bridge; **webOS 26** support (#173).
- **Safety**: an OK pressed by reflex never approves, never picks and never runs anything (Deny / Cancel has the focus; the yes waits 1.5 s).

## What's New in `2.21.0` (`versionCode 30`)

**OmarchyTV becomes the screen of your AI agents and dashboards.** [Watch the 68-second video](docs/media/omarchytv-2.21.mp4). Guides: the [2.21 user guide](docs/OMARCHYTV-2.21-GUIDE.md) (every switch and command), [remote access and AI agents](docs/REMOTE-AND-AI-GUIDE.md) (Tailscale, Cloudflare, MCP, Claude Code, Codex, Hermes), [agent skills](skills/README.md) (your agent sets up and uses the TV for you), the [integrations reference](docs/INTEGRATIONS.md), a [five-minute tour](docs/WHATS-NEW-2.21.md), the [CHANGELOG](CHANGELOG.md).

- **Agents talk to you on the TV**: `omarchy-link notify` (mako-style, *info* waits during a film, *warn*/*alert* show at once, `--speak` reads it aloud), `omarchy-link watch -- make release`, and `omarchy-link ask` answered with the remote. The TV needs **Settings › Grok Bot & AI › AI agent alerts while you watch**.
- **Approve from the couch**: `omarchy-link agents approvals on` sends Claude Code's permission prompts to the TV (Allow / Deny / On the PC). No answer means the usual prompt: nothing is allowed by itself.
- **MCP everywhere**: `claude mcp add omarchytv -- omarchy-link mcp`, the TV's own `/v1/mcp` with app tokens, `omarchy-tv mcp --http --tailscale`, or a Cloudflare tunnel behind Access. Tools are scoped read < notify < control.
- **The theme server for your other apps**: `GET /v1/theme`, app tokens (`omarchy-link token`, or a QR code on the TV), live state and Server-Sent Events, a JavaScript SDK (`/v1/sdk/omarchytv.js`), diagnostics, backup and restore.
- **Pages and tiles, Hyprland style**: LAN pages full screen or up to 4 tiled, agent pages as Home tiles with badges, room panes on the Home (`omarchy-link room post`, MCP `tv_room_post`), and a read-only couch console of a tmux pane (`omarchy-link console`).
- **Your PC talks to the TV**: the Omarchy hook pack (`omarchy-link hook add all`: boot, update, battery low spoken, font, theme) and spoken reminders (`omarchy-link remind 20m "Pizza"`).
- **From anywhere**: Tailscale (off by default, IPv4 and IPv6, MagicDNS pairing, an ACL helper, `token add --remote` for a machine elsewhere), Cloudflare Tunnel with Access for cloud agents. LG and Samsung through a Raspberry Pi.
- **Hermes Agent, Codex, GitHub Actions, Home Assistant**: ready-made configs, hooks and a Hermes skill in [docs/examples/](docs/examples/).
- **Home is Last Horizon "Eyes Wide" again** (Erik Johansson's eyes, looping; a 540p / 15 fps copy on weak TVs, the still if a TV cannot keep up). Only if you never picked a wallpaper. Music on Home is off by default.
- **Lighter on 2 GB TVs**: no live fractals in the demo or the Radiomarchy screensaver unless you ask, no audio analysis nobody sees, no resident service (*Keep Link reachable after boot*: auto), theme intros only as a light copy.
- **LG and Samsung**: the same notifications, questions and pages through the PC bridge (agents have their own key and cannot answer themselves), Arrange panels for real, every title in the TV's language.
- **Also**: Radiomarchy sleep timer and the song's QR code, the LG "music played once" fix, Grok Bot built for Tom Ballard's Agent Desktop v0.3.3, [install notes](docs/INSTALL-TIPS.md) for Hisense, TCL and Fire TV, eight community pull requests merged.

## What's New in `2.20.0` (`versionCode 29`)

User guide: [docs/OMARCHYTV-2.20-GUIDE.md](docs/OMARCHYTV-2.20-GUIDE.md). Built on the published 2.15.1.

- **Radiomarchy, Omarchy Radio on the TV** (Android TV, LG, Samsung): a music app of its own, like Cinemarchy. Songs from [radio.omarchy.org](https://radio.omarchy.org) (streamed, never copied in), lyrics when there is a sheet, and Omarchy Stories. Explicit tracks have an **E** badge (a setting hides them). Shuffle is on by default. The music keeps playing on Home, in other apps and under the screensaver. The top-bar title sits to the right of the date and no longer covers the clock. Media keys still resume the song after YouTube (or similar) has taken the sound.
- **Still-fractal Home wallpaper** (the default in 2.20): a slideshow of 12 stills (1280×720) with a slow crossfade and a light Ken Burns pan, music underneath, UI accents from the current still's palette (contrast kept readable). No live GL on Home. OmaFire stays selectable; a wallpaper you already picked is left alone.
- **Live fractals, fitted to the TV**: the full-screen Radiomarchy view and the fractals screensaver draw into a buffer capped at 1080p (a 4K panel does not get a 4K GL surface), with a 720p floor, and they step down on backpressure. On a weak TV (Mali-T8xx, Mali-400/450, 2 GB of RAM or less, or after a stall kill) the normal Radiomarchy view opens on a plain theme background, so the app appears at once. **Animated fractals** (auto / yes / no, default auto) lives in Radiomarchy settings and in Settings › Wallpaper: auto is plain on a weak TV and live on a capable one; yes turns live GL on even on a weak TV (the 720p beauty path); no keeps the normal view plain and uses the still slideshow in demo.
- **Demo mode** (RED, or a minute idle while music plays) shows live beauty fractals on every TV, weak ones included: the full shader at 720p, about 18 fps, linear upscale, smooth time. Stalls step down; a kill falls back to the high-quality still slideshow, never a text-only or black screen. On a weak TV the equaliser bars run at 12 fps (audio analysis is unchanged). The fractals screensaver keeps or starts the music and stays audible.
- **Pulse stays the default screensaver.** The 2.20 host (the vendored Pulse engine is unchanged) starts at Pulse 1.8's high look at full device pixels so the picture stays sharp, then steps down and CSS-upscales, never below 720p.
- **Home**: the Motorsport widget is wider (382 px, full Grand Prix names). SpaceX TV is off by default (Settings › Plugins (SpaceX TV · Grok Bot); a saved on stays on).
- **GrokBot Office** (optional, off by default): your Grok Bot bots at their desks. Turn it on in Settings › Grok Bot & AI (LG/Samsung: Omarchy menu › Grok Bot & AI › Companion settings), then open it from that page, the TV app row, Walker, or the `office` key (O on LG/Samsung). Ask and Hire go through Grok Bot diretto. Claude and ChatGPT answer and get hired through the paired PC; the API keys stay on the PC.

Full details in the [CHANGELOG](CHANGELOG.md).

## What's New in `2.15.1` (`versionCode 28`)

- **Pulse on the TV is Pulse 1.8** (Android TV, LG, Samsung): the same Pulse 1.8 as on the PC (`pulse.js` and `pulse.css` are unchanged). A city that looks like one (towers lit by the real Sun and Moon, a far skyline, mist, reflections), rain with depth, the 1.8 clouds, planes with Pulse 1.8's tag (the card with the route line, city names, ft/kt, in Caskaydia Mono), a rocket and a Starlink train you can recognise.
- **Graphics that fit your TV**: `auto` (the default) starts at Pulse 1.8's look on the PC — the 1.8 polish, full pixels — on every TV, then measures frame time and steps down (and back up) on its own. It no longer uses fixed caps or guesses from the browser version. Or choose `low`, `medium`, `high` (Settings → Screensaver → Pulse graphics on Android TV).
- **Two new Pulse scenes**: `mars`, a colony with its own sky, and `monolith`, on Android TV, LG and Samsung. Each runs in its own frame, as on the PC; on LG and Samsung the frame keeps the same origin as the app. They start at Pulse 1.8's quality and drop on their own if frames are slow.
- **Racing on LG and Samsung** (Grant Charge, #123): the Home widget is the same one as on Android TV — F1, MotoGP, Moto2, Moto3, NASCAR, Formula E and WEC, each series on or off in Settings. The countdown sits in the panel (a short line such as 9d 02h), not in the bar, so the widget fits the Home row without covering deploys.
- **Home on Android TV**: the same compact racing layout keeps the widget from covering the OMARCHY TV logo.
- **Racing on Pulse** (Android TV, LG, Samsung): a side panel in the screensaver shows the series you chose on Home, the next sessions soonest first, with a countdown and `● live` while a session runs.
- **Pulse panels** (Android TV, LG, Samsung): Settings › Screensaver › Pulse panels chooses which side panels show (weather, air, TV stats, sky tonight, space, launches, planes, earthquakes, racing, omarchy, PC panels). They start on, as before (racing still follows the Home widget). Turning one off frees space for the others. `screensaver.earthquakes` still works.
- **Planes** (Grant Charge, #136, #139): altitude and plain type names (737 MAX 8, A320neo), no stale routes, a range up to 250 nm, the earthquakes panel on or off, OpenSky as an opt-in second feed.
- The iPhone remote supervisor test is skipped where `flock` is missing (Grant Charge, #138).

Everything, with the people who asked for and built it, is in [CHANGELOG.md](CHANGELOG.md).

## What's New in `2.15.0` (`versionCode 27`)

- **Omarchy Pulse is the TV's screensaver**, on Android TV, LG and Samsung, with no PC needed: the sphere, your city's skyline, the real sky over you, the planes overhead, the ISS and Starlink ("look up!" when they pass), launch countdowns, the weather, the air and the TV's own CPU, RAM and network. Pair your Omarchy PC and it becomes the full Pulse: your AI agents, workspaces, repos, panels and colours. Settings › Screensaver › "Previous screensaver" brings yours back.
- **Your phone is the Arcade's gamepad** (Android TV): scan the QR in the arcade's sign, nothing to install; two phones, two players. Four new games for one or two: **PIPE DUEL**, **OMASLOT** (Omarchy's symbols, points only), **PANE PONG**, **LAST WINDOW** (cards). Playing in two needs the phone gamepads, so it works on Android TV only for now; on LG webOS and Samsung Tizen the TV can't serve the gamepad page, so the four games are played alone with the remote (against the CPU).
- **Racing on Home**: F1, MotoGP, Moto2, Moto3, NASCAR, Formula E and WEC weekends, live from the official sources, with a countdown in the bar (Grant Charge). Android TV in 2.15.0; LG and Samsung in 2.15.1.
- **Grok terminal** on a held mic key, **AI agent alerts** while you watch (opt-in), a **five-day forecast**, **pictures in remote panes**, the **Developer Mode countdown** on LG, **1080p wallpapers** on 1080p LG TVs, and the 2.14.1 fixes (Live screensaver, OmaFire sound, Cinemarchy VHS/ASCII on Android, intros on MT9221 TVs).

Everything, with the people who asked for and built it, is in [CHANGELOG.md](CHANGELOG.md).

## What's New in `2.14.0-beta` (`versionCode 26`, pre-release)

Everything below is on `main` and built as `2.14.0-beta` for Android TV, LG webOS and Samsung Tizen (Android `26`, webOS/Tizen `2.14.0`); the download links are above. New features are off by default unless noted.
Full user guide: [docs/OMARCHYTV-2.14-GUIDE.md](docs/OMARCHYTV-2.14-GUIDE.md).

- **Boot screen**: CRT power-on, BIOS, systemd as Arch prints it, the OMARCHY TV wordmark, with sound (on by default; any key skips).
- **23 languages** on every TV.
- **Theme sync both ways**: pick a theme on the TV and the Omarchy PC follows (opt-in).
- **TV and PC power together** (Android TV), **update from the TV**, **Liftoff**: builds and updates counting down on the big screen.
- **Live screensaver**: clock, weather, PC notifications, GitHub, X, PC meters and the Omastorm radar.
- **X app** with the remote mapped to X's shortcuts (Android TV), **Retro CRT** set, **OmaFire** animated wallpapers with sound.
- **OmarchyTV Arcade**: five games of our own made for the remote (V-HOLD, RICE WARS, FORK BOMB, TILT, HYPRMAZE), records and a QR to share them on X; game pad icon in the top bar.
- **Cinemarchy, rebuilt**: Omarchy-style media hub on Android TV, LG and Samsung: IPTV playlists, your Omarchy PC's folders on the TV, resume, Up next; on LG/Samsung also VHS and ASCII modes and a sleep timer. Legal sources only.
- **Campfire theme**: made for OmaFire, on the TV and on the Omarchy PC.

### Campfire on your Omarchy PC

Tested on Omarchy 4.5 RC.

```
omarchy-theme-install https://github.com/piermark/omarchy-campfire-theme
~/.config/omarchy/themes/campfire/extras/install-live          # the fire burning behind your desktop, at every login
~/.config/omarchy/themes/campfire/extras/install-live --sound  # with the crackle and the night
```

Run them from a terminal on the PC (not over SSH). `install-live --remove` undoes the live fire; the theme stays.
With omarchy-link paired, TV and PC switch to campfire together.

### Fixes in `2.14.0-beta`

- The **Live screensaver** fits every TV: it sized its text, banner and sweep in `vw`/`vh`, which measure the window while the page is a fixed 1920×1080 stage scaled to the panel, so on a 1080p set it drew oversized and off its glass panels. Sizes now come from the host box and are recomputed when it changes.
- A theme picked from the launcher page's Theme row now stays picked: it turns Random theme off instead of being rotated away again ([#92](https://github.com/piermark/omarchytv/issues/92)).
- **Screensaver → Clock** now reaches the native screensaver; the Aquarium has its own HUD and no clock, and the WebView effects never drew one ([#83](https://github.com/piermark/omarchytv/issues/83)).
- In the prompt, host name and city search dialogs the D-pad reaches OK and the keyboard's Enter confirms, instead of being trapped in some TV keyboards ([#86](https://github.com/piermark/omarchytv/issues/86)).
- A logo picked on the TV wins over the `screensaver.txt` your PC pushes; the new **Screensaver from PC** row (on by default, shown only when the PC has pushed a text) hands it back ([#84](https://github.com/piermark/omarchytv/issues/84)).
- The MCP port (47800) and the tool names in `docs/AI-ASSISTED-SETUP.md` are right again ([#76](https://github.com/piermark/omarchytv/issues/76)), and `CONTRIBUTING.md` is OmarchyTV's own guide instead of another project's ([#77](https://github.com/piermark/omarchytv/issues/77)).
- `omarchy-link session --daemon` keeps the link running as a service, with a systemd user unit to copy in `pc-plugin/omarchy-link/README.md` ([#79](https://github.com/piermark/omarchytv/issues/79)).
- The Waybar widget measures the label it paints and stops running into the neighbouring module (checked with `qmllint`; not yet verified on a running bar) ([#81](https://github.com/piermark/omarchytv/issues/81)).

## What's New in `2.13.11` (LG webOS & Samsung Tizen)

Bug-fix release for LG and Samsung, from the same shared web app. **Android TV is unchanged:** keep using [2.13.8](https://github.com/piermark/omarchytv/releases/tag/v2.13.8). Release: [GitHub](https://github.com/piermark/omarchytv/releases/tag/v2.13.11) · [GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.13.11).

- **Weather: search any city** ([#88](https://github.com/piermark/omarchytv/issues/88)). "Search city…" uses what you type (Open-Meteo geocoding, no key, the same service as Android) and lists up to 6 matches. 58 built-in cities (world capitals and key APAC cities) filter as you type and work offline.
- **Pair your PC by typing its address** ([#5](https://github.com/piermark/omarchytv/issues/5)): a valid `host[:port]` in "Pair Omarchy Linux PC" adds "Connect to …".
- **No placeholder data** (#5): real OmarchyTV uptime, online/offline instead of a fixed "Wi-Fi", and "—" instead of made-up AI credit amounts when the PC doesn't send them.
- **Screensaver and top bar fixes by @OldJobobo:** block art without glyph gaps ([#98](https://github.com/piermark/omarchytv/pull/98)), text effects across the full screen ([#100](https://github.com/piermark/omarchytv/pull/100)), top-bar clock centred ([#99](https://github.com/piermark/omarchytv/pull/99)).
- **webOS 25 confirmed** on an LG 55QNED80T6A by @Imacx-maria ([#95](https://github.com/piermark/omarchytv/issues/95)).
- UI languages are still English, Italian and German.

## What's New in `2.13.2-testing` (LG webOS) / `2.13.6-testing` (Samsung Tizen)

One shared web app, two version numbers: the Samsung widget is numbered 2.13.6 so it installs over the earlier 2.13.5 test widget. Release: [GitHub](https://github.com/piermark/omarchytv/releases/tag/v2.13.2-testing-webos-tizen) · [GitLab](https://gitlab.com/piermark/omarchytv/-/releases/v2.13.2-testing-webos-tizen).

- **Bigger text on LG webOS and Samsung Tizen:** launcher text can now be enlarged on both TVs from **Settings > System > Text size**: Small 90%, Normal 100% (default), Large 115% and Extra large 130%. It applies to the whole launcher, it is saved across restarts, and it is translated in English, Italian and German.
- **Crisp Cinemarchy and OMARCHY logos:** the block-art logos are now drawn as vector graphics, so they stay sharp at 1080p and 720p.
- **Lighter screensaver on Samsung:** on Tizen the Aquarium renders at half resolution (it still fills the screen), thanks to the first Samsung test by Wes (@wesleygrimes, #60). webOS stays at full resolution.
- **Samsung Tizen improvements** by @fraction12 (#61): installed-app discovery with native artwork, and real TV/HDMI source switching.
- **Smoother Aquarium screensaver** by @jdtimothy: fewer pauses and audio dropouts, fixed End Credits (#62), and the ducks no longer teleport (#63).

## What's New in `2.13.0-beta` (`versionCode 21`, pre-release)

- **Default Aquarium screensaver: "asciiquarium × Second Reality" homage + 4-channel tracker audio:** the default screensaver (`saverArt = "aquarium"`, sound on by default, `M` toggles mute) is now a small demo in five parts that loop: **Surface** (ship with OMARCHY on the hull, whale and spout, ducks), **Descent**, **Mid waters** (porthole lens, copper bars, the moving OMARCHY castle), **Abyss** (translucent glenz vector, angler fish, leviathan) and an **end credits** scroller with greetz. Many fish species swim in depth lanes with parallax, fish breathe bubbles, and a shark eats fish. The depth header and the right ruler show the same depth. The palette comes from the current Omarchy theme. Audio is my own 4-channel tracker-style tune at 48 kHz stereo, with tracker panning (L R R L), click-free envelopes, per-part variations, an ambient abyss, and VU meters fed by the real channel levels. For burn-in, the whole picture shifts a few pixels slowly, the HUD fades in and out, and nothing stays still. Rendering is capped at 30 fps.
- **Aquarium Classic:** the previous Cyber-TUI Aquarium, with its look and its original ST3 tune, is still available as **Aquarium Classic** (`saverArt = "aquarium-classic"`) in the screensaver picker on Android TV, webOS and Tizen. I only fixed its bugs: full OMARCHY logo, no overlapping text (the ST3 line has its own row; ticker, copper bar and scroller no longer collide), dim sonar column behind the fish, and anti burn-in pixel shift + HUD fade.

  > **A personal homage:** I made the ASCII Aquarium as my personal homage to the 1990s demoscene and to Future Crew's *Second Reality* (1993). All of the code, graphics and audio are original. Nothing was taken from their demo. The fish-tank idea is inspired by [asciiquarium](https://robobunny.com/projects/asciiquarium/) by Kirk Baucom (GPL); no code or art from it was copied, every sprite was drawn from scratch. — Marco Porro

- **Default `last-horizon` ("Eyes Wide") Animated Intro + Random Theme/Wallpaper Toggles:** Starts on **`last-horizon`** (`01-eyes-wide.webp` + `01-eyes-wide.mp4`, artwork by **Erik Johansson** `@erikrjohansson`, used with permission) and rotates across the 5 animated intros (`last-horizon` `01-eyes-wide` and `cumulus` `01..04`) on Home resume while **Random theme** / **Random wallpaper / intro** are enabled; picking any theme or wallpaper manually locks your choice.
- **Sandboxed Plugin Engine (`SpaceX TV` by `@sighmon` & `Agent Desktop` by `@tcballard`):** Manage declarative JSON plugins from `Settings → Plugins` or `omarchy-tv plugins`, featuring the **SpaceX TV** top-bar launch pill (based on `@sighmon`'s MIT Omarchy plugin `omarchy-spacex-tv`) and the companion named after **Tom Ballard's** (`@tcballard`) MIT `omarchy-plugin-grokbot-desktop` (Agent Desktop, formerly Grok Bot Desktop Companion) with blinking capsule eyes (`[ ◉ ◉ ]`).
  - `omarchy-tv plugins catalog [QUERY]` browses the official Omarchy desktop registry ([plugins.omarchy.org/catalog.json](https://plugins.omarchy.org/catalog.json)). By default only TV-relevant entries are shown (media and visual tags such as themes, wallpapers, screensavers, ambience, or a TV manifest); desktop-only bar/shell/quickshell plugins are hidden (`--all` shows them). It is browse-only: each entry shows its repo and PC install command; only plugins that also have an OmarchyTV TV manifest are installable on the TV (`TV ✓`).
- **Queue with subtitles:** `omarchy-tv send URL --queue --sub subs.srt` (local .srt/.vtt sent inline, or a subtitle URL).
- **Wireless debugging pairing (Android 11+):** `omarchy-tv adb-pair 192.168.1.9:37000 123456 --connect 192.168.1.9:5555` (wraps `adb pair`).
- **Universal Android TV & Fire TV Support (`minSdk 24`):** Supports Android 7.0+ (`API 24+`), including Fire TV Stick (Fire OS 6, 7, 8), Google TV, Sony Bravia, Nvidia Shield, TCL, Hisense, Xiaomi, and Sharp AQUOS, plus LG webOS (`.ipk`) and Samsung Tizen (`.wgt`).
- **Send to TV:** `omarchy-tv send <file|URL> [--sub subs.srt] [--queue]`, plus **Send to TV (Cinemarchy)** in the Omarchy menu and a file-manager "Send to TV" action (`pc-plugin/omarchy-tv/share/install-file-manager.sh`).
- **Samsung Tizen (experimental):** build a `.wgt` with `tizen/build-wgt.sh`; guide in `tizen/INSTALL-TIZEN.md`. Community-tested on Samsung TVs (see [Tested TVs](#tested-tvs)).
- **webOS hidden apps:** "Show all hidden apps" and translated labels in the Hidden apps menu.
- **Phone companion:** type `IP:PORT` to use a custom ADB port.
- **Fixes and credits:** IPTV `--epg` parsing fix and corrected wallpaper credits. See `CHANGELOG.md` for details.

### Cinemarchy @dhh37, YouTube embed and the TV companion (2.13.0-beta)

- **@dhh37:** I read DHH's public uploads feed every 6 h (and on open), cache it, merge it with a curated list and mark new videos `NEW`. Only links and metadata; nothing is downloaded.
- **Play inside Cinemarchy (off by default):** the official YouTube IFrame embed with chapter jumps. If YouTube refuses the embed, I open the YouTube app.
- **Grok Bot, the default assistant (built on Tom Ballard's [Agent Desktop](https://github.com/tcballard/omarchy-plugin-grokbot-desktop), formerly Grok Bot Desktop Companion, v0.3.3, MIT, thank you Tom!):** a floating bot in a corner of the home screen.
  - **webOS/Tizen:** it draws Tom's 14 shapes, palette and eyes. It bobs, blinks, looks around, sleeps and drifts to avoid burn-in. Blue opens the chat, holding Blue opens it by voice, and on Tizen the voice/Search key does too when the TV allows it.
  - **Android:** it now draws Tom's 14 shapes, 11 colours and eyes too, with the same bob, blink, glance, sleep and drift, an unread dot, and the same Settings → Grok Bot options (shape, colour, size, name badge, animation, agent). The Blue key opens the chat (thanks, @andersonleite, #65), the mic/Search key opens it by voice, and long-press Menu, then OK, also works.
  - **Answers:** they come from the Grok Bot on your PC: through omarchy-link on Android, and through `omarchy-tv webos serve` with its ask code on webOS/Tizen. Otherwise, Android uses Ask with your chosen AI provider and webOS/Tizen uses grok.com.
  - **Also:** "open Netflix" / "apri YouTube" opens apps on the TV. Links in a reply become OK-to-play buttons.
  - **Grok Bot · Omarchy TUI on LG/Samsung (new in `2.13.9`):** the Android TUI window now runs on webOS and Tizen too: Menu > ⌨ Grok Bot (Omarchy TUI). It switches themes, wallpapers, screensavers and their speed, opens apps and web apps (grok.com, ChatGPT, Claude, Hermes), and asks the same agents as Android: Grok Bot, the AIs signed in on your PC (Claude, Codex, Grok, Hermes, Gemini, ollama…) or Grok Bot diretto. Also new: Menu > Grok Bot & AI, Menu > Web apps, companion offset, and LG app icons now stay after a theme change. Details in [INSTALL-WEBOS.md](webos/INSTALL-WEBOS.md).
  - **What the platforms allow:** the webOS Magic Remote mic always goes to webOS. On Android, Google Assistant stays one setting away (`"voiceKey": "assistant"`).
- Config keys: `cinemarchy.embedPlayer`, `cinemarchy.dhhLastSeen`, `plugins.companionOverlay`, `plugins.companionCorner` (`bottom-right`, `bottom-left`, `top-right`, `top-left`), `plugins.companionOffsetX/Y` (dp, max 240). PC side: `grokbotBridge`, `grokbotDesktopDir`, `grokbotTimeoutS`, and `OMARCHY_GROKBOT_DESKTOP_REF` (defaults to his `v0.2.0` tag). Android, webOS and Tizen: `companionShape`, `companionColor`, `companionSize`, `companionBadge`, `companionAnim`, `companionAgent`. webOS/Tizen: `grokbotCode`. Android: `voiceKey` = `companion` (default) | `launcher` | `assistant`.

## What's New in `2.12.0-beta` (`versionCode 20`)

1. **Native Grok Bot · Omarchy TUI (`AskActivity`) on the TV Home Shelf:**
   - Clicking the **Grok Bot** tile (`grokbot@tv:~$ > GROK BOT [ omarchy · tui ]`) on the TV Home shelf — or selecting `Grok Bot (Omarchy TUI)` in the menu — opens a **native Omarchy-styled TUI assistant window** (`BoxView` 2 px border, `btop`-style legend `grok bot · omarchy tui [<theme>]`, translucent theme surface over the live 4K `WallpaperView`, `CaskaydiaMono` font, and `grokbot@omarchytv:~$` prompt) instead of jumping straight into a raw web browser.
   - **Standalone Local TV & MCP Control (works offline without a PC):** Switch any of the 33 MIT themes (`theme jade-horse`, `theme year-of-the-horse`, `theme hermarchy`, `next theme`, `themes`), cycle 4K wallpapers (`wallpaper`), launch or configure the 37 `tte.js` ASCII screensavers (`screensaver`, `speed slow|normal|fast`), launch installed TV apps or Live TV (`open YouTube`, `open TV`, `apps`), or inspect TV/network/MCP status (`status`, `mcp`) via voice, keyboard, or 1-click D-pad quick chips (`[ ⏭ next theme ]`, `[ 🖼 wallpaper ]`, `[ ✦ screensaver ]`, `[ 📊 status ]`, `[ 📦 apps ]`, `[ ❓ help ]`).
   - **Paired PC / Mac AI Bridge (`OmarchyLink`):** Automatically forwards open-ended AI questions over the authenticated LAN link (Omarchy Link) to your already-authenticated PC/Mac CLI (`grok`, `claude`, `codex`, `gemini`, `hermes`, or local `ollama`) and streams the reply typewriter-style in the TUI terminal.
   - **Optional 1-Click Full Browser WebApp Mode (`[ 🌐 grok.com ]` / `[ 🌐 web ▾ ]`):** Whenever you want the full web interface, select `[ 🌐 grok.com ]` or `[ 🌐 web ▾ ]` inside the TUI header (or from `> Grok Bot & AI`) to open **Grok Web** (`grok.com`), **Grok (X)** (`x.com/i/grok`), **ChatGPT** (`chatgpt.com`), **Claude** (`claude.ai`), or **Hermes** (`hermes.nousresearch.com`) in the sandboxed `:web` process (`WebAppActivity`) with persistent cookies/DOM storage and D-pad cursor.
2. **26 100%-MIT Themes & Bundled 4K Wallpapers + `Sync PC wallpaper` Toggle:**
   - Added 3 new 100%-MIT community themes with all their original 4K wallpapers: DHH's **[`jade-horse`](https://github.com/dhh/omarchy-jade-horse-theme)** and **[`year-of-the-horse`](https://github.com/dhh/omarchy-year-of-the-horse-theme)**, plus Archer Clawbot's **[`hermarchy`](https://github.com/archer-clawbot/omarchy-hermarchy-theme)**.
   - Added 4K Omarchy wordmark wallpapers (`01-omarchy.webp`) for **[`last-horizon`](https://github.com/omacom/omarchy/tree/quattro/themes/last-horizon)**, **[`solitude`](https://github.com/omacom/omarchy/tree/quattro/themes/solitude)**, and **[`starship`](https://github.com/omacom/omarchy/tree/quattro/themes/starship)**, so all **26 bundled MIT themes** include at least one 100%-MIT 4K wallpaper.
   - **`Sync PC wallpaper` Toggle (off by default):** Pairing or syncing with a PC never overwrites the TV's bundled 4K MIT wallpaper unless you explicitly enable *Sync PC wallpaper* in the TV's Themes or Wallpaper menu.
3. **Native MCP Server (TV `POST /mcp` & PC `omarchy-tv mcp`):**
   - Control your TV from **Grok Bot**, **Claude Desktop**, **Cursor**, **Hermes**, or any Model Context Protocol (`2024-11-05`, JSON-RPC 2.0) client using a strict TV-only tool whitelist (`tv_get_status`, `tv_list_themes`, `tv_set_theme`, `tv_send_key`, `tv_launch_app`, `tv_cast_media`, `tv_show_notification`, `tv_open_ai_webapp`).
4. **Screensaver Effect Speed (`Slow / Normal / Fast`):**
   - Adjust the animation speed for all 37 `tte.js` effects and the native ASCII fallback from the Screensaver menu or via the Grok Bot TUI (`speed slow`, `speed normal`, `speed fast`).
5. **Multi-Brand Live TV & Menu Fixes (Community Feedback):**
   - Native **Sharp AQUOS** (`jp.co.sharp.av.android.aquostvapp`) and multi-brand Live TV detection alongside Sony BRAVIA (`com.sony.dtv.tvx`), Google TV (`com.google.android.tv`), TCL, Hisense, and Philips.
   - Smooth D-pad scrolling across long menus (`Themes` menu scrolls smoothly through all 26 themes on 1080p TVs).
   - Fixed `Hide from launcher` on the Home shelf and app grid, and added a direct **Hidden apps** manager in Workspace 5 (`System`).

---

## Cinemarchy 0.1.0-alpha (preview)

Cinemarchy has its own version (0.1.0-alpha), separate from OmarchyTV. It's an early preview, so I'd really appreciate your feedback: open an issue at https://github.com/piermark/omarchytv/issues.

### Grok Bot: Blue key, PC mode and Direct mode

Press **Blue** to chat with Grok Bot, or hold it to talk. On webOS and Tizen, holding Blue for about 0.65 s starts voice. On Android TV the mic key also works when OmarchyTV is the Assistant. Samsung voice/search keys work when the TV lets apps have them.

- **PC mode**: Tom Ballard's ([@tcballard](https://x.com/tcballard)) Agent Desktop (formerly Grok Bot Desktop Companion) on the Omarchy PC. It needs the PC on.
- **Direct mode**: your own Grok Bot webhook routine. It works with the PC off and is used when no PC is linked or the PC can't be reached.
- **Grok voice (optional)**: replies spoken with xAI's TTS (paid API key, off by default).

Full guide: [docs/GROKBOT-DIRECT.md](docs/GROKBOT-DIRECT.md).

---

## All 33 Bundled MIT Themes & Repositories

Every theme bundled in OmarchyTV is **100% MIT-licensed** and ships inside the APK with its palette (`assets/omarchy_themes.json`) and verified 4K WebP wallpapers (`assets/wallpapers/<theme>/`). Full file-by-file provenance is documented in **[THIRD-PARTY.md](THIRD-PARTY.md)**, **[NOTICE](NOTICE)**, and **[launcher/WALLPAPER-PROVENANCE.csv](launcher/WALLPAPER-PROVENANCE.csv)**.

| # | Theme ID | Accent | Bundled 4K Wallpapers | Author | MIT Repository / Source |
|---|---|---|---|---|---|
| 1 | **`tokyo-night`** *(default)* | `#7aa2f7` | `01-liftoff-sunset.webp`, `09-omarchy.webp` | David Heinemeier Hansson / Omarchy · Wallpaper by Tom Ballard ([@tcballard](https://x.com/tcballard), with permission) | [basecamp/omarchy](https://github.com/basecamp/omarchy) · [tcballard/omarchy-theme-tokyo-liftoff](https://github.com/tcballard/omarchy-theme-tokyo-liftoff) |
| 2 | **`jade-horse`** *(new in 2.12)* | `#8bcbb1` | `01-ink-horse.webp`, `02-carved-jade-horse.webp`, `03-mountain-horses.webp`, `04-omarchy.webp` | David Heinemeier Hansson ([@dhh](https://x.com/dhh)) | [dhh/omarchy-jade-horse-theme](https://github.com/dhh/omarchy-jade-horse-theme) (MIT) |
| 3 | **`year-of-the-horse`** *(new in 2.12)* | `#e5ce78` | `01-ink-horse.webp`, `02-paper-horse.webp`, `03-mountain-horses.webp`, `04-omarchy.webp` | David Heinemeier Hansson ([@dhh](https://x.com/dhh)) | [dhh/omarchy-year-of-the-horse-theme](https://github.com/dhh/omarchy-year-of-the-horse-theme) (MIT) |
| 4 | **`hermarchy`** *(new in 2.12)* | `#61d6ff` | `01-hermarchy-command.webp`, `02-hermarchy.webp`, `03-hermarchy.webp`, `04-omarchy.webp` | Archer Clawbot | [archer-clawbot/omarchy-hermarchy-theme](https://github.com/archer-clawbot/omarchy-hermarchy-theme) (MIT) |
| 5 | **`catppuccin`** | `#89b4fa` | `04-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/catppuccin`)](https://github.com/basecamp/omarchy/tree/master/themes/catppuccin) (MIT) |
| 6 | **`catppuccin-latte`** | `#1e66f5` | `02-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/catppuccin-latte`)](https://github.com/basecamp/omarchy/tree/master/themes/catppuccin-latte) (MIT) |
| 7 | **`ethereal`** | `#7d82d9` | `03-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/ethereal`)](https://github.com/basecamp/omarchy/tree/master/themes/ethereal) (MIT) |
| 8 | **`everforest`** | `#7fbbb3` | `02-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/everforest`)](https://github.com/basecamp/omarchy/tree/master/themes/everforest) (MIT) |
| 9 | **`flexoki-light`** | `#205EA6` | `02-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/flexoki-light`)](https://github.com/basecamp/omarchy/tree/master/themes/flexoki-light) (MIT) |
| 10 | **`gruvbox`** | `#7daea3` | `06-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/gruvbox`)](https://github.com/basecamp/omarchy/tree/master/themes/gruvbox) (MIT) |
| 11 | **`hackerman`** | `#82FB9C` | `03-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/hackerman`)](https://github.com/basecamp/omarchy/tree/master/themes/hackerman) (MIT) |
| 12 | **`kanagawa`** | `#dcd7ba` | `02-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/kanagawa`)](https://github.com/basecamp/omarchy/tree/master/themes/kanagawa) (MIT) |
| 13 | **`last-horizon`** | `#b59790` | `01-omarchy.webp` | Omarchy built-in theme (Omarchy contributors) | [omacom/omarchy themes/last-horizon](https://github.com/omacom/omarchy/tree/quattro/themes/last-horizon) · [basecamp/omarchy](https://github.com/basecamp/omarchy) (MIT) |
| 14 | **`lumon`** | `#8bc9eb` | `03-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/lumon`)](https://github.com/basecamp/omarchy/tree/master/themes/lumon) (MIT) |
| 15 | **`lupine`** | `#3264eb` | `06-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/lupine`)](https://github.com/basecamp/omarchy/tree/master/themes/lupine) (MIT) |
| 16 | **`matte-black`** | `#e68e0d` | `04-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/matte-black`)](https://github.com/basecamp/omarchy/tree/master/themes/matte-black) (MIT) |
| 17 | **`miasma`** | `#78824b` | `03-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/miasma`)](https://github.com/basecamp/omarchy/tree/master/themes/miasma) (MIT) |
| 18 | **`nord`** | `#81a1c1` | `04-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/nord`)](https://github.com/basecamp/omarchy/tree/master/themes/nord) (MIT) |
| 19 | **`osaka-jade`** | `#509475` | `04-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/osaka-jade`)](https://github.com/basecamp/omarchy/tree/master/themes/osaka-jade) (MIT) |
| 20 | **`retro-82`** | `#faa968` | `09-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/retro-82`)](https://github.com/basecamp/omarchy/tree/master/themes/retro-82) (MIT) |
| 21 | **`ristretto`** | `#f38d70` | `05-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/ristretto`)](https://github.com/basecamp/omarchy/tree/master/themes/ristretto) (MIT) |
| 22 | **`rose-pine`** | `#56949f` | `04-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/rose-pine`)](https://github.com/basecamp/omarchy/tree/master/themes/rose-pine) (MIT) |
| 23 | **`solitude`** | `#798186` | `01-omarchy.webp` | Omarchy built-in theme (Omarchy contributors) | [omacom/omarchy themes/solitude](https://github.com/omacom/omarchy/tree/quattro/themes/solitude) · [basecamp/omarchy](https://github.com/basecamp/omarchy) (MIT) |
| 24 | **`starship`** | `#ff9f0a` | `01-omarchy.webp` | Omarchy built-in theme (Omarchy contributors) | [omacom/omarchy themes/starship](https://github.com/omacom/omarchy/tree/quattro/themes/starship) · [basecamp/omarchy](https://github.com/basecamp/omarchy) (MIT) |
| 25 | **`vantablack`** | `#8d8d8d` | `05-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/vantablack`)](https://github.com/basecamp/omarchy/tree/master/themes/vantablack) (MIT) |
| 26 | **`white`** | `#6e6e6e` | `04-omarchy.webp` | David Heinemeier Hansson / Omarchy contributors | [basecamp/omarchy (`themes/white`)](https://github.com/basecamp/omarchy/tree/master/themes/white) (MIT) |
| 27 | **`cumulus`** *(animated)* | theme palette | `01-cloud-town-path` .. `04-lighthouse` + 4 animated intros, `05-omarchy.webp` | Erik Johansson ([@erikrjohansson](https://github.com/erikrjohansson)) | [erikrjohansson/omarchy-cumulus-theme](https://github.com/erikrjohansson/omarchy-cumulus-theme) (MIT) |
| 28 | **`tokyo-roadster`** | theme palette | `01-tokyo-wall-ride` .. `10-tokyo-starlight`, `11-omarchy.webp` | Tom Ballard ([@tcballard](https://github.com/tcballard)) | [tcballard/omarchy-theme-tokyo-roadster](https://github.com/tcballard/omarchy-theme-tokyo-roadster) (MIT) |
| 29 | **`neon-glow`** | theme palette | `01-cyberpunk-wordmark` .. `07-red-white-blue-wordmark` (7 neon Omarchy wordmarks) | Erik Johansson ([@erikrjohansson](https://github.com/erikrjohansson)) | [erikrjohansson/omarchy-neon-glow-theme](https://github.com/erikrjohansson/omarchy-neon-glow-theme) (MIT) |
| 30 | **`norrsken`** | theme palette | `01-horisont` (aurora planet edge) | Erik Johansson ([@erikrjohansson](https://github.com/erikrjohansson)) | [erikrjohansson/omarchy-norrsken-theme](https://github.com/erikrjohansson/omarchy-norrsken-theme) (MIT) |
| 31 | **`green-mosaic`** | theme palette | `01-green-mosaic-wordmark`, `02-green-mosaic-logo` | Erik Johansson ([@erikrjohansson](https://github.com/erikrjohansson)) | [erikrjohansson/omarchy-green-mosaic-theme](https://github.com/erikrjohansson/omarchy-green-mosaic-theme) (MIT) |
| 32 | **`blue-mosaic`** | theme palette | `01-blue-mosaic-wordmark`, `02-blue-mosaic-logo` | Erik Johansson ([@erikrjohansson](https://github.com/erikrjohansson)) | [erikrjohansson/omarchy-blue-mosaic-theme](https://github.com/erikrjohansson/omarchy-blue-mosaic-theme) (MIT) |
| 33 | **`campfire`** *(new, made for OmaFire)* | theme palette | the live fire, over `01-campfire.webp` | OmarchyTV (Marco Porro), palette and art from [OmaFire](https://github.com/wesleygrimes/omafire) by Wes Grimes (MIT) | [piermark/omarchy-campfire-theme](https://github.com/piermark/omarchy-campfire-theme) (MIT) |

---

## Documentation

| Topic | Guide |
|---|---|
| Install | [launcher/docs/INSTALL.md](launcher/docs/INSTALL.md) · [Install tips for some TVs](docs/INSTALL-TIPS.md) · [AI-assisted setup](docs/AI-ASSISTED-SETUP.md) · [Safe debloat](docs/DEBLOAT.md) |
| LG webOS, Samsung Tizen, Hisense VIDAA | [webos/INSTALL-WEBOS.md](webos/INSTALL-WEBOS.md) · [tizen/INSTALL-TIZEN.md](tizen/INSTALL-TIZEN.md) · [vidaa/README.md](vidaa/README.md) |
| PC / Mac plugin | [pc-plugin/README.md](pc-plugin/README.md) · [Omarchy bar widget guide](pc-plugin/omarchy-link/docs/GUIDE.md) · [Remote from the bar](pc-plugin/omarchy-link/docs/REMOTE.md) |
| Phone companion | [mobile-companion/README-MOBILE.md](mobile-companion/README-MOBILE.md) |
| Grok Bot | [Grok Bot diretto, without a PC](docs/GROKBOT-DIRECT.md) · [GrokBot Office](pc-plugin/omarchy-link/docs/OFFICE.md) |
| AI agents and remote access | [Remote access and AI agents](docs/REMOTE-AND-AI-GUIDE.md) · [Integrations](docs/INTEGRATIONS.md) · [Tailscale](docs/TAILSCALE.md) · [Cloudflare Tunnel](docs/CLOUDFLARE.md) · [Raspberry Pi](docs/RASPBERRY-PI.md) · [Agent skills](skills/README.md) |
| Lights and VPN | [Ambilight, Hue and Home Assistant](docs/LIGHTS.md) · [WireGuard](docs/WIREGUARD.md) |
| Widgets and AI maker | [Widget packs](docs/WIDGET-PACKS.md) · [Build the TV by talking](docs/AI-MAKER.md) |
| Release guides | [2.21 user guide](docs/OMARCHYTV-2.21-GUIDE.md) · [What's new in 2.21](docs/WHATS-NEW-2.21.md) · [2.20 user guide](docs/OMARCHYTV-2.20-GUIDE.md) · [2.14 user guide](docs/OMARCHYTV-2.14-GUIDE.md) · [CHANGELOG](CHANGELOG.md) |

---

## Trademarks
Netflix, Prime Video, YouTube, Google, Android, Android TV, Google TV, Chromecast, Sony, BRAVIA, Sharp, AQUOS, LG, webOS, X, Disney+, Spotify
and all other product names, logos and app icons are trademarks of their respective owners. They appear only to
identify apps installed on your TV; app icons are loaded from the TV and are not bundled. "Omarchy" and its logo
are the Omarchy project's branding. OmarchyTV is an unofficial fan project, not affiliated with or endorsed by any
of them.

## Thanks
- A huge thank you to **DHH** ([@dhh](https://x.com/dhh)) for creating Omarchy ([omarchy.org](https://omarchy.org)), the inspiration behind this project, for his kind support of OmarchyTV, and for his MIT themes **[`jade-horse`](https://github.com/dhh/omarchy-jade-horse-theme)** and **[`year-of-the-horse`](https://github.com/dhh/omarchy-year-of-the-horse-theme)**. ❤️ OmarchyTV is an unofficial community project and is not affiliated with Omarchy.
- **Anderson Leite** ([@x_andersonleite](https://x.com/x_andersonleite) / [@anderson-leite](https://gitlab.com/anderson-leite)): Sharp AQUOS testing, Issue #3 / #4 / #5 reports, and MR !1.
- **Michael Pfeifer** ([@TheFifeDawg](https://x.com/TheFifeDawg)): Google TV testing, `setupwraith` Wi-Fi diagnosis, and Android 11+ `<queries>` fix.
- **[@ilafayajose](https://gitlab.com/ilafayajose)** and **@wielorzeczownik**: community bug reports and testing.

## Credits and Third-Party Software
- Inspired by **[tv-vibehack](https://github.com/Gathin23/tv-vibehack)** by Gathin (MIT).
- **Omarchy** by David Heinemeier Hansson and contributors ([github.com/basecamp/omarchy](https://github.com/basecamp/omarchy), MIT): logo, icon, theme palettes, wordmark backgrounds, plus **[`omarchy-jade-horse-theme`](https://github.com/dhh/omarchy-jade-horse-theme)** and **[`omarchy-year-of-the-horse-theme`](https://github.com/dhh/omarchy-year-of-the-horse-theme)** (MIT).
- **[`omarchy-hermarchy-theme`](https://github.com/archer-clawbot/omarchy-hermarchy-theme)** by Archer Clawbot (MIT).
- **[`omarchy-cumulus-theme`](https://github.com/erikrjohansson/omarchy-cumulus-theme)** by Erik Johansson ([@erikrjohansson](https://github.com/erikrjohansson)), MIT (c) 2026 Erik Johansson: palette, 4 wallpapers and the 4 matching animated intros.
- **[`omarchy-theme-tokyo-roadster`](https://github.com/tcballard/omarchy-theme-tokyo-roadster)** by Tom Ballard ([@tcballard](https://github.com/tcballard)), MIT (c) 2026 Tom Ballard: palette and 10 wallpapers. Wallpapers are Tom Ballard's work from his MIT repo.
- **Last Horizon `01-eyes-wide`** still and animated intro from [Omarchy's built-in Last Horizon theme](https://github.com/basecamp/omarchy/tree/master/themes/last-horizon) (theme by HANCORE; intro added in basecamp/omarchy PR #9639). The artwork licence is not stated upstream; permission from the artist is pending, see THIRD-PARTY.md.
- **[`last-horizon`](https://github.com/omacom/omarchy/tree/quattro/themes/last-horizon)** and **[`solitude`](https://github.com/omacom/omarchy/tree/quattro/themes/solitude)**, built-in Omarchy themes (omacom/omarchy, MIT) (MIT palettes + Omarchy wordmark 4K wallpapers).
- **[`starship`](https://github.com/omacom/omarchy/tree/quattro/themes/starship)**, built-in Omarchy theme (omacom/omarchy, MIT) (MIT palette + Omarchy wordmark 4K wallpaper).
- **"Liftoff Sunset"** (default Tokyo Night wallpaper) by **Tom Ballard** ([@tcballard](https://x.com/tcballard)), from
  [omarchy-theme-tokyo-liftoff](https://github.com/tcballard/omarchy-theme-tokyo-liftoff); original photograph SpaceX
  (public domain per author); included with the author's permission granted on X on Oct 22, 2026. Thank you, Tom!
- **OmaFire** by Wes Grimes ([@ncfrontiersman](https://x.com/ncfrontiersman), [wesleygrimes/omafire](https://github.com/wesleygrimes/omafire), MIT): `fire.js`, `sound.js`, `night.js`, the campsite image and the eight sound files, vendored unchanged (the scripts only wrapped) for the OmaFire animated wallpapers and their sound; the `campfire` theme's palette is sampled from his scene and its still wallpaper is a frame of his fire. The `campfire` theme for the Omarchy PC is in [piermark/omarchy-campfire-theme](https://github.com/piermark/omarchy-campfire-theme).
- **qrcode-generator 1.4.4** by Kazuhiko Arase ([kazuhikoarase/qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator), MIT): `qrcode.js`, vendored unchanged, for the OmarchyTV QR codes (record sharing, boot, Live screensaver). "QR Code" is a registered trademark of DENSO WAVE INCORPORATED.
- **HAP-NodeJS 0.11.2** by the Homebridge project ([homebridge/HAP-NodeJS](https://github.com/homebridge/HAP-NodeJS), Apache 2.0) and **node-qrcode 1.5.4** by Ryan Day ([soldair/node-qrcode](https://github.com/soldair/node-qrcode), MIT): the optional iPhone Remote backend for rooted webOS (`webos/iphone-remote/`, not bundled in the normal build). The integration is by [@mmdisbrow](https://github.com/mmdisbrow).
- **tte.js** by Flavio Copes, **TerminalTextEffects** by ChrisBuilds, **ttfx** by 37signals/omacom (MIT).
- **Free My TV** contributors (MIT): on-device adb client port.
- **Cascadia Code / CaskaydiaMono** (Microsoft, SIL OFL 1.1) with Nerd Fonts patches (MIT).
- **AndroidX / Media3 ExoPlayer** (Apache 2.0).

Full list with sources, licences, modifications and licence texts: [THIRD-PARTY.md](THIRD-PARTY.md), [NOTICE](NOTICE), and [launcher/WALLPAPER-PROVENANCE.csv](launcher/WALLPAPER-PROVENANCE.csv).
Third-party wallpapers whose licence could not be verified are **not** included.

## Support

OmarchyTV is free and MIT-licensed. If you find it useful and want to support development, you can [buy me a coffee](https://buymeacoffee.com/piermark) or sponsor me on [GitHub Sponsors](https://github.com/sponsors/piermark) — totally optional.

## License
MIT, see [LICENSE](LICENSE).
Copyright (c) 2026 Marco Porro ([x.com/MarcoPorro](https://x.com/MarcoPorro) · [www.marcoporro.it](https://www.marcoporro.it)).
