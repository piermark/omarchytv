# Bar widget: what it cannot do yet

How to use the widget, with screenshots of every tab, is in [GUIDE.md](GUIDE.md).

The Omarchy bar widget (`ui/`, `lib/omarchy_link/bar.py`) only runs what OmarchyTV and its PC tools already
support: the signed link protocol ([PROTOCOL.md](PROTOCOL.md)), the TV App API v2.22 and the `omarchy-link` /
`omarchy-tv` commands. The features below were asked for but have no TV-side path today, so the widget leaves
them out. Each entry says what the TV (launcher, webOS / Tizen app or protocol) would need first.
The widget's part is small in every case: one more whitelisted call in `bar.tv_call` and a button.

## Done for the next version (TV side and widget)

The bar as the remote ([REMOTE.md](REMOTE.md)): **TV mode** (SUPER+ALT+T, the keyboard drives the TV), **Tell the
TV** (plain words or the PC's AI become a plan you see first), **macros** (Cinema, Night, … and your own) and
**agents** (`tv_remote_steps`, `tv_macro_run`), all on one closed list of steps; Android TV and LG / Samsung alike.

AIs (PC side, plus the TV's Office): **Gemini, Hermes and Ollama bots in the GrokBot Office** (hired on the tools
already set up on this PC, no key, the TV's hire chip and "hire a bot on Gemini" sentences), and **DeepSeek and
OpenRouter as ask entries of their own** (`deepseek_api`, `openrouter_api`, over the OpenAI-compatible client).

These need the next OmarchyTV on the TV (launcher 2.23); the widget shows them only when the TV lists the
capability, so an older TV keeps today's behaviour.

- **Arrows and OK on the TV's whole UI**: the OmarchyTV remote accessibility service performs the D-pad global
  actions (`key:up` … `key:select`). Android 13 (API 33) and later only: older Android TVs have no D-pad global
  action and keep answering 409, and the widget's D-pad then stays a media pad.
- **The TV's settings and quick settings**: keys `settings` (always) and `notifications` (with the service). The
  remote's SET key.
- **Speak to the TV from the PC**: `POST /v1/assistant/listen` opens the TV's own microphone prompt
  (`assistant:listen`); the audio stays on the TV and the words come back as the usual ask. The remote's MIC key.
- **Channels**: `GET /v1/tv/channels`, `POST /v1/tv/channel {id | number | step}` (`tv:channels`), on TVs with the
  TV Input Framework, after the owner allows "Channels for the PC" (`READ_TV_LISTINGS`) in Settings › PC link.
  The remote's CH rocker. Steps start from the channel OmarchyTV last tuned: the TV app does not say which one
  is on.
- **Inputs**: `GET /v1/tv/inputs`, `POST /v1/tv/input {id}` (`tv:inputs`) for passthrough inputs such as HDMI. The
  HDMI chips under the remote.
- **Blank the screen**: key `sleep_lock` (`GLOBAL_ACTION_LOCK_SCREEN`, Android 9+, with the service). It is not
  standby. The remote's BLANK key.
- **The lights hub**: `GET /v1/lights` (hub, mode, a status line, no secrets) and `POST /v1/lights/push`
  (`lights`). "Paint now" in Ambilight · Lights.
- **LG webOS / Samsung Tizen: the TV's own remote** (PC side only, any OmarchyTV version): `omarchy-tv native pair
  --lg | --samsung HOST` once (the TV's prompt), then the bridge's `/v1/native/*` routes. With the bridge on and no
  Android TV paired, the bar gets Remote and Apps tabs that drive the TV itself: arrows and OK in every app,
  volume, channel up / down, number keys, its inputs key, other apps, and typing into the TV's focused field.

## Camera and microphone

**The PC's webcam and microphone on the TV**: done for the next version, inside OmarchyTV's own call screen
(`media:camera-in`, `POST /v1/rtc`, `omarchy-link camera`, "Camera on the TV" in the Screen tab). The browser on
the PC captures and sends WebRTC straight to the TV on the LAN; the TV asks its owner every call and shows a red
badge while it runs.
Still not possible: Meet, Zoom or any other TV app seeing the PC as the TV's webcam. That needs a virtual camera
(a system camera HAL), which a normal Android TV app cannot provide. Not on LG / Samsung either (no WebRTC call
screen in the webOS / Tizen app yet).

**Voice from the PC's microphone into the TV's `> ask`.**
Done the private way: the MIC key opens the TV's own microphone (above). Sending the PC's audio to the TV
(`PUT /v1/assistant/audio`, 16 kHz Opus, ≤ 30 s) is not done, and the PC still has no speech-to-text.

## The TV as a whole, not only OmarchyTV

**Typing into any text field on the TV** (search boxes in other apps, Wi-Fi passwords).
A normal Android app cannot inject key events into another app (`INJECT_EVENTS` is signature-only). The only
path is the accessibility service setting the text of the focused field (`ACTION_SET_TEXT`), and finding that
field needs the service to read the window's structure (`canRetrieveWindowContent`). Today the service reads
nothing, on purpose; turning that on is the owner's decision. The same would bring the arrows to Android 12 and
older. Until then "Type on TV" shows the text on screen, as a notification or as a YouTube search.

**Channels and inputs on TVs without the TV Input Framework**, and the TV's own channel guide: no path.

**Power: off, sleep, wake.**
The protocol lists `power` `sleep` `wakeup` as "never": they need system privileges or HDMI-CEC. The widget
does not send them (they were removed from the session's key list).
TV side needed:
- Sleep: `DevicePolicyManager.lockNow()` through a device admin, or the accessibility service's
  `GLOBAL_ACTION_LOCK_SCREEN` (Android 9+). This blanks the TV but does not put it into real standby.
- Wake: Wake-on-LAN where the TV supports it (Sony and Philips usually do, over Ethernet), sent from the PC. That
  needs the TV's MAC address in `/v1/info`.
- Real standby: HDMI-CEC from a device on the bus, which is outside OmarchyTV.

**ADB key events (any key, Android TV).**
Done as a CLI only: `omarchy-tv adb-key KEY --tv HOST:5555 [--lock]` connects only while Wireless debugging is on
and this PC is authorised, sends one `input keyevent` (also `input`, `guide`, `channel_up`, digits, `power`) and
disconnects; `--lock` closes network ADB afterwards. The widget does not show it: leaving ADB open on a TV is unsafe.

**LG webOS / Samsung Tizen: native keys and apps.** Done for the next version (above). Still missing there: the
channel list and tuning by number (LG `ssap://tv/getChannelList` needs a permission an unsigned manifest may not
get), and power (never).

## AI features the TV decides on its own (by design)

These stay on the TV. The widget shows them but never answers them.
- **Night-shift queue items** (`/v1/shift/queue/{id}`): only the TV's Night shift page approves or denies.
  A PC answer would let an agent on the same PC approve itself.
- **Skill installs**: the widget asks (`POST /v1/skills/{id}/install`). The TV shows the permissions and the owner
  says yes there.
- **A debate's winner**: the widget starts a debate and reads it. The TV picks the winner.
- **Saving or running unsaved scenes**: `POST /v1/scene/save` and `run {steps}` ask the owner on the TV. The widget
  runs saved scenes only.
- **Debate list**: there is no `GET /v1/debate`, only `GET /v1/debate/{id}`, so the widget remembers the debate it
  started. A list endpoint would let it show debates other agents started.

## AIs: what each one does not do yet

The AI tab's "YOUR AIS ON THE TV" card lists what OmarchyTV really supports per AI today. These gaps are in
OmarchyTV itself (the PC library and the TV), not the widget:

| AI | Missing | What it would need |
|---|---|---|
| Gemini, Hermes, Grok Bot | AI credits | a collector in `ai/providers` reading each tool's own usage. None exposes one the code can read: the Gemini CLI shows `/stats` only inside a session, Hermes and Grok Bot keep no usage file with a stable format. The credits chip stays off; nothing is guessed |
| Grok (the CLI or xAI API) | a GrokBot Office bot of its own | "grok" on the TV hires through Grok Bot's webhook; an xAI API bot would need a second tag |
| Ollama, API providers (OpenAI, Anthropic, xAI, OpenAI-compatible) | agent monitor | they run no agent sessions; a session hook would have to exist for them |
| T3 Code | ask, credits | T3 Code is a desktop app over Codex / Claude Code with no CLI to ask and no usage file; its sessions are already in the agent monitor |
| Any other AI (Mistral, Perplexity, Copilot, local llama.cpp, ...) | everything | an assistant provider module and, for the monitor, an agent hook; added in the PC library, then listed by the widget |

## Lights

- **Hue Bridge pairing and the lights-hub choice** (Hue or Home Assistant) live in the TV's private store, on
  purpose, because the Hue key is a secret. The widget changes the Ambilight mode and brightness through
  `/v1/config`, and runs Home Assistant entities through `/v1/ha/*`.
  The hub's status and "Paint now" are done for the next version (above).
- **Ambilight on LG / Samsung**: no route in the bridge.

## CLI-only on purpose

These wrap a terminal command or a secret, so they stay in the terminal:
- `omarchy-link watch -- CMD`, `liftoff -- CMD` and `console`: they need the command and its terminal.
- `x setup`: the X API key is typed once at the CLI, never in a popup. The widget shows `x status`.
- `forget-tv`, `unpair` and `tv restore FILE`: destructive. The widget has the two-step "Forget TV" only.
- `token add` and `tailscale on`: they change who can reach the TV. They stay deliberate CLI steps.
