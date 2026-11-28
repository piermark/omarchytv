# Bar widget: what it cannot do yet

How to use the widget, with screenshots of every tab, is in [GUIDE.md](GUIDE.md).

The Omarchy bar widget (`ui/`, `lib/omarchy_link/bar.py`) only runs what OmarchyTV and its PC tools already
support: the signed link protocol ([PROTOCOL.md](PROTOCOL.md)), the TV App API v2.22 and the `omarchy-link` /
`omarchy-tv` commands. The features below were asked for but have no TV-side path today, so the widget leaves
them out. Each entry says what the TV (launcher, webOS / Tizen app or protocol) would need first.
The widget's part is small in every case: one more whitelisted call in `bar.tv_call` and a button.

## Camera and microphone

**The PC as the TV's webcam and microphone** (video calls, Meet on the TV).
Today the link carries theme, panes, casts (files, links, text, an MPEG-TS screen stream) and events. Nothing on
the TV takes a live camera or microphone feed, and Android TV apps read cameras through the system camera stack
(USB UVC), not through an app.
TV side needed:
- A capability such as `media:camera-in` and a sink endpoint, for example a WebRTC offer/answer on
  `POST /v1/rtc` or MPEG-TS over the existing upload channel.
- A player that exposes the feed to other apps. That needs a virtual camera, which plain Android TV apps cannot
  provide; it is realistic only inside OmarchyTV's own call or Office screens.
- Explicit consent on the TV every session, plus a visible "camera from PC" indicator.

**Voice from the PC's microphone into the TV's `> ask`.**
The TV does its own speech recognition (`SpeechRecognizer`, `RECORD_AUDIO`) and sends the PC text. The PC has no
speech-to-text, so there is no audio path to the TV.
TV side needed (either one):
- A "listen" trigger such as `POST /v1/assistant/listen`, which opens the TV's own microphone prompt from the
  PC. That is small and private, because the audio stays on the TV.
- An audio upload `PUT /v1/assistant/audio` (16 kHz Opus, ≤ 30 s) that the TV transcribes.

## The TV as a whole, not only OmarchyTV

**Typing into any text field on the TV** (search boxes in other apps, Wi-Fi passwords).
The protocol has keys (arrows, OK, Back, media, volume) but no letters. A normal Android app cannot inject key
events into another app (`INJECT_EVENTS` is signature-only).
Widget today: "Type on TV" shows the text on screen (`cast --text`), as a notification, or as a YouTube search.
TV side needed:
- A text action in the OmarchyTV accessibility service: `ACTION_SET_TEXT` on the focused editable node, plus
  `POST /v1/remote/text {text ≤ 500}` and a `key:text` capability. Some apps (WebView, games) will still ignore it.

**Channels: channel up / down, a channel number, the guide of the TV tuner.**
There are no `channel_up` / `channel_down` / digit keys in the protocol, and none can be injected (see above).
Widget today: when the TV lists the tuner app (Sony `com.sony.dtv.tvx`, Google TV, MediaTek and others),
"Apps › The TV itself › Live TV" opens it, and the arrows, OK and Back drive it. The remote's rocker skips
tracks, because next / previous are real media keys.
TV side needed:
- `GET /v1/tv/channels` from the TV Input Framework (`TvContract.Channels`, which needs the
  `READ_TV_LISTINGS` permission).
- `POST /v1/tv/channel {id | number | step: ±1}`. The launcher tunes with `ACTION_VIEW` on
  `TvContract.buildChannelUri(id)`, which the system TV app handles.
- A `tv:channels` capability. With that, the rocker becomes CH+ / CH−.

**The TV's own menus: Settings, Input / source, the quick-settings panel.**
- Arrows, OK and Back work system-wide only through the OmarchyTV remote accessibility service (`back` is a
  global action; the arrows depend on the service version and capabilities).
- There is no `settings`, `input` or `menu` key.
Widget today: "TV settings" and "Inputs" open the TV's own apps when the TV lists them as launchable apps.
TV side needed:
- Keys `settings` (`Settings.ACTION_SETTINGS`), `input` (`TvContract.buildChannelUriForPassthroughInput` /
  `ACTION_VIEW` on the input) and `notifications` (`GLOBAL_ACTION_NOTIFICATIONS` / quick settings).
- `GET /v1/tv/inputs`, from `TvInputManager.getTvInputList()`, to choose an HDMI source by name.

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
`omarchy-tv` uses ADB only to install updates and to close network ADB (`update`, `adb-pair`, `adb-lock`). It has
no `keyevent` path, and leaving network ADB open on a TV is unsafe, so the widget does not add one.
Next step, if wanted: `omarchy-tv adb-key KEYCODE --tv IP:5555` that runs only while the user has Wireless
debugging on, then closes the connection. The widget would show it as "advanced, ADB on" with a warning.

**LG webOS / Samsung Tizen: native keys and apps.**
The bridge (`omarchy-tv webos-serve`) serves the OmarchyTV app on the TV: themes, wallpaper, Televideo, the Guide,
AI LIVE, the night shift, skills, the briefing, debates, notify / page / ask. It has no SSAP (webOS) or SmartThings
/ WebSocket (Tizen) client. That means no native keys, no `launch` of other apps, no inputs and no channels; the
bar shows the bridge, Televideo and the AI features for these TVs.
TV side (and `omarchy-tv`) needed:
- An SSAP client paired once with the TV's own prompt (`ssap://com.webos.service.ime/sendEnterKey`,
  `ssap://system.launcher/launch`, `ssap://tv/channelUp`, the pointer input socket for arrows).
- Tizen: the `samsung.remote.control` WebSocket with its token.
- Bridge routes `POST /v1/remote/key` and `POST /v1/apps/launch` that forward to them, so the widget's remote
  works unchanged.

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
| Gemini, Hermes, Grok Bot | AI credits | a collector in `ai/providers` reading each tool's own usage (none exposes one the code reads today) |
| Grok, Gemini, Hermes, Ollama | a GrokBot Office bot | the Office hires only Claude and ChatGPT bots; another provider tag in `office.py` and on the TV |
| Ollama, API providers (OpenAI, Anthropic, xAI, OpenAI-compatible) | agent monitor | they run no agent sessions; a session hook would have to exist for them |
| T3 Code | ask, credits | an assistant provider and a collector for it |
| DeepSeek, OpenRouter | their own ask entry | today they answer only through the generic OpenAI-compatible provider |
| Any other AI (Mistral, Perplexity, Copilot, local llama.cpp, ...) | everything | an assistant provider module and, for the monitor, an agent hook; added in the PC library, then listed by the widget |

## Lights

- **Hue Bridge pairing and the lights-hub choice** (Hue or Home Assistant) live in the TV's private store, on
  purpose, because the Hue key is a secret. The widget changes the Ambilight mode and brightness through
  `/v1/config`, and runs Home Assistant entities through `/v1/ha/*`.
  Next: a `GET /v1/lights` status (hub, reachable, the lights it paints) and `POST /v1/lights/push` (repaint now,
  the same as the TV's "Push" row), so the widget can say "painted" instead of "the TV repaints with its Home".
- **Ambilight on LG / Samsung**: no route in the bridge.

## CLI-only on purpose

These wrap a terminal command or a secret, so they stay in the terminal:
- `omarchy-link watch -- CMD`, `liftoff -- CMD` and `console`: they need the command and its terminal.
- `x setup`: the X API key is typed once at the CLI, never in a popup. The widget shows `x status`.
- `forget-tv`, `unpair` and `tv restore FILE`: destructive. The widget has the two-step "Forget TV" only.
- `token add` and `tailscale on`: they change who can reach the TV. They stay deliberate CLI steps.
