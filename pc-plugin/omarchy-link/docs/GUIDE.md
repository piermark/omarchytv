# Using the OmarchyTV bar widget

This is the install and usage guide for the **OmarchyTV** widget (`com.omarchytv.link`) in the
[Omarchy](https://omarchy.org) bar. It is an unofficial community plugin, built on Omarchy.
The command-line tool that talks to the TV is `omarchy-link`.

Screenshots below are of the widget on an Omarchy desktop. They use demo names and
`pc.local` in place of a real address. The six-digit TV pairing code and the LG/Samsung
ask code are never shown whole (two characters, then dots).

If something is missing or broken, [open a GitHub issue](https://github.com/piermark/omarchytv-plugin/issues).

## Requirements

- An Omarchy 4.5 PC (Quickshell bar plugins).
- `python3` (the standard library is enough). `ffmpeg` or ImageMagick for wallpapers.
  `playerctl` is optional, for “now playing”. All of these ship with Omarchy.
- **Android / Google TV:** the OmarchyTV launcher on the TV, on the same LAN as the PC.
- **LG webOS / Samsung Tizen:** the OmarchyTV TV app, plus `omarchy-tv` (the OmarchyTV PC
  tools) so the widget can start the bridge.
- The widget itself opens no port and needs no firewall change. The only port it may open
  is **8765**, and only while the LG / Samsung bridge is running (see [below](#lg-and-samsung-webos--tizen)).

## Install

From the plugin repository
([GitHub](https://github.com/piermark/omarchytv-plugin),
[GitLab](https://gitlab.com/piermark/omarchytv-plugin)) or, when it is listed, from the
[Omarchy plugin marketplace](https://plugins.omarchy.org):

```bash
omarchy plugin add https://github.com/piermark/omarchytv-plugin.git   # lands disabled, so you can read the code
omarchy plugin enable com.omarchytv.link                              # the OmarchyTV widget on the right of the bar
mkdir -p ~/.local/bin
ln -sf ~/.config/omarchy/plugins/com.omarchytv.link/bin/omarchy-link ~/.local/bin/omarchy-link
omarchy-link hook add      # optional: sync the theme to the TV on every `omarchy theme set`
```

`omarchy plugin update` keeps it current (it shows the diff first). The widget sits on the
right of the bar by default; move it from the bar settings.

The full command list, service unit and config files are in the [README](../README.md).

## Pair an Android or Google TV

1. On the TV: logo menu → **Connect Omarchy Linux**. It shows the TV's address and a
   6-digit code.
2. On the PC: click the widget. It scans the LAN for `_omarchytv._tcp`.

![Pairing: a scan that found no TV, with the empty-state help and pair-by-IP](screenshots/01a-unpaired-empty.png)

If a TV answers, pick it, type the code, and press Pair.

![Pairing: a TV found on the network](screenshots/01b-unpaired-found.png)

The code is never sent over the network. Both sides prove they know it (SPAKE2) and derive
a shared token. Every later request is signed with that token.

You can also pair from a terminal: `omarchy-link discover`, then
`omarchy-link pair --code 123456` (or `omarchy-link pair 192.168.1.40 --code 123456`,
using the address the TV shows).

LG and Samsung TVs never appear in this scan. Use [LG · Samsung](#lg-and-samsung-webos--tizen) instead.

### If SCAN says “No TV answered”

That empty state (screenshot above) is normal until the TV is advertising itself.

- Open **Connect Omarchy Linux** on the TV and leave that screen up, then click **Scan again**
  (or press `R`).
- PC and TV must be on the same LAN. By default the PC refuses addresses outside its own
  subnets.
- Some networks filter multicast. If scan stays empty, pair by IP: type the address the TV
  shows (the field's example, `192.168.1.50`, is only a placeholder) and press Next.
- A firewall on the PC does not need a new hole: the PC is the client, the TV listens on
  port 47800.
- If you meant an LG or Samsung TV, it will never show up here. Click **LG · Samsung**.

## The 11 tabs

Once the widget is paired with an Android / Google TV, the popup has eleven tabs. Press
`Tab` to move between them, or `1`–`9` and `0` for the first ten (Remote through
LG · Samsung). Settings has no number key: click its icon or keep tabbing. `Esc` goes back
to Remote, or closes the popup from Remote.

On an LG / Samsung bridge only four tabs appear: LG · Samsung, AI, Grok and Televideo.

### 1. Remote

![Remote: arrows and OK, MIC, SET, BLANK, the CH rocker, Tell the TV and type-on-TV](screenshots/02-remote.png)

A remote with only the keys the TV lists. With OmarchyTV 2.23 on an Android 13+ TV that is
the whole remote: **arrows and OK** in every app, **SET** (the TV's settings), **BLANK**
(blanks the screen, not standby: any key wakes it) and **MIC** (the TV's own microphone; the
words go to the ask). Turn on the OmarchyTV remote service on the TV (Settings ›
Accessibility) for arrows, OK and BLANK. The **CH** rocker and the **HDMI** chips appear on
TVs with a tuner after you allow "Channels for the PC" in the TV's Settings › PC link.
On older TVs the D-pad stays a media pad (volume and tracks).

**Tell the TV** turns plain words ("metti Netflix e abbassa le luci", "volume up 3") into
a plan of remote steps. The plan is shown first and runs only when you press **Do it**.
Macros (Cinema, Night, Party, Pause all and your own) run a saved plan in one click. See
[REMOTE.md](REMOTE.md), which also covers **TV mode**: `omarchy-link tv-keys install --apply`,
then SUPER+ALT+T and your keyboard drives the TV until you press it again.

Type on TV (`K`) puts text on the screen as a notification, a YouTube search, or a short
cast. On Android TV it cannot type into another app's text field yet (see the
[roadmap](plugin-roadmap.md)); on LG and Samsung, with the TV's own remote paired, it can.

![Type on TV](screenshots/13-type-on-tv.png)

Keyboard while Remote is open: arrows are a D-pad when the TV lists arrow keys, otherwise
volume and tracks; `Enter` is OK or play/pause; `Backspace` is Back; `H` home, `B` back,
`Space`/`P` play/pause, `+`/`-` volume, `M` mute, `,`/`.` rewind / forward, `S` stop.

### 2. Cast

![Cast: files, links, clipboard, music, photos, Cinemarchy and radio](screenshots/03-cast.png)

Send a file, a link, the clipboard (also `C`), a music folder, a photo slideshow,
Cinemarchy or Radiomarchy to the TV. There is a single play/pause control (pause and
resume are the same key on the TV).

### 3. Screen

![The TV as a second Hyprland monitor](screenshots/04-screen.png)

Use the TV as a second Hyprland monitor (`omarchy-tv screen extend`), or mirror and stop
the session. After a successful extend the tab shows the layout and a way to move a window
to that screen. Mirroring is an unencrypted stream, so it needs `"castServe": true` in `config.json` (see [CAST.md](CAST.md#ports-and-privacy)); the extended monitor goes through the same stream.

**Camera on the TV** (OmarchyTV 2.23, Android TV): **Start** opens a page in your browser,
which asks for the webcam and microphone; the TV then asks its owner (Don't allow has the
focus, Allow waits 1.5 s), shows the call screen with a red badge, and Back, Home or **Hang
up** ends it. The video goes from the browser straight to the TV on your LAN. From a
terminal: `omarchy-link camera`. It is not a webcam for other TV apps (Meet, Zoom).

![Screen extended, with a stop control](screenshots/04-screen-extended.png)

### 4. Apps

![Installed apps, plus the TV's own Live TV, settings and inputs](screenshots/05-apps.png)

Launch apps the TV lists. **The TV itself** opens the tuner's Live TV app, the TV settings
and the inputs app when those packages are present. Channels and HDMI inputs themselves are
on the Remote tab (OmarchyTV 2.23).

### 5. Theme

![Theme sync and a preview of the current Omarchy theme](screenshots/06-theme.png)

Push the current Omarchy theme and wallpaper to the TV (`T` also syncs). “Add to TV themes”
is available only for a theme you added yourself, not a stock one.

### 6. AI

![AI tab: ask, every supported AI, approvals, agents, credits and the voice assistant](screenshots/07-ai.png)

Ask the same AIs the TV's `> ask` uses (`/` focuses the box). **Your AIs on the TV** lists
Claude, ChatGPT / Codex, Grok, Grok Bot, Hermes, Gemini, Ollama, T3 Code and
DeepSeek / OpenRouter, and lights up monitor, ask, credits and Office when that AI is set
up on this PC. Approvals from the TV, the agent monitor, AI credits and the voice assistant
relay live here too.

The TV's own studio (TV App API 2.22) is on the same tab: AI LIVE, the night shift, the
morning briefing, debates, the Guide, skills, and Claude Code approvals / hooks / providers.

![AI LIVE, briefing, debate, the Guide and skills](screenshots/07b-ai-tv-studio.png)

### 7. Grok

![Grok Bot companion, roster, Office and X status](screenshots/10-grok.png)

The Grok Bot companion (ask and sync the roster), Grok CLI sessions, the GrokBot Office,
and X status. The X API key is set only at the terminal (`omarchy-link x setup`), never in
the popup.

### 8. Televideo

![Televideo: a teletext page, Fastext, publish and remove](screenshots/11-televideo.png)

Read Televideo pages as teletext (Fastext colours included), and publish, edit or remove
pages from the PC.

### 9. Ambilight · Lights (`L`)

![Ambilight mode, brightness and a halo preview](screenshots/12-ambilight-lights.png)

Set the Ambilight mode and brightness (the TV repaints when its Home rebuilds). Home
Assistant lights and scenes, and saved TV scenes, are on the same tab. Hue Bridge pairing
and the hub choice stay on the TV, on purpose.

![Home Assistant lights and scenes](screenshots/12b-lights-ha-scenes.png)

### 10. LG · Samsung

Covered in [its own section](#lg-and-samsung-webos--tizen). When you are already paired to
an Android TV, this tab is still here so you can start a bridge for a second, webOS or
Tizen, set. It is also where you pair **the TV's own remote** for LG and Samsung.

### 11. Settings

![Settings: reminders, rooms, prompt, agent pages, backup and keep-alive](screenshots/09-settings-tools.png)

Reminders, rooms on the TV Home, the `user@host` prompt, agent pages, desktop entries,
backup and keep-alive, plus a short keyboard legend.

## Keyboard shortcuts

These apply while the popup is open.

| Key | Action |
|---|---|
| `Tab` / `Shift+Tab` | Next / previous tab |
| `1`–`9`, `0` | Jump to the first ten tabs (Remote … LG · Samsung) |
| `Esc` | Back to Remote, or close from Remote / Pair |
| `Q` | Close |
| `H` or `G` | Home on the TV |
| `B` | Back on the TV |
| `Space` or `P` | Play / pause |
| `+` / `-` | Volume |
| `M` | Mute |
| `,` / `.` | Rewind / fast forward |
| `S` | Stop |
| arrows | D-pad, or volume and tracks if the TV lists no arrow keys |
| `Enter` | OK, or play / pause |
| `Backspace` | Back on the TV (from Remote) |
| `A` | Apps tab |
| `/` | Ask on the AI tab |
| `T` | Sync the theme |
| `C` | Cast the clipboard |
| `K` | Type on TV |
| `L` | Ambilight · Lights |
| `R` | Scan again (only on Pair) |

## LG and Samsung (webOS / Tizen)

Those TVs do not advertise themselves on the network, so they pair the other way round:
this PC runs a short-lived bridge, and you type this PC's address on the TV.

![LG · Samsung bridge on, with the address to type on the TV](screenshots/08-lg-bridge-on.png)

1. In the widget, open **LG · Samsung** and click **Start bridge**.
2. Open OmarchyTV on the LG or Samsung TV.
3. Enter the address shown (`pc.local:8765` in the screenshot; yours will be this PC's
   LAN address and port 8765).
4. For the TV's Grok Bot tile, use **Ask code** — it copies the whole code. The popup
   never shows it whole (two characters, then dots).

The bridge is `omarchy-tv webos-serve` on port **8765**. The widget starts it only from
this button. It opens no port of its own at any other time. While the bridge runs, this PC
listens on 8765 on the LAN; stop it when the TV is set up. The widget stores the bridge's
pid (mode 0600, checked against `/proc`) so it can stop a bridge it started even after the
shell restarts, and it never stops one started elsewhere.

The bridge is plain HTTP, and an LG or Samsung TV cannot do Omarchy Link's encryption, so the bridge **does not serve your media folders** (Cinemarchy › Omarchy PC) unless you turn on `"castServe": true` in `config.json`. Without it the TV's list shows a message saying so. Turn it on only on a network you trust: the files then cross the LAN unencrypted.

With the bridge on, Televideo, the Guide, AI LIVE and the night shift work from the bar:

![Televideo through the LG / Samsung bridge](screenshots/08b-lg-bridge-televideo.png)

### The TV's own remote (LG and Samsung)

The OmarchyTV app on webOS and Tizen cannot press keys outside itself, but the TV can be
driven through its own network remote. Pair it once from the PC:

```bash
omarchy-tv native pair --lg tv.local        # or --samsung tv.local; answer the prompt on the TV
omarchy-tv native status
```

Or click **The TV's own remote › Pair** in the LG · Samsung tab. With the bridge on and no
Android TV paired, the bar then gets **Remote** and **Apps** tabs that drive the TV itself:
arrows and OK in every app, volume, channel up / down, number keys, the inputs key, other
apps, and typing into the field the TV has focused. The TLS certificate is pinned at
pairing and the key is stored with mode 0600. An LG TV may refuse some permissions of the
unsigned manifest: those calls say so, the rest works. `omarchy-tv native forget` removes it.

## Privacy

- Everything stays on your LAN. The TV never contacts AI services and never holds
  credentials; the PC already signed in there does the work.
- Pairing uses a single-use 6-digit code with SPAKE2: no offline guessing, and 5 attempts
  per code.
- Every request, response and event is authenticated (HMAC with the pairing token),
  timestamped and replay-protected. Since 2.23.1 all bodies are also encrypted (AES-256-GCM) and
  there is no plaintext fallback: REST bodies, file uploads (cast files, theme ZIPs) and WebSocket events.
  `python-cryptography` is required, and the TV must run the launcher 2.23.1 or newer for files and events.
  See [PROTOCOL.md](PROTOCOL.md) §5.1 and §9 for what is still visible (paths, headers, sizes, cast streams).
- The TV cannot run commands on the PC. “PC” shortcuts are ids mapped to commands you
  wrote, and they ask for confirmation by default.
- The six-digit pairing code and the LG/Samsung ask code are never shown whole in the
  widget.
- State lives in `~/.local/state/omarchy-link/pairing.json` (mode 600). API keys you
  choose to use are referenced (`env:`, `file:`, `cmd:`), not pasted into config files.
- The bridge port (8765) is closed when you stop the bridge.

## Troubleshooting

| Symptom | What to do |
|---|---|
| The widget does not appear | `omarchy plugin enable com.omarchytv.link`, then `omarchy-shell shell rescanPlugins`. On a busy desktop: `OMARCHY_SHELL_IPC_TIMEOUT=20s omarchy plugin enable com.omarchytv.link`. |
| Scan says "No TV answered" | Leave **Connect Omarchy Linux** open on the TV and press `R`; or pair by IP with the address the TV shows. See [above](#if-scan-says-no-tv-answered). |
| "is not on a subnet of this PC" | PC and TV must be on the same LAN. For a TV on another private subnet set `"allowOtherSubnets": true` in `~/.config/omarchy-link/config.json`. |
| The icon is grey after it worked | The TV is off, asleep or on another network. `omarchy-link status` says which. A TV that forgot the PC (reset, reinstall) needs a new pairing: `omarchy-link unpair`, then pair again. |
| `clock_skew` errors | The PC and the TV clocks differ by more than 2 minutes: turn on automatic time on both. |
| The D-pad only changes volume | Arrows and OK need OmarchyTV 2.23 on an Android 13+ TV with the OmarchyTV remote service on (Settings › Accessibility). |
| No CH rocker or HDMI chips | Allow "Channels for the PC" in the TV's Settings › PC link. TVs without a tuner have no channels. |
| Camera: the browser shows nothing | Allow the camera in the browser; the TV must say yes within the prompt. Only one call at a time. |
| LG / Samsung: the TV cannot reach the bridge | Start it from the LG · Samsung tab and type the address it shows, with `:8765`. A firewall on the PC must allow 8765 from the LAN while it runs. |
| LG: some native keys say "refused" | Your TV refused part of the unsigned manifest; the other keys keep working. Pair again after a TV update. |
| Theme does not follow `omarchy theme set` | `omarchy-link hook add`, or click **Sync** in the Theme tab. |
| Anything else | `omarchy-link tv diagnostics` and `journalctl --user -u omarchy-link -n 100`, then [open an issue](https://github.com/piermark/omarchytv-plugin/issues) with the output (it contains no tokens). |

## Update and uninstall

Update: `omarchy plugin update` shows the diff, then updates. If you linked a copy from the
OmarchyTV repository, pull that repository (or extract the new `omarchy-link-<version>.tar.gz`
over `~/.local/share/omarchy-link`) and run `omarchy-shell shell rescanPlugins`.

Uninstall:

```bash
omarchy-link unpair                       # the TV forgets this PC
omarchy-link hook remove                  # no more theme sync on `omarchy theme set`
omarchy-link tv-keys remove --apply       # only if you installed TV mode
omarchy plugin remove com.omarchytv.link
rm -f ~/.local/bin/omarchy-link
rm -rf ~/.local/share/omarchy-link        # only if you installed from the OmarchyTV repository
rm -rf ~/.config/omarchy-link ~/.local/state/omarchy-link ~/.cache/omarchy-link
```

If the TV is leaving for good (sold, given away), run `omarchy-link forget-tv` first: it
revokes the app tokens you gave out, unpairs and undoes the agent setup on this PC.

## What it cannot do yet

Typing into another app's text field on Android TV, arrows and OK on Android 12 and older,
the PC as a webcam for other TV apps (Meet, Zoom), the TV's power keys, and some AI and
lights limits have no path on the TV today. Each item, and what the TV would need first, is
in [plugin-roadmap.md](plugin-roadmap.md).

## Issues and licence

[Open an issue](https://github.com/piermark/omarchytv-plugin/issues) on GitHub (the same
project is mirrored on [GitLab](https://gitlab.com/piermark/omarchytv-plugin)).

MIT. See [LICENSE](../LICENSE). Omarchy is © its authors. This is an unofficial community
plugin, built on Omarchy.
