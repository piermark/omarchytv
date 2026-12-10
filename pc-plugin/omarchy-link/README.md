# OmarchyTV

The [Omarchy](https://omarchy.org) bar widget that turns your Omarchy PC into the remote, the control room
and the AI desk of your TV running **[OmarchyTV](https://github.com/piermark/omarchytv)**
(`com.omarchytv.link`). The command-line tool behind it is `omarchy-link`.

This is an unofficial community plugin, built on Omarchy. Omarchy is © its authors.

[Usage guide](docs/GUIDE.md) · [The bar as the remote](docs/REMOTE.md) · [What it cannot do yet](docs/plugin-roadmap.md) ·
[Open an issue](https://github.com/piermark/omarchytv-plugin/issues)

| The remote, once the TV is paired | Camera on the TV (Screen tab) |
|---|---|
| ![The remote, once the TV is paired](docs/screenshots/02-remote.png) | ![The Screen tab: second monitor, mirror and the camera on the TV](docs/screenshots/04-screen.png) |

## What it does

Click the OmarchyTV icon in your bar and the TV is one click away: the remote with arrows, OK, volume, channels
and inputs, your theme and wallpaper on the TV, files and links sent to it, the TV as a second monitor, your
webcam in a call screen on the TV, and every AI you already use on this PC answering from the TV. Your agents'
questions show up on the TV and you approve them from the couch, or from the bar.

## How it connects the TV and the PC

```text
 Omarchy PC                                        TV on the same LAN
 ┌──────────────────────────────┐                  ┌──────────────────────────────────┐
 │ bar widget (QML)             │                  │ OmarchyTV launcher (Android TV)  │
 │   └ omarchy-link session ────┼── AES-GCM+HMAC ─▶│   Omarchy Link server :47800     │
 │ omarchy-link CLI / MCP tools │   + WebSocket    │   (pairing code, then a token)   │
 │ AI CLIs already signed in    │◀── questions ────│   remote service, call screen    │
 │ omarchy-tv webos-serve :8765 │◀── HTTP bridge ──│ OmarchyTV app (LG webOS/Samsung) │
 └──────────────────────────────┘                  └──────────────────────────────────┘
```

- **Android / Google TV** (OmarchyTV launcher): the TV is the server, the PC the client. You pair once with the
  6-digit code the TV shows; both sides prove they know it (SPAKE2) and derive a token that signs and
  encrypts (AES-256-GCM, always on) every request, answer, file and event. There is no TLS: request paths,
  headers, sizes and timing stay visible on the LAN (see [PROTOCOL.md](docs/PROTOCOL.md) §5.1 and §9).
  Nothing leaves your LAN and the PC opens no port.
- **LG webOS and Samsung Tizen** (OmarchyTV TV app): those TVs cannot host a server, so the PC runs a small
  bridge (`omarchy-tv webos-serve`, port **8765**, only while you start it from the LG · Samsung tab). With
  `omarchy-tv native pair` the bar can also drive the TV's own remote (LG SSAP, Samsung remote channel).
- **AI**: the TV never holds AI keys. When you ask from the TV, the PC answers with an AI that is already set
  up here (Claude Code, Codex, Grok CLI, Gemini CLI, Ollama…) and streams the reply back.

## New in 2.23: the bar becomes the TV's remote

- **Arrows and OK on the whole TV** (Android 13+), the TV's **settings**, **blank screen** (not standby) and
  the TV's **own microphone** (MIC: the words go to the ask).
- **Channels and inputs**: the CH rocker and HDMI chips (allow "Channels for the PC" on the TV first).
- **LG and Samsung: the TV's own remote** from the Remote and Apps tabs, number keys, typing into the TV's field.
- **Camera on the TV**: your webcam and microphone in an OmarchyTV call screen; the TV asks its owner every
  call and shows a red badge.
- **TV mode** (SUPER+ALT+T: your keyboard drives the TV), **Tell the TV** ("metti Netflix e abbassa le luci"
  becomes a plan you see before it runs), **macros** (Cinema, Night, Party, Pause all, your own) and MCP tools
  for your agents. One closed list of steps, never power. See [docs/REMOTE.md](docs/REMOTE.md).
- **Gemini, Hermes and Ollama bots** in the GrokBot Office, **DeepSeek and OpenRouter** as ask entries.

The TV-side features need OmarchyTV 2.23 on the TV. The widget shows each one only when the TV lists it, so
an older TV keeps working as before.

## Features

- **Theme sync**: `omarchy theme set …` turns the TV the same colours, with your wallpaper as a 4K JPEG. A PC
  without an Omarchy theme (macOS) sends none: the TV keeps the theme picked on the remote.
- **Bar widget** with the TV's status (accent icon when connected, the app on screen, a dot when an agent waits
  for your OK; drop a file on it to cast). Click it for a popup with **11 tabs**: Remote, Cast, Screen, Apps,
  Theme, AI, Grok, Televideo, Ambilight · Lights, LG · Samsung, and Settings. The
  [usage guide](docs/GUIDE.md) walks through every tab, with screenshots and keyboard shortcuts (`K` type on TV,
  `L` lights, `1`–`9` and `0` for the first ten tabs, `Tab` to move, `R` to scan again while pairing).
- **AI**: ask, approvals from the TV, the agent monitor, credits, and one card for every AI OmarchyTV already
  supports (Claude, ChatGPT/Codex, Grok, Grok Bot, Hermes, Gemini, Ollama, T3 Code, DeepSeek/OpenRouter) and
  what each one does. The TV's own studio (TV App API 2.22) is on the same tab: **Televideo**, the **Guide**,
  **AI LIVE**, the night shift, the morning briefing, debates and skills.
- **Grok**: the Grok Bot companion asked from the bar, its roster, Grok CLI sessions, the GrokBot Office, X status.
- **Lights**: Ambilight mode and brightness, plus Home Assistant lights and scenes through the TV.
- **Type on TV**, the TV's own Live TV and settings apps, reminders, rooms, the TV prompt, agent pages, backup
  and keep-alive.
- **Marketplace note (network)**: the widget opens no port by itself. The LG / Samsung bridge
  (`omarchy-tv webos-serve`) listens on port **8765 only while it runs**, and it starts only from the bar's
  LG · Samsung button. The bar keeps its pid (0600, checked against `/proc`) so it can stop a bridge it started
  even after the shell restarted, and never touches one started elsewhere. The PC serves no media in plaintext:
  files, whether you send them or the TV asks for them, go as encrypted uploads (at most 64 MiB, size checked before
  the file is read, streamed from disk in 64 KiB pieces, one upload at a time), or are declined when too big or busy. Only if you turn on `"castServe": true` (or pass `--serve`) does it open a temporary, TV-only plain-HTTP
  port, for a big file, `--screen` or `console`: off by default, documented as unencrypted.
- What the TV still cannot do (typing into other apps' fields on Android TV, arrows on Android 12 and older,
  the PC as a webcam for Meet or Zoom on the TV, power, and the rest) is listed with what the TV would need in
  [docs/plugin-roadmap.md](docs/plugin-roadmap.md).
- **Panes and shortcuts on the TV**: a live PC pane (CPU, RAM, uptime, now playing) plus your own panes and
  shortcuts (`widgets.json`), including "run on PC" shortcuts you whitelist.
- **AI agents on the TV** (off by default): live status of Claude Code, Codex, Grok CLI and Hermes sessions (Grok Bot presence, Gemini best effort). Optionally, instructions from the TV with PC-side confirmation. `omarchy-link agents preview|enable`. See [docs/AGENTS.md](docs/AGENTS.md).
- **TV prompt**: `omarchy-link prompt set <user> [host]` sends `user@host` with the theme.
- **Send to TV**: `omarchy-link cast <link|file>`, `--clipboard`, `--text`, experimental `--screen` (an unencrypted stream, needs `--serve` or `castServe`); Google Cast via `catt` works on any Cast TV today, the OmarchyTV launcher adds text, images and encrypted uploads over the signed channel. Bar buttons, launcher and "Open with" entries (`omarchy-link desktop`). See [docs/CAST.md](docs/CAST.md).
- **AI credits pane**: mirrors the AI-usage widget in your Omarchy bar (the built-in Agents panel by default; also Omacash, claudebar, ai-usagebar…; `omarchy-link ai setup`; Omacash and the others are opt-in with `omarchy-link ai sources enable omacash` or from the TV's AI-pane switches), so the TV shows the same numbers. Without one: Claude Code and Codex plan usage read from the tools already signed in on the PC,
  with **no API keys**. Manual entries and API fallbacks cover the rest.
- **Voice assistant relay**: the TV's `> ask` sends what you said to the PC. The PC answers with an AI that
  is already signed in here (Claude Code, Codex, Grok CLI, Gemini CLI, ollama), or an API you configure,
  and streams the reply back for the TV to show and read aloud.

The TV never contacts AI services and never holds credentials. Everything stays on your LAN.

## Install

From this plugin repository
([GitHub](https://github.com/piermark/omarchytv-plugin),
[GitLab](https://gitlab.com/piermark/omarchytv-plugin)) or, when it is listed, from the
[Omarchy plugin marketplace](https://plugins.omarchy.org):

```bash
omarchy plugin add https://github.com/piermark/omarchytv-plugin.git   # lands disabled, so you can read the code
omarchy plugin enable com.omarchytv.link                              # the OmarchyTV widget on the right of the bar
mkdir -p ~/.local/bin
ln -sf ~/.config/omarchy/plugins/com.omarchytv.link/bin/omarchy-link ~/.local/bin/omarchy-link   # the CLI
omarchy-link hook add      # optional: sync the theme to the TV on every `omarchy theme set`
```

`omarchy plugin update` keeps it current (it shows the diff first).

Or, if you already have the OmarchyTV source tree, you can link this folder in place:

```bash
# from the OmarchyTV repository, in pc-plugin/
mkdir -p ~/.local/share ~/.local/bin ~/.config/omarchy/plugins
cp -r omarchy-link ~/.local/share/omarchy-link
ln -sf ~/.local/share/omarchy-link/bin/omarchy-link ~/.local/bin/omarchy-link
# the plugin lives in a folder of that repository, so link it instead of `omarchy plugin add`
ln -sfn ~/.local/share/omarchy-link ~/.config/omarchy/plugins/com.omarchytv.link
omarchy-shell shell rescanPlugins && omarchy plugin enable com.omarchytv.link
# (if it times out on a busy desktop: OMARCHY_SHELL_IPC_TIMEOUT=20s omarchy plugin enable com.omarchytv.link)
omarchy-link hook add
```

The widget sits on the right of the bar by default; move it from the bar settings. Every release also ships
`omarchy-link-<version>.tar.gz` with the same folder.

Requirements: Omarchy 4.5, `python3` with the `python-cryptography` package (the plugin
refuses to run without it, it never falls back to plaintext), `ffmpeg` or ImageMagick for the wallpaper,
`playerctl` (optional, for "now playing"). All of these ship with Omarchy. The plugin opens no
port and needs no firewall change, except port 8765 while you have started the LG / Samsung
bridge from its button. See the [usage guide](docs/GUIDE.md) for the full list (Android TV vs
LG / Samsung).

## Pair

![If a scan finds no TV: the empty state, with pair-by-IP and a link to the LG / Samsung bridge](docs/screenshots/01a-unpaired-empty.png)

1. On the TV: logo menu → **Connect Omarchy Linux**. It shows its address and a 6-digit code.
2. On the PC: click the widget → Pair, or run:

```bash
omarchy-link discover                # finds TVs via mDNS (_omarchytv._tcp)
omarchy-link pair --code 123456      # or: omarchy-link pair 192.168.1.40 --code 123456
```

The code is never sent over the network. Both sides prove they know it (SPAKE2) and derive
a shared token. Every later request is signed with that token.

If the scan says **No TV answered**, open “Connect Omarchy Linux” on the TV and scan again
(`R`), or pair by IP with the address the TV shows. LG and Samsung TVs never appear in this
list: use the [LG · Samsung](docs/GUIDE.md#lg-and-samsung-webos--tizen) tab (port 8765 starts
only from that button). More detail is in the [usage guide](docs/GUIDE.md#if-scan-says-no-tv-answered).

## The widget

Once paired, the popup has eleven tabs. A shorter tour, with a screenshot of each, is in
the [usage guide](docs/GUIDE.md#the-11-tabs).

| Tab | What it is for | Shortcut |
|---|---|---|
| Remote | Keys the TV lists (arrows, OK, MIC, SET, BLANK, CH, HDMI), Tell the TV, type on TV | `1`, `K` to type |
| Cast | Files, clipboard, links, music, photos, Cinemarchy, radio | `2`, `C` clipboard |
| Screen | The TV as a second Hyprland monitor, mirror, camera on the TV | `3` |
| Apps | Installed apps, plus the TV's own Live TV, settings and inputs | `4`, `A` |
| Theme | Sync the Omarchy theme and wallpaper | `5`, `T` |
| AI | Ask, every supported AI, approvals, agents, credits, TV studio | `6`, `/` to ask |
| Grok | Grok Bot companion, Office, X status | `7` |
| Televideo | Teletext pages, publish and remove | `8` |
| Ambilight · Lights | Ambilight, Home Assistant, TV scenes | `9`, `L` |
| LG · Samsung | Bridge for webOS / Tizen (port 8765 only from this button), the TV's own remote | `0` |
| Settings | Reminders, rooms, prompt, pages, backup, keep-alive | (icon or `Tab`) |

Widget keyboard shortcuts while its panel is open: arrows D-pad (volume / tracks when the TV lists no arrow
keys), `Enter` OK, `Backspace`/`Esc` back, `H` home, `B` back, `Space`/`P` play/pause, `+`/`-` volume, `M` mute,
`,`/`.` rewind / forward, `S` stop, `A` apps, `/` ask, `T` sync theme, `C` send the clipboard, `K` type on TV,
`L` Ambilight and lights, `Tab` or `1`–`9`, `0` sections, `Q` close; `R` rescans while pairing.

![AI: every supported provider, and the TV studio](docs/screenshots/07-ai.png)

![Televideo](docs/screenshots/11-televideo.png)

![Ambilight and lights](docs/screenshots/12-ambilight-lights.png)

![LG · Samsung bridge (demo address `pc.local`; yours is this PC's LAN address)](docs/screenshots/08-lg-bridge-on.png)

## Use

```bash
omarchy-link status                  # connected, app on screen, screensaver
omarchy-link key home | back | play_pause | volume_up | volume_down | mute …
omarchy-link apps; omarchy-link launch com.netflix.ninja
omarchy-link sync-theme --force
omarchy-link push-widgets [widgets.json] [--dry-run]
omarchy-link push-ai --dry-run       # AI credits that would be sent
omarchy-link ai providers            # AIs the TV assistant can use
omarchy-link ai ask "a film for tonight?"
omarchy-link office hire Trimmer --provider claude --role "cuts token use"   # GrokBot Office bot (2.20)
omarchy-link office usage            # Claude / ChatGPT spend this month (Admin API keys only)
omarchy-link liftoff -- make release   # rocket countdown on the TV, red alarm if it fails (exit code passed through)
omarchy-link x setup                 # optional: X API bearer token for mentions on the TV's Living screensaver (0600)
omarchy-link x status                # configured? estimated spend this month vs xMonthlyUsd
omarchy-link unpair
```

New in OmarchyTV 2.23 (see [docs/REMOTE.md](docs/REMOTE.md)):

```bash
omarchy-link key up | down | left | right | select | settings | notifications | sleep_lock
omarchy-link camera                         # your webcam on the TV (the browser asks, then the TV asks)
omarchy-link tv-keys install --apply        # TV mode: SUPER+ALT+T, the keyboard drives the TV
omarchy-tv native pair --lg tv.local        # LG / Samsung: pair the TV's own remote once (--samsung HOST)
```

New in OmarchyTV 2.21 (the TV needs **AI agent alerts while you watch** on for notifications and questions):

```bash
omarchy-link notify "Tests green" --from "Claude Code" [--level warn|alert] [--speak] [--title T] [--quiet]
omarchy-link watch -- make release          # ✓ / ✗ on the TV when it ends [--speak] [--only-fail]
omarchy-link ask "Merge?" --choice Merge --choice Wait [--timeout 120]
omarchy-link page URL [URL…] | --close      # LAN / tailnet pages full screen, up to 4 tiled
omarchy-link pages add ID NAME URL [--icon H] [--badge N] | badge ID N | show ID | remove ID
omarchy-link radio [now|play|pause|next|previous|stop]; omarchy-link open radiomarchy|cinemarchy|arcade|office|home
omarchy-link token add NAME --scope read|notify|control [--max-level info|warn] [--min-level warn|alert] [--expire-days N] [--remote] | list | level ID MAX | floor ID MIN | revoke ID
omarchy-link forget-tv [--dry-run] [--yes]   # 2.22: the TV is leaving: revoke its tokens, unpair, undo the agent setup here
omarchy-link mcp [--scope notify]           # claude mcp add omarchytv -- omarchy-link mcp
omarchy-link agents approvals on|off [--speak]   # Claude Code's permission prompts on the TV (2.22: read aloud)
omarchy-link hook add [all|theme-set post-boot post-update battery-low font-set] | remove | list
omarchy-link remind 20m TEXT | list | cancel ID
omarchy-link room post NAME TEXT [--from WHO] | clear NAME | list
omarchy-link console [--tmux TARGET | --file LOG] --serve   # plain HTTP on the LAN, so it needs --serve or castServe
omarchy-link tailscale on|off|status|acl
omarchy-link wireguard on|off|add NET|status   # 2.24: a WireGuard tunnel home (docs/WIREGUARD.md in the OmarchyTV repo)
omarchy-link offline on|off|status             # 2.24: no internet for omarchy-link; the AI answers with local models only
omarchy-link maker on|off|status|widget TEXT|edit TEXT|theme TEXT|photo [FILE]|undo   # 2.24: build the TV by talking
omarchy-link widgets list|install SRC|add PACK|remove PACK|import FILE|export ID [FILE]|delete ID   # 2.24: open widgets
omarchy-link wrapped [print|show|card [FILE]]  # 2.24: OmarchyTV Wrapped, computed on the TV
omarchy-link newyear on|off|status|test [SECONDS]   # 2.24: the New Year countdown in the bar and on the TV
omarchy-link tv logs | diagnostics | backup [FILE] | restore FILE | keepalive [auto|on|off] | home
```

GrokBot Office (OmarchyTV 2.20): Claude and ChatGPT bots, their keys and spend are in
[docs/OFFICE.md](docs/OFFICE.md). Broader OmarchyTV guides (2.21, remote access, integrations)
live in the [OmarchyTV repository](https://github.com/piermark/omarchytv/tree/main/docs).

`omarchy-link status --waybar` prints Waybar-style JSON (`text`, `tooltip`, `class`:
connected / screensaver / offline / unpaired) for custom bar modules. Exit code 3 means "not paired".

### Run it as a service

The bar widget starts `omarchy-link session` itself and the session ends when that process's stdin closes. Under
systemd there is no widget, so pass `--daemon`: the session then ignores stdin EOF and runs until SIGTERM, while
still reading JSON lines from stdin and writing state on stdout.

```ini
# ~/.config/systemd/user/omarchy-link.service
[Unit]
Description=Omarchy Link session (OmarchyTV)
After=graphical-session.target

[Service]
Type=simple
ExecStart=%h/.local/bin/omarchy-link session --daemon
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
```

```bash
systemctl --user daemon-reload && systemctl --user enable --now omarchy-link.service
journalctl --user -u omarchy-link.service -f     # the same JSON lines the widget consumes
```

## Configure (all optional)

Files live in `~/.config/omarchy-link/`. See `examples/`.

| File | What |
|---|---|
| `config.json` | `themeSync`, `screensaverSync` (push `~/.config/omarchy/branding/screensaver.txt` to the TV screensaver, default on), `castServe` (UNENCRYPTED plain-HTTP serving from this PC for big files, `--screen` and `console`, default off, same as `--serve`), `themeFromTv` (TV may switch the PC theme, default on; the TV side is off until enabled there), `powerFromTv` / `powerGraceS` (TV off → PC suspends after 60 s; TV on wakes it), `updateFromTv` (LG/Samsung "Update via PC"), `liftoffToTv`, `livingToTv` / `githubUser` / `githubRepos` / `xApi` / `xPollMinutes` / `xMonthlyUsd` (Living screensaver), `tizenProfile` / `webosDevice` (where the TV update installs), `wallpaperSync`, `pcPane`, `aiCredits`, `aiRefreshMinutes`, `aiSourcesFromTv`, `agentMonitor`, `agentControlFromTv`, `agentConfirm`, `agentToolApprovalFromTv`, `prompt`, `castPrefer` (`cast`\|`link`), `castDevice`, `castServe`, `screenCommand`, `assistant`, `allowOtherSubnets`, `actions` (PC commands a TV shortcut may run: `{"lock": {"label": "Lock PC", "exec": ["omarchy-system-lock"], "confirm": true}}`) |
| `widgets.json` | extra panes and shortcuts for the TV |
| `ai.json` | AI credits: which bar widget to mirror (`omarchy-link ai setup`), manual entries, API fallbacks, auto-detection. See [docs/AI-CREDITS.md](docs/AI-CREDITS.md). |
| `assistant.json` | voice assistant providers, default, memory, API fallbacks. See [docs/ASSISTANT.md](docs/ASSISTANT.md). |

Keys, when you choose to use API providers, are referenced (`env:NAME`, `file:PATH` with chmod 600,
`cmd:pass show …`) rather than pasted into the files.

## Security

- LAN only. The PC refuses non-private addresses and, by default, anything outside its own subnets.
  The TV accepts only its subnet.
- The TV is the server and the PC the client. Omarchy's default-deny firewall stays as it is.
- Pairing uses a single-use 6-digit code with SPAKE2: no offline guessing, and 5 attempts per code.
- Every request, response and event is authenticated (HMAC with the pairing token), timestamped
  and replay-protected. Since 2.23.1 everything the PC sends or accepts after pairing is also encrypted
  with AES-256-GCM, and it is not optional: REST bodies and answers, uploaded cast files and theme ZIPs
  (streamed in 64 KiB authenticated chunks) and WebSocket events (including AI questions and answers). There
  is no plaintext mode and no downgrade: with a launcher older than 2.23.1 the plugin refuses to upload
  files or open the event socket, and tells you to update the TV. Request paths, headers, sizes and timing
  are still visible on the LAN, and there is no TLS (see PROTOCOL.md §5.1 and §9). Cast
  URLs are fetched by the TV from their source and are not part of Link. The PC serves no bytes in plaintext
  unless you turn on `"castServe": true` (or `--serve`): files that fit the TV's upload limit are always
  encrypted, bigger files are declined, and only that opt-in lets the PC serve a big file, the screen mirror or
  the console page as plain HTTP (TV-only, one-time URL, readable on the LAN).
- Runtime files (locks, liftoff state) live in a `0700` directory that is checked with `lstat` (a real
  directory, yours, not a symlink); if it is not, the plugin refuses to use it.
- The TV can't run commands on the PC. "PC" shortcuts are ids mapped to commands you wrote, and
  they ask for confirmation by default. The assistant runs AI CLIs with tools and MCP off, in an empty temp dir.
- The pairing code and the LG/Samsung ask code are never shown whole in the widget (two characters, then dots).
- State: `~/.local/state/omarchy-link/pairing.json` (chmod 600).
- Port 8765 is opened only while the LG / Samsung bridge, started from its button, is running.

## Remove

```bash
omarchy-link unpair
omarchy-link hook remove
omarchy plugin remove com.omarchytv.link
rm -f ~/.local/bin/omarchy-link
rm -rf ~/.local/share/omarchy-link   # only if you installed from the OmarchyTV repository
rm -rf ~/.config/omarchy-link ~/.local/state/omarchy-link ~/.cache/omarchy-link
```

## Documentation

- [docs/GUIDE.md](docs/GUIDE.md): the full guide. [Install](docs/GUIDE.md#install),
  [pairing](docs/GUIDE.md#pair-an-android-or-google-tv), [the 11 tabs](docs/GUIDE.md#the-11-tabs),
  [LG and Samsung](docs/GUIDE.md#lg-and-samsung-webos--tizen), [troubleshooting](docs/GUIDE.md#troubleshooting),
  [update and uninstall](docs/GUIDE.md#update-and-uninstall), [privacy](docs/GUIDE.md#privacy).
- [docs/REMOTE.md](docs/REMOTE.md): TV mode, Tell the TV, macros and the agents' remote tools.
- [docs/CAST.md](docs/CAST.md), [docs/AGENTS.md](docs/AGENTS.md), [docs/ASSISTANT.md](docs/ASSISTANT.md),
  [docs/AI-CREDITS.md](docs/AI-CREDITS.md), [docs/OFFICE.md](docs/OFFICE.md): send to TV, agents, the voice
  assistant, AI credits and the GrokBot Office.

## For the TV side and contributors

- [docs/GUIDE.md](docs/GUIDE.md) is the widget tour (all 11 tabs, screenshots, pairing, the
  bridge, troubleshooting and privacy).
- [docs/plugin-roadmap.md](docs/plugin-roadmap.md) is what the widget cannot do yet, and what
  the TV would need first.
- [docs/PROTOCOL.md](docs/PROTOCOL.md) is the exact wire spec the launcher implements, with test vectors in `docs/vectors.json`.
- `mock/mock_tv.py` is a complete mock TV implementing PROTOCOL.md:
  `python3 mock/mock_tv.py --data /tmp/tv --port 47800 --mdns --simulate` prints its pairing code.
- Tests: `tests/run.sh` covers crypto vectors, pairing, auth, theme, widgets, credits, the assistant over the link, and mDNS;
  `tests/test_bar_features.py` runs every bar widget action end to end against the mock TV (or the real LG bridge,
  or the CLI with recording stand-ins where only systemd / Hyprland could run it).

Something missing or broken? [Open a GitHub issue](https://github.com/piermark/omarchytv-plugin/issues).
The same repository is on [GitLab](https://gitlab.com/piermark/omarchytv-plugin).

## License

MIT. See [LICENSE](LICENSE). Omarchy is © its authors. This is an unofficial community plugin, built on Omarchy.
