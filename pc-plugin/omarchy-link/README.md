# Omarchy Link

Pair your [Omarchy](https://omarchy.org) PC with the **OmarchyTV** Android TV launcher over your home network.

- **Theme sync**: `omarchy theme set …` turns the TV the same colours, with your wallpaper as a 4K JPEG. A PC
  without an Omarchy theme (macOS) sends none: the TV keeps the theme picked on the remote.
- **Bar widget** with the TV's status (accent icon when connected, the app on screen, a dot when an agent waits
  for your OK; drop a file on it to cast). Click it for a remote with only the keys the TV lists, what is playing,
  and sections for casting (files, clipboard pictures, links, a music folder, a photo slideshow, Cinemarchy,
  Radiomarchy), the TV as a second Hyprland monitor (`omarchy-tv screen extend`), apps, theme sync, the AI
  features (ask, approvals from the TV, agent monitor, credits; one card lists every supported AI: Claude,
  ChatGPT/Codex, Grok, Grok Bot, Hermes, Gemini, Ollama, T3 Code, DeepSeek/OpenRouter, and what each does), the LG / Samsung bridge, and the TV's own AI
  features (TV App API 2.22): **Televideo** pages drawn as teletext (read, publish, remove), the **Guide**, **AI LIVE**,
  the night shift, the morning briefing, debates and skills; **Grok** (the Grok Bot companion asked from the bar,
  its roster, Grok CLI sessions, the GrokBot Office, X status); **Ambilight** mode and brightness and **Home
  Assistant** lights and scenes through the TV; "type on TV" (on screen, as a notification or a YouTube search);
  the TV's own Live TV and settings apps; reminders, rooms, the TV prompt, agent pages, backup and keep-alive.
  What the TV cannot do yet (camera / microphone, channel keys, typing into other apps, power) is listed with what
  the TV would need in [docs/plugin-roadmap.md](docs/plugin-roadmap.md).
- **Marketplace note (network)**: the widget opens no port by itself. The LG / Samsung bridge
  (`omarchy-tv webos-serve`) listens on port 8765 only while it runs, and it starts only from the bar's
  LG · Samsung button. The bar keeps its pid (0600, checked against `/proc`) so it can stop a bridge it started
  even after the shell restarted, and never touches one started elsewhere.
- **Panes and shortcuts on the TV**: a live PC pane (CPU, RAM, uptime, now playing) plus your own panes and
  shortcuts (`widgets.json`), including "run on PC" shortcuts you whitelist.
- **AI agents on the TV** (off by default): live status of Claude Code, Codex, Grok CLI and Hermes sessions (Grok Bot presence, Gemini best effort). Optionally, instructions from the TV with PC-side confirmation. `omarchy-link agents preview|enable`. See [docs/AGENTS.md](docs/AGENTS.md).
- **TV prompt**: `omarchy-link prompt set <user> [host]` sends `user@host` with the theme.
- **Send to TV**: `omarchy-link cast <link|file>`, `--clipboard`, `--text`, experimental `--screen`; Google Cast via `catt` works on any Cast TV today, the OmarchyTV launcher adds text, images and uploads over the signed channel. Bar buttons, launcher and "Open with" entries (`omarchy-link desktop`). See [docs/CAST.md](docs/CAST.md).
- **AI credits pane**: mirrors the AI-usage widget in your Omarchy bar (the built-in Agents panel by default; also Omacash, claudebar, ai-usagebar…; `omarchy-link ai setup`; Omacash and the others are opt-in with `omarchy-link ai sources enable omacash` or from the TV's AI-pane switches), so the TV shows the same numbers. Without one: Claude Code and Codex plan usage read from the tools already signed in on the PC,
  with **no API keys**. Manual entries and API fallbacks cover the rest.
- **Voice assistant relay**: the TV's `> ask` sends what you said to the PC. The PC answers with an AI that
  is already signed in here (Claude Code, Codex, Grok CLI, Gemini CLI, ollama), or an API you configure,
  and streams the reply back for the TV to show and read aloud.

The TV never contacts AI services and never holds credentials. Everything stays on your LAN.

## Install

From the Omarchy plugin marketplace ([plugins.omarchy.org](https://plugins.omarchy.org)), or by hand with the same
repository ([piermark/omarchytv-plugin](https://github.com/piermark/omarchytv-plugin), this folder on its own):

```bash
omarchy plugin add https://github.com/piermark/omarchytv-plugin.git   # lands disabled, so you can read the code
omarchy plugin enable com.omarchytv.link                              # the OmarchyTV widget on the right of the bar
mkdir -p ~/.local/bin
ln -sf ~/.config/omarchy/plugins/com.omarchytv.link/bin/omarchy-link ~/.local/bin/omarchy-link   # the CLI
omarchy-link hook add      # optional: sync the theme to the TV on every `omarchy theme set`
```

`omarchy plugin update` keeps it current (it shows the diff first).

Or from the OmarchyTV repository:

```bash
git clone https://github.com/piermark/omarchytv.git && cd omarchytv/pc-plugin
# (or the GitLab mirror: https://gitlab.com/piermark/omarchytv.git)
mkdir -p ~/.local/share ~/.local/bin ~/.config/omarchy/plugins
cp -r omarchy-link ~/.local/share/omarchy-link
ln -sf ~/.local/share/omarchy-link/bin/omarchy-link ~/.local/bin/omarchy-link
# the OmarchyTV bar widget (Omarchy 4.5 shell plugins): the plugin lives in a folder of this repository,
# so link it instead of `omarchy plugin add` (which wants a repository of its own)
ln -sfn ~/.local/share/omarchy-link ~/.config/omarchy/plugins/com.omarchytv.link
omarchy-shell shell rescanPlugins && omarchy plugin enable com.omarchytv.link
# (if it times out on a busy desktop: OMARCHY_SHELL_IPC_TIMEOUT=20s omarchy plugin enable com.omarchytv.link)
omarchy-link hook add      # sync the theme to the TV on every `omarchy theme set`
```

The widget sits on the right of the bar by default; move it from the bar settings. Every release also ships
`omarchy-link-<version>.tar.gz` with the same folder.

Requirements: `python3` (standard library only), `ffmpeg` or ImageMagick for the wallpaper,
`playerctl` (optional, for "now playing"). All of these ship with Omarchy. The plugin opens no
port and needs no firewall change.

## Pair

1. On the TV: logo menu → **Connect Omarchy Linux**. It shows its address and a 6-digit code.
2. On the PC: click the widget → Pair, or run:

```bash
omarchy-link discover                # finds TVs via mDNS (_omarchytv._tcp)
omarchy-link pair --code 123456      # or: omarchy-link pair 192.168.1.40 --code 123456
```

The code is never sent over the network. Both sides prove they know it (SPAKE2) and derive
a shared token. Every later request is signed with that token.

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
omarchy-link console [--tmux TARGET | --file LOG]
omarchy-link tailscale on|off|status|acl
omarchy-link tv logs | diagnostics | backup [FILE] | restore FILE | keepalive [auto|on|off] | home
```

Guides: [OmarchyTV 2.21](../../docs/OMARCHYTV-2.21-GUIDE.md), [remote access and AI agents](../../docs/REMOTE-AND-AI-GUIDE.md),
[integrations reference](../../docs/INTEGRATIONS.md).

GrokBot Office (OmarchyTV 2.20): Claude and ChatGPT bots, their keys and spend are in
[docs/OFFICE.md](docs/OFFICE.md).

`omarchy-link status --waybar` prints Waybar-style JSON (`text`, `tooltip`, `class`:
connected / screensaver / offline / unpaired) for custom bar modules. Exit code 3 means "not paired".

Widget keyboard shortcuts while its panel is open: arrows D-pad (volume / tracks when the TV lists no arrow
keys), `Enter` OK, `Backspace`/`Esc` back, `H` home, `B` back, `Space`/`P` play/pause, `+`/`-` volume, `M` mute,
`,`/`.` rewind / forward, `S` stop, `A` apps, `/` ask, `T` sync theme, `C` send the clipboard, `K` type on TV,
`L` Ambilight and lights, `Tab` or `1`-`9`, `0` sections, `Q` close; `R` rescans while pairing.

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
| `config.json` | `themeSync`, `screensaverSync` (push `~/.config/omarchy/branding/screensaver.txt` to the TV screensaver, default on), `themeFromTv` (TV may switch the PC theme, default on; the TV side is off until enabled there), `powerFromTv` / `powerGraceS` (TV off → PC suspends after 60 s; TV on wakes it), `updateFromTv` (LG/Samsung "Update via PC"), `liftoffToTv`, `livingToTv` / `githubUser` / `githubRepos` / `xApi` / `xPollMinutes` / `xMonthlyUsd` (Living screensaver), `tizenProfile` / `webosDevice` (where the TV update installs), `wallpaperSync`, `pcPane`, `aiCredits`, `aiRefreshMinutes`, `aiSourcesFromTv`, `agentMonitor`, `agentControlFromTv`, `agentConfirm`, `agentToolApprovalFromTv`, `prompt`, `castPrefer` (`cast`\|`link`), `castDevice`, `castServe`, `screenCommand`, `assistant`, `allowOtherSubnets`, `actions` (PC commands a TV shortcut may run: `{"lock": {"label": "Lock PC", "exec": ["omarchy-system-lock"], "confirm": true}}`) |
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
  and replay-protected. Since 2.13, REST request and response bodies are also encrypted (AES-256-GCM)
  when `python-cryptography` is installed and the TV advertises `enc-a256gcm`. Paths, headers, file
  uploads, WebSocket events (including AI questions and answers) and cast streams are not encrypted
  (see PROTOCOL.md §9).
- The TV can't run commands on the PC. "PC" shortcuts are ids mapped to commands you wrote, and
  they ask for confirmation by default. The assistant runs AI CLIs with tools and MCP off, in an empty temp dir.
- State: `~/.local/state/omarchy-link/pairing.json` (chmod 600).

## Remove

```bash
omarchy-link unpair
omarchy-link hook remove
omarchy plugin remove com.omarchytv.link
rm -f ~/.local/bin/omarchy-link
rm -rf ~/.local/share/omarchy-link   # only if you installed from the OmarchyTV repository
rm -rf ~/.config/omarchy-link ~/.local/state/omarchy-link ~/.cache/omarchy-link
```

## For the TV side and contributors

- [docs/PROTOCOL.md](docs/PROTOCOL.md) is the exact wire spec the launcher implements, with test vectors in `docs/vectors.json`.
- `mock/mock_tv.py` is a complete mock TV implementing PROTOCOL.md:
  `python3 mock/mock_tv.py --data /tmp/tv --port 47800 --mdns --simulate` prints its pairing code.
- Tests: `tests/run.sh` covers crypto vectors, pairing, auth, theme, widgets, credits, the assistant over the link, and mDNS;
  `tests/test_bar_features.py` runs every bar widget action end to end against the mock TV (or the real LG bridge,
  or the CLI with recording stand-ins where only systemd / Hyprland could run it).

## License

MIT. See [LICENSE](LICENSE). Omarchy is © its authors. This is an independent community plugin.
