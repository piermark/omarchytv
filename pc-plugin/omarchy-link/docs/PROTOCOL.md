# Omarchy Link protocol, version 1

The wire contract between an Omarchy PC (plugin `com.omarchytv.link`) and the
OmarchyTV launcher (`com.omarchytv.home`). The PC side and a mock TV
(`mock/mock_tv.py`) implement this document. The TV launcher implements the
**TV** column. `docs/vectors.json` has byte-exact test vectors. The mock does not enforce the rate limits (§3), except `pair/*` with `pair_limit=True`, or the 5-minute pairing window. Everything else it does. MUST, SHOULD and
MAY are used as in RFC 2119.

## 1. Roles and why the TV is the server

| | TV (launcher) | PC (Omarchy) |
|---|---|---|
| Role | HTTP + WebSocket **server**, TCP **47800** | client |
| Advertises | mDNS `_omarchytv._tcp` | nothing, opens no port (except an UNENCRYPTED, temporary, TV-only one that exists only if the PC user turned on `--serve` / `"castServe": true`, for big files, `cast --screen` and `console`; off by default, §6 Cast) |
| Shows | IP + 6-digit code (logo menu → *Connect Omarchy Linux*) | asks for the code |
| Holds | paired PCs + tokens (internal storage) | token (`~/.local/state/omarchy-link/pairing.json`, 0600) |

The TV is the server because:

1. **Omarchy's firewall denies incoming traffic by default** (`ufw default deny
   incoming`, `install/config/firewall.sh`). A PC-side server would force every
   user to open a port. As a client the PC needs no firewall change.
2. The TV is the fixed, always-on device that shows the code and its IP, so the
   user types where they already have a keyboard: on the PC.
3. Laptops sleep and roam. The PC reconnects when it comes back, and the TV never
   has to chase a PC.
4. One TV can serve several PCs (up to 8 paired).

This supersedes the "PC runs the daemon" sketch in `launcher/PLUGINS.md`.

## 2. Discovery

The TV registers through `NsdManager` while the launcher process is alive:

- type `_omarchytv._tcp`, port `47800` (from `MainActivity.LINK_PORT`), instance name = the TV's friendly name
- TXT: `v=1` (protocol), `id=<tvId>` (32 hex chars, random at first start, never changes),
  `name=<friendly name>`, `pair=1` while the pairing screen is open, otherwise `pair=0`

Nothing else goes in TXT: no model, no serial, no paired-PC data.

The PC sends a PTR query from an ephemeral port (legacy unicast, RFC 6762 §6.7).
Android's mDNS responder and Avahi answer it. **Manual fallback:** the user types
the IP shown on the TV, and the PC calls `GET /v1/info`.

When a paired TV's DHCP address changes, the PC finds it again by `id` over
mDNS and updates its stored address. The token stays valid.

## 3. Transport and limits

- HTTP/1.1 and RFC 6455 WebSocket on the same port. JSON is UTF-8. No TLS in v1
  (see §9). Every message is MACed, and since 2.23.1 every authenticated body is also encrypted
  with AES-256-GCM (§5.1).
- The TV MUST accept connections only from its own subnet (check the peer
  address against the active network's `LinkProperties` prefix). Loopback is
  only for the mock. Anything else gets `403 {"error":"not_lan"}`, then the
  connection closes. The TV SHOULD bind to the LAN address, not every interface.
- Size caps: JSON bodies 64 KiB, wallpaper 8 MiB, cast uploads `castUploadMax` (Status; 64 MiB
  suggested, 256 MiB at most; `castUploadMax` bounds the request body, i.e. the file plus 16 bytes per 64 KiB chunk), WebSocket messages 1 MiB.
- The PC bounds its own uploads too (2.23.2, plugin refreshed): it `stat()`s the file before reading a byte and sends at most
  `min(64 MiB, what castUploadMax allows)`; only one encrypted upload runs at a time per process (another request
  is declined at once as `busy`, never queued or buffered); the file is encrypted from disk in 64 KiB chunks, so
  memory stays at one chunk whatever the size; and the TV can have at most four `media_play` requests in flight.
  Larger requests get `413`.
- Rate limits per peer IP: `pair/*` 1 request per 2 s. Authenticated requests
  20/s. `PUT /v1/wallpaper` 1 per 10 s. `PUT /v1/widgets`, `PUT /v1/ai` and
  `PUT /v1/ai/providers` 1 per 5 s each. `POST /v1/cast` 1 per s, `PUT /v1/cast/file` 1 per 5 s. WebSocket `ask` 1 per 3 s (TV side, also enforced by the PC).
  Over the limit gets `429` with `Retry-After`.
- Every response carries `X-OTV-Time: <unix seconds>` and `Cache-Control: no-store`.
- Errors are `{"error": "<code>", "message": "<human text>"}`.

## 4. Pairing (SPAKE2, no secret on the wire)

The 6-digit code never leaves the screen, and the token is never transmitted.
Both sides derive the token with SPAKE2 (RFC 9382 construction) over the
**RFC 3526 2048-bit MODP group** (group 14: `p` safe prime, `q=(p-1)/2`,
`g=2`). This group needs only `BigInteger.modPow` on Android 8 and Python's
`pow`, with no elliptic-curve library.

A passive sniffer learns nothing. An active attacker gets **one guess of the
code per attempt**, and the TV allows 5 failed attempts per code.

### Constants

```
M = H2G("OmarchyTV-Link SPAKE2 M v1")   N = H2G("OmarchyTV-Link SPAKE2 N v1")
H2G(label) = ( int_be( SHA256(label||0x00) || SHA256(label||0x01) || … || SHA256(label||0x08) ) mod p )^2 mod p
w = int_be( SHA256("OTV1 spake2 w" || 0x00 || code_ascii) ) mod q        (code = exactly 6 digits)
```

Group elements are sent as **256-byte big-endian**, base64url without padding (`b64u`).
On receipt, an element `X` MUST satisfy `1 < X < p-1` and `X^q mod p == 1`.
Otherwise answer `400`.

### Flow

```
PC                                                     TV (pairing screen open)
x ←R [1,q-1];  T = g^x · M^w
POST /v1/pair/start {protocol:1, pcId, pcName, t:b64u(T)}  ──►
                                                       check T; y ←R [1,q-1]; S = g^y · N^w
                                                       K = (T · M^(q-w))^y
                                 ◄── 200 {pairingId, tvId, tvName, s:b64u(S), expiresIn:60}
check S; K = (S · N^(q-w))^x
POST /v1/pair/confirm {pairingId, confirm:b64u(cPC)} ──►
                                                       cPC ok? store PC, rotate code
                                 ◄── 200 {confirm:b64u(cTV), tvId}  | 401 {error:"bad_code", attemptsLeft}
check cTV (else: "not the real TV")
```

`pcId` is 8–64 alphanumeric characters, random per PC install. `pcName` is at most 40 characters (the hostname).

### Key schedule

```
TT   = LP("pc:"+pcId) || LP("tv:"+tvId) || LP(T) || LP(S) || LP(K) || LP(w)   LP(x) = uint64_le(len(x)) || x
                                                                           T,S,K,w as 256-byte BE
h    = SHA256(TT);   Ke = h[0:16];   Ka = h[16:32]
cPC  = HMAC(HMAC(Ka, "OTV1 confirm pc"), h)
cTV  = HMAC(HMAC(Ka, "OTV1 confirm tv"), h)
token = HKDF-SHA256(ikm=Ke, salt=h, info="OTV1 token", L=32)
```

### TV rules

- `pair/*` answers **only while the Connect Omarchy Linux page is visible**
  (and at most 5 minutes after it opened). Otherwise it returns
  `403 {"error":"pairing_closed"}`.
- One pending pairing at a time. It expires after 60 s, and a new `start` replaces it.
- After 5 wrong confirmations, generate a new code and show it. After a success,
  also generate a new code: **a code pairs one PC**.
- Compare MACs in constant time (`MessageDigest.isEqual`).
- Store `{pcId → name, token, pairedAt, lastSeen, lastAddress}` in **internal
  storage** (`getFilesDir()` or `MODE_PRIVATE` SharedPreferences). The
  public `omarchytv.json` only gets `link.pcs: [{name, address, lastSeen}]`.

## 5. Authenticated requests

Every request except `GET /v1/info` and `POST /v1/pair/*` MUST carry:

```
Authorization: OTV1 pc=<pcId>, ts=<unix seconds>, nonce=<b64u 16 random bytes>, sig=<b64u HMAC>
sig = HMAC-SHA256(token, "OTV1\n" + METHOD + "\n" + target + "\n" + ts + "\n" + nonce + "\n" + hex(SHA256(body)))
```

`target` is the request target exactly as sent (path and query). The body is the
raw body bytes (empty for GET).

The TV:
1. Looks up `pc`. If unknown, `401 unauthorized`.
2. `|now − ts| ≤ 120 s`. If not, `401 clock_skew`. The PC then retries once with
   its offset taken from `X-OTV-Time`.
3. Checks `sig` in constant time. If wrong, `401 unauthorized`.
4. Rejects a `(pc, nonce)` seen in the last 240 s with `401 replay`.

**Every response to an authenticated request is signed**, errors included
(except the four 401s above):

```
X-OTV-Sig: b64u(HMAC-SHA256(token, "OTV1-R\n" + nonce + "\n" + status + "\n" + hex(SHA256(responseBody))))
```

The PC rejects unsigned or badly signed answers, so a spoofed TV cannot report
fake status or swallow commands.

### 5.1 Encryption (mandatory for the PC since 2.23.1)

The PC never sends or accepts a plaintext body on an authenticated request. There is no switch and no fallback:
without `python-cryptography` it refuses to pair or talk (`crypto_missing`), and a TV that cannot decrypt gets
nothing (`enc_required`). `GET /v1/info` and the pairing messages carry no token or secret and stay as they are.
`enc_key = HKDF-SHA256(token, salt = "OTV1 enc salt", info = "OTV1 enc", 32)`.

| What | Header | Format | AAD |
|---|---|---|---|
| JSON and small bodies (requests), and every non-empty answer | `X-OTV-Enc: A256GCM` | `iv(12) \|\| ciphertext \|\| tag(16)` | request `"OTV1-E\n" + nonce`, answer `"OTV1-E-R\n" + nonce` |
| `PUT /v1/cast/file`, `PUT /v1/themes/<name>` (streamed to disk on the TV) | `X-OTV-Enc: A256GCM-STREAM` | 64 KiB chunks, see below | per chunk |
| WebSocket text frames (§7) | `X-OTV-Enc: A256GCM` on the upgrade, echoed by the TV | `"e1 " + b64u(iv \|\| ct \|\| tag)` | `"OTV1-WS-E\n" + "pc" or "tv"` |

The HMAC (§5) signs the bytes on the wire, i.e. the ciphertext, so the TV authenticates a request before it
decrypts anything.

**Streamed uploads.** Key: `HKDF-SHA256(token, "OTV1 enc salt", "OTV1 enc stream\n" + nonce, 32)` (one key per request).
The plaintext of length `L` is cut into `n = max(1, ceil(L / 65536))` chunks of 64 KiB (the last one shorter).
Chunk `i` is sent as `AES-GCM(key, iv = i as 12 bytes big-endian, chunk, aad = "OTV1-ES\n" + i + "\n" + ("last" if i = n-1 else "more"))`,
so the body is `L + 16·n` bytes and `Content-Length` is exactly that. The signature's body hash is `SHA-256` of the
ciphertext body. The TV streams to disk (memory: one chunk), authenticates and decrypts each chunk as it arrives,
and deletes the file if any chunk fails, if the last chunk is not flagged `last`, or if the length does not fit.
The counter IV and the `last` flag stop truncation, reordering and splicing.

**Capabilities (`GET /v1/status`).** `enc-a256gcm` (bodies), `enc-a256gcm-stream` (streamed uploads), `enc-ws`
(events). A launcher older than 2.23.1 lacks the last two: the PC refuses to upload files and to open the event
socket on it, rather than send them in the clear. A launcher older than 2.13 lacks all three: the PC refuses every
call. Update the launcher.

**Launcher side.** The launcher still accepts an unencrypted body from a *signed* client that sends no
`X-OTV-Enc` header (the Android phone companion's wallpaper/banner/theme uploads and third-party clients). That is
a launcher policy, not something the plugin does, and it never answers an unencrypted request with an encrypted
body. The plugin never sends such a request.

## 6. Endpoints

| Method & path | Auth | Body → Response |
|---|---|---|
| `GET /v1/info` | none | → `{service:"omarchytv-link", protocol:1, tvId, name, pairingOpen}`. Nothing else. |
| `GET /v1/theme` | none, LAN only (v2.21) | → the current theme for other apps (§6, Theme for apps). `403 theme_sharing_off` when turned off. |
| `GET /v1/theme/wallpaper` | none, LAN only (v2.21) | → the current wallpaper image (`image/jpeg`, `png` or `webp`) / `404 no_wallpaper` |
| `POST /v1/pair/start` | none, pairing window | §4 |
| `POST /v1/pair/confirm` | none, pairing window | §4 |
| `GET /v1/status` | ✓ | → Status (below) |
| `GET /v1/apps` | ✓ | → `{apps:[{package,label,dock:bool}]}` launcher order, hidden apps excluded |
| `POST /v1/apps/launch` | ✓ | `{package}` → `{ok:true}` / `404 no_such_app`. Only packages with a leanback launcher intent. |
| `POST /v1/remote/key` | ✓ | `{key}` → `{ok:true}` / `400 bad_key` / `409 {error:"capability_missing"}` |
| `PUT /v1/theme` | ✓ | Theme → `{ok:true}` / `409 unknown_wallpaper` |
| `GET /v1/wallpaper` | ✓ | → `{sha256: <hex of current pushed JPEG> \| null}` |
| `PUT /v1/wallpaper` | ✓ | `Content-Type: image/jpeg`, ≤ 8 MiB, ≤ 3840x2160 → `{sha256}` / `415 not_jpeg` |
| `PUT /v1/widgets` | ✓ | Widgets → `{ok:true}` |
| `PUT /v1/ai` | ✓ | AI credits → `{ok:true}` |
| `PUT /v1/ai/providers` | ✓ | Assistant providers → `{ok:true}` (§6, Assistant) |
| `PUT /v1/agents` | ✓ | Agent activity snapshot → `{ok:true}` (§6, Agents) |
| `GET /v1/agents` | ✓ | → the last stored snapshot `{agents:[…], at}` |
| `POST /v1/cast` | ✓ | Cast → `{id, state:"opening", app}` (§6, Cast) |
| `PUT /v1/cast/file` | ✓ | raw bytes, `Content-Type` = media type, ≤ `castUploadMax` → `{file:<sha256 hex>, size}` |
| `POST /v1/cast/control` | ✓ | `{action:"play"\|"pause"\|"stop"\|"seek", id?, position?}` → `{ok:true}` |
| `POST /v1/notify` | ✓ (v2.21) | `{text, from?}` → `{ok:true, shown:true}` / `403 notify_off` (agent alerts off on the TV) / `400 bad_notify`. One line, 200 chars; 3 per 10 s. |
| `POST /v1/mcp` | ✓ or `Bearer <pc token>` | MCP JSON-RPC 2.0: `tv_status`, `tv_get_theme`, `tv_notify`, themes, keys, apps… (docs/INTEGRATIONS.md) |
| `GET/POST /v1/tokens`, `PUT/DELETE /v1/tokens/<id>` | ✓ (v2.21) | app tokens: list / `{name, scope, maxLevel?, minLevel?, expireDays?}` → `{id, token, name, scope, maxLevel, minLevel, expireDays}` (token shown once) / `PUT {maxLevel?, minLevel?}` (2.22; `minLevel` is the app's own floor, lower notifications are dropped with `filtered`) / revoke. `maxLevel` (info, warn, alert; default alert): a notification above it is lowered to it, without the voice, and the answer carries `capped`. `expireDays` (2.22; default 90, 0 = never, at most 3650): a token unused that long is dropped by the TV |
| `GET /v1/state`, `GET /v1/stream`, `POST /v1/ask`, `GET /v1/ask/<id>`, `POST`/`DELETE /v1/page`, `GET /v1/diagnostics` | ✓ or app token (v2.21) | §6, App API |
| `POST /v1/unpair` | ✓ | `{}` → `{ok:true}`. The TV deletes this PC. |
| `GET /v1/events` | ✓ (on the upgrade) | WebSocket, §7 |

Anything else returns `404` (signed).

### Status

```json
{ "tvId": "…", "name": "Sony KD-55XE9005", "protocol": 1, "launcherVersion": "2.1",
  "foreground": {"package": "com.netflix.ninja", "label": "Netflix", "source": "usage-stats"},
  "homeVisible": false, "screensaver": false, "screenOn": true, "time": 1790000000,
  "capabilities": ["theme","wallpaper","widgets","ai","ai-ask","apps","launch","events",
                   "key:home","key:play_pause","key:next","key:previous","key:volume_up","key:volume_down","key:mute","key:back"] }
```

- `foreground`: from `UsageStatsManager` when the user granted Usage access
  (`source:"usage-stats"`). Otherwise it is the last app the launcher itself
  opened, or the launcher while resumed (`source:"launcher"`). `null` when unknown.
- `screensaver`: `Intent.ACTION_DREAMING_STARTED` / `STOPPED` (registered at
  runtime), or `OmarchyDream` start/stop.
- `capabilities` lists only what works right now. The PC greys out the rest.
- `foreground.source` (2.23.3): `launcher`, `cast` (OmarchyTV's own cast player in front) or `usage-stats`.

**New Year and Wrapped (v2.24).** `POST /v1/newyear {"inMs": 0-3600000, "midnight"?: true}` opens the TV's
countdown, midnight in `inMs`. The PC sends it at 23:59:00 by its own clock with `midnight: true` when `newYear` is on;
the TV uses it only if it matches its own local midnight within 2 minutes (a PC in another time zone does not move the
TV's New Year), else its own midnight. Without `midnight` it is a test (`omarchy-link newyear test`) → `{ok}` /
`409 capability_missing`.
`GET /v1/wrapped` → the year's summary, computed on the TV: `{year, usage, apps: [{label, hours}], appHours,
homeHours, recording, since, pulseHours?, saverHours?, theme?: {name, days}, themes?, casts?, radio?, questions?}`
(only the parts with data). `POST /v1/wrapped/show` opens the slides. Settings: `newYear`, `wrapped`
(the TV's own counters, off by default) and `screensaver.pulseScene` in `/v1/settings`.

**WireGuard networks (v2.24).** `GET /v1/link/wireguard` → `{ok, enabled, nets, offline}`. `PUT /v1/link/wireguard
{"nets": ["10.6.0.0/24"]}` (paired PC only) stores up to 4 private networks (RFC 1918 IPv4 /16-/32, ULA IPv6 /48-/128,
never the Tailscale ranges; `[]` clears) → the same answer, or `400 bad_net` / `bad_nets`. Link accepts peers from
them only while `link.wireguard` is on, a switch only the TV owner flips (Settings › Connect Omarchy Linux). The TV's
offline mode (`offline` in omarchytv.json, also only on the TV) is reported here and in `/v1/diagnostics` settings.

### Remote keys

| key | Android implementation | capability |
|---|---|---|
| `home` | `startActivity` of the launcher (`FLAG_ACTIVITY_NEW_TASK \| CLEAR_TOP`) | always |
| `play_pause` `play` `pause` `stop` `next` `previous` `rewind` `fast_forward` | `AudioManager.dispatchMediaKeyEvent` (down+up) | always |
| `volume_up` `volume_down` `mute` | `AudioManager.adjustSuggestedStreamVolume(ADJUST_RAISE/LOWER/TOGGLE_MUTE, USE_DEFAULT_STREAM_TYPE, FLAG_SHOW_UI)` | always |
| `back` | `AccessibilityService.performGlobalAction(GLOBAL_ACTION_BACK)`. Needs the user to enable an "OmarchyTV remote" accessibility service. | only while enabled |
| `up` `down` `left` `right` `select` | the same service, `GLOBAL_ACTION_DPAD_UP/DOWN/LEFT/RIGHT/CENTER` (API 33). Older Android TVs have no D-pad global action and answer 409. | only while enabled, Android 13+ |
| `notifications` | the same service, `GLOBAL_ACTION_NOTIFICATIONS` (the quick settings panel) | only while enabled |
| `settings` | `startActivity(Settings.ACTION_SETTINGS)`: the TV's own settings | always |
| `sleep_lock` | the same service, `GLOBAL_ACTION_LOCK_SCREEN` (API 28): blanks the TV. It is not standby: the TV stays on and wakes with any key | only while enabled, Android 9+ |
| `power` `sleep` `wakeup` | never: real standby needs system privileges or HDMI-CEC; waking from the PC would need the TV's MAC, which Android hides from apps (Android 11+) | never |

A normal app cannot inject key events into other apps (`INJECT_EVENTS` is
signature-only), so this is the exact set the launcher can honour.

### The TV's own lights, microphone, channels and inputs (v2.23)

Signed like every route; each answers `409 capability_missing` when the TV cannot do it right now.

| Route | Body / answer | Capability |
|---|---|---|
| `GET /v1/lights` | `{hub: "hue" \| "homeassistant", configured, mode, brightness, status}`; no addresses, tokens or keys | `lights` |
| `POST /v1/lights/push` | the TV's "Push" row: the lights wear the theme now (409 when Ambilight is off) | `lights` |
| `POST /v1/assistant/listen` | opens the TV's own voice prompt; the audio stays on the TV and the words arrive as the usual `ask` event | `assistant:listen` |
| `GET /v1/tv/channels` | `{channels: [{id, number, name, input}]}`, ≤ 500, browsable only (TvContract, `READ_TV_LISTINGS` allowed by the owner) | `tv:channels` |
| `POST /v1/tv/channel` | exactly one of `{id}`, `{number: "5" \| "5-1"}`, `{step: 1 \| -1}`; tunes with `ACTION_VIEW` on the channel URI. 404 unknown, 409 for a step with no channel tuned by OmarchyTV yet | `tv:channels` |
| `GET /v1/tv/inputs` | `{inputs: [{id, label, type: hdmi \| tuner \| composite \| …, passthrough}]}` (TvInputManager) | `tv:inputs` |
| `POST /v1/tv/input` | `{id}`: passthrough inputs only (`buildChannelUriForPassthroughInput`); 404 unknown, 409 not switchable | `tv:inputs` |

### Camera from the PC (v2.23)

Capability `media:camera-in` (Android 8+ with a WebView). One call at a time; the TV only receives.

| Route | Body / answer |
|---|---|
| `POST /v1/rtc` | `{sdp}`: a WebRTC offer, plain SDP ≤ 48 KiB, all ICE candidates in it (no trickle). Answers `{id, state: "consent"}` and opens the call screen, which asks the owner. 409 without WebRTC |
| `GET /v1/rtc` | `{id, state: consent \| answered \| declined \| ended, answer?, reason?}`; an ask left two minutes is `declined` |
| `POST /v1/rtc/hangup` | ends the call; leaving the call screen (Back, Home) ends it too |

`omarchy-link camera` serves the capture page on `127.0.0.1` behind a random path (Host checked), opens it in the
browser and relays these three calls. Media goes browser to TV on the LAN, never through omarchy-link, never
recorded. While the call runs the TV shows a red "camera and mic from the PC" badge.

### The LG / Samsung bridge does not serve media unless the PC user allows it (2.23.2)

`GET /v1/media/list`, `/v1/media/f/…` and `/v1/media/s/…` answer `403 {"error":"plaintext_off","message"}` unless
`"castServe": true` is set in omarchy-link's `config.json`. The bridge is plain HTTP and webOS/Tizen cannot do the
encrypted upload, so these bytes would be readable on the LAN. A signed URL issued while the switch was on stops
working when it is turned off. Nothing the TV sends can turn it on.

### The LG / Samsung TV's own remote, on the bridge (v2.23)

`omarchy-tv webos-serve` (port 8765), the agents' key (`X-Omarchy-Agent`), LAN peers only. The bridge talks to the
TV paired with `omarchy-tv native pair --lg HOST | --samsung HOST`: LG SSAP on wss :3001 (ws :3000) with an
unsigned PROMPT manifest, Samsung's `samsung.remote.control` channel on wss :8002. The TV's certificate is
pinned at pairing (SHA-256); the client key or token and the pin stay in `~/.config/omarchy-tv/native-remote.json`
(0600) and are never answered.

| Route | Body / answer |
|---|---|
| `GET /v1/native` | `{paired, kind: lg \| samsung, host, capabilities}` |
| `POST /v1/native/pair` | `{kind, host}`: the TV shows its allow prompt (up to a minute) |
| `POST /v1/native/forget` | drops the pairing |
| `POST /v1/native/key` | `{key}`: home back up down left right select play pause stop next previous rewind fast_forward volume_up volume_down mute settings input info channel_up channel_down 0-9. Never power |
| `POST /v1/native/launch` | `{id}`: an app id from `GET /v1/native/apps` (`{apps: [{id, label}]}`) |
| `POST /v1/native/channel` | `{step: 1 \| -1}` |
| `POST /v1/native/text` | `{text ≤ 500, enter}`: into the focused text field (LG `insertText`, Samsung `SendInputString`) |

400 bad input, 409 not paired or refused by the TV (an LG TV may refuse a permission of the unsigned manifest),
502 the TV did not answer.

### Theme (`PUT /v1/theme`)

```json
{ "name": "tokyo-night", "mode": "dark", "accent": "#7aa2f7", "accent2": "#bb9af7",
  "colors": { "background": "#1a1b26", "foreground": "#a9b1d6", "…": "24 keys, #rrggbb" },
  "wallpaper": { "sha256": "e3b1…" } }
```

Colours are Omarchy's `colors.toml`, resolved like `omarchy-theme-color --all`.
`accent` = `accent`, and `accent2` = `bright_magenta`, falling back to `magenta`
(Tokyo Night gives exactly the launcher defaults `#7aa2f7` / `#bb9af7`).
The PC sends `PUT /v1/wallpaper` first and skips it when `GET /v1/wallpaper`
already reports the same sha256. When `wallpaper.sha256` is not the
last stored JPEG, the TV returns `409 unknown_wallpaper`.

The TV then performs one `LauncherConfig.update()`:

```json
"theme": { "name": "tokyo-night", "mode": "dark", "accent": "#7aa2f7", "accent2": "#bb9af7",
           "colors": { … }, "source": "omarchy-link" },
"wallpaper": "/sdcard/Android/data/com.omarchytv.home/files/link/wallpaper-e3b1249fb5d4.jpg"
```

**Optional `prompt`** (launcher ≥ 2.7.1): `"prompt": {"user": "user", "host": "omarchy"}`.
- Both parts are optional. Each is lowercase `[a-z0-9._-]`, at most 16 characters.
- The TV sanitises each part and merges the non-empty ones into top-level `"prompt"` in `omarchytv.json`, which drives the home prompt `user@omarchy:~$`.
- The PC sends it only when `config.json` has `"prompt"` (`omarchy-link prompt set <user> [host]`). Otherwise the key is absent and the TV keeps what it has.

(keep only the newest `link/wallpaper-*.jpg`). The launcher already reloads on
mtime change, and today it reads `theme.accent/accent2` and an absolute
`wallpaper` path. `colors` and `mode` are for later use (bar, tiles, screensaver
palette).

**Event `theme_set`** (TV → PC, `{"name": "gruvbox"}`): reverse theme sync. The user picked a theme on the TV
with "Also change the PC theme" on (`themeToPc` in `omarchytv.json`, default off). The PC runs
`omarchy-theme-set <name>` only when `config.json` `themeFromTv` is not `false` (default on) and the name is a theme
`omarchy-theme-set` can apply: a directory in `~/.config/omarchy/themes` or in the stock themes (`$OMARCHY_PATH/themes`).
A display name is folded the same way (`Tokyo Night` becomes `tokyo-night`). The slug is `[a-z0-9][a-z0-9._-]{0,63}`.
No shell; at most one switch every 2 s; the
same theme as the current one does nothing. The normal PC → TV sync then pushes the new palette, so both match. A
theme the PC doesn't have changes only the TV (logged on the PC). LG/Samsung use the bridge instead:
`POST /v1/theme/set` on `omarchy-tv webos-serve`, header `X-Omarchy-Token`, body `{"name"}` →
`{"result": "ok"|"same"}` 200, `"unknown"` 404, `"busy"` 429, 403 when `themeFromTv` is off, 503 without omarchy-link.

### Theme for apps (`GET /v1/theme`, v2.21)

One canonical theme for every app on the network: a WebView dashboard, a Home Assistant panel, an agent page.
Read-only, no pairing, no token. The TV answers it on the Link port (47800), and the LG/Samsung bridge
(`omarchy-tv webos-serve`, port 8765) answers the same paths from the live Omarchy theme on the PC.

```json
{
  "schema": "omarchytv-theme/1",
  "name": "tokyo-night",
  "mode": "dark",
  "source": "omarchy-pc",
  "background": "#1a1b26",
  "foreground": "#a9b1d6",
  "accent": "#7aa2f7",
  "accent2": "#bb9af7",
  "colors": { "background": "#1a1b26", "foreground": "#a9b1d6", "color0": "#32344a", "...": "every colors.toml key" },
  "wallpaper": { "url": "/v1/theme/wallpaper", "type": "image/webp", "sha256": "<hex>", "bytes": 812345 }
}
```

- `source`: `omarchy-pc` when the PC pushed the theme (Omarchy Link or the bridge), `tv` when it was picked on the TV.
- `colors`: the theme's `colors.toml` (`#rrggbb`, and `rgba(rrggbbaa)` for keys such as borders). On the TV, keys the
  theme lacks are filled with what the TV draws (Tokyo Night). `wallpaper` is `null` for a procedural or fractal
  background.
- Caching: `ETag` on both paths, `Cache-Control: no-cache`. Send `If-None-Match` and get `304` with no body
  until the theme or the wallpaper changes. Poll every 10–30 s; the TV allows 10 requests per 10 s per address
  (`429` above that).
- CORS: `Access-Control-Allow-Origin: *`, `HEAD` and `OPTIONS` preflight, `Access-Control-Allow-Private-Network`,
  so a page served from another box can `fetch()` it.
- LAN only, like every Link route: a peer outside the TV's subnet gets `403 not_lan`. Nothing here can change the
  TV; `PUT /v1/theme` still needs a paired, signed PC.
- Off switch: Settings > Connect Omarchy Linux > "Share theme with apps on the network", or `"link": {"shareTheme": false}`
  in `omarchytv.json` → `403 theme_sharing_off`.

```sh
curl -s http://<tv>:47800/v1/theme | jq '{background, foreground, accent}'
curl -s -o wall.webp http://<tv>:47800/v1/theme/wallpaper
etag=$(curl -sI http://<tv>:47800/v1/theme | awk -F': ' 'tolower($1)=="etag"{print $2}' | tr -d '\r')
curl -s -o /dev/null -w '%{http_code}\n' -H "If-None-Match: $etag" http://<tv>:47800/v1/theme   # 304
```

### App API (v2.21): app tokens, state, stream, questions, pages

For dashboards, agent pages and agents that are not the paired PC. Same port, same LAN/tailnet rule (`403 not_lan`).

**App tokens.** Made by a paired PC (`POST /v1/tokens {name, scope}`), shown once (`otva_` + 32 base64url chars), kept
on the TV as SHA-256 only (`link-apps.json` in internal storage, never `omarchytv.json`). At most 16. Scopes:
`read` < `notify` < `control`. Sent as `Authorization: Bearer otva_…`; on `GET /v1/state` and `GET /v1/stream` also as
`?token=` (a browser `EventSource` cannot send headers). App routes answer CORS (`*`, preflight without a token) and
allow 30 requests per 10 s per token. A paired PC can do everything an app can, signed as usual. Unknown or revoked:
`401 unauthorized`; outside the scope: `403 scope`.

| Route | Scope | Body → response |
|---|---|---|
| `GET /v1/state` | read | `{screen: "home"\|"app"\|"screensaver"\|"off"\|"unknown", app: {package, label}\|null, theme, nowPlaying: {title, artist, source}\|null, launcherVersion, time}` |
| `GET /v1/stream` | read | `text/event-stream`: `state` (on change, checked every 2 s), `theme` (every 5 s), `notify`, `ask_answer` (the asker's only), `: ping` every 20 s. At most 4 streams; each ends after 1 h. |
| `POST /v1/notify` | notify | `{text \| body, title?, level?: info\|warn\|alert, speak?: bool, from?}` → `{ok, shown, deferred, filtered?}`. *info* waits while an app is on screen (shown when Home comes back); `filtered` (2.22): below the level picked on the TV, dropped; an app's message carries the app's name as `from` |
| `POST /v1/ask` | notify | `{question, choices?[≤4, ≤24 chars], timeout?: 10-300 (120), from?, speak?, say?[≤300], detail?[≤2000, 40 lines], risk?[≤60]}` (2.22: `speak` reads `say`, or the question, aloud; `detail` is shown in full under the question, scrollable; `risk` frames it red with the reason and the TV drops every answer that approves, Allow / Yes / OK / Approve…) → `{id, state: "pending", choices, expires}` / `403 ask_off` (agent alerts off) / `429 busy` (4 waiting) |
| `GET /v1/ask/<id>?wait=0-25` | notify | `{id, state: "pending"\|"answered"\|"expired", answer}`; waits up to `wait` s for the answer. Only the asker (or a PC). |
| `POST /v1/page` | control | `{url}` or `{urls: [≤4]}`: `http://` to literal LAN / tailnet addresses, tiled when several → `{ok, url, urls}` / `400 not_lan_url`. `DELETE` closes. |
| `GET /v1/pages` | read | `{pages: [{id, name, url, icon, badge, by, updated}]}`: the agent pages shown as Home tiles (`omarchytv.json` `agentPages`) |
| `PUT /v1/pages/<id>` | control | `{name ≤32, url, icon?, badge?}`: publish or update a tile; `id` is `[a-z0-9-]{1,40}`; at most 16 (`409 too_many_pages`) |
| `POST /v1/pages/<id>/badge` | notify | `{badge: 0-999}` |
| `POST /v1/pages/<id>/show`, `DELETE /v1/pages/<id>` | control | open it full screen / remove the tile |
| `GET /v1/radio`, `POST /v1/radio` | read / control | `{action: play\|pause\|next\|previous\|stop}` → `{playing, title, artist, sleepMinutes}` |
| `POST /v1/open` | control | `{target: home\|radiomarchy\|cinemarchy\|arcade\|office}` |
| `GET /v1/diagnostics` | control | `{launcherVersion, device, network, settings, screen, link, log[]}`; no tokens, keys or paths |
| `POST /v1/mcp` | any | MCP; `tools/list` and `tools/call` limited to the token's scope |
| `GET /v1/sdk/omarchytv.js` | none | the JavaScript SDK (docs/INTEGRATIONS.md) |

The answer to a question is also sent to the PCs as the event `ask_answer {id, answer}`.

Paired PC only: `GET /v1/config` → `{config}` (the TV's `omarchytv.json`) and `PUT /v1/config {config}` (restore; the
TV keeps its own `link` object: pairings and panes). Apps never read or write it (`401`).

**LG / Samsung (the bridge).** `omarchy-tv webos-serve` answers `POST /v1/notify`, `POST /v1/page` (`{url}` or
`{close: true}`; one page), `POST /v1/ask`, `GET /v1/ask/<id>?wait=` with the same bodies, and the TV app reads
`GET /v1/inbox?since=<seq>` → `{seq, notes[], page, asks[]}` and answers `POST /v1/ask/<id> {answer}`. All with the
ask code (`X-Omarchy-Token`), memory only.

### Power together and liftoff (v2.14)

**Event `pc_wol`** (PC → TV, `{"mac": "aa:bb:cc:dd:ee:ff", "broadcast": "192.168.1.255"}`), sent after each connect
while `powerFromTv` is not `false`: the MAC and subnet broadcast of the interface the PC uses to reach the TV. The TV
keeps them in `omarchytv.json` `link.pcWol` (rewritten only when they change).

**Event `tv_power`** (TV → PC, `{"state": "standby"|"on"}`), only while the TV setting "TV and PC power together"
(`pcPower`, default off) is on. On screen off the TV sends `standby`; the PC suspends after `powerGraceS` (default 60 s,
10…3600) with `systemctl suspend` (`pmset sleepnow` on macOS), unless `powerFromTv` is `false`, a liftoff is running, or
`on` arrives first. On screen on (and when the launcher starts) the TV sends a Wake-on-LAN magic packet to that MAC
(255.255.255.255 and the subnet broadcast, UDP 9 and 7, three times) and `on`. Waking needs Wake-on-LAN enabled on the
PC (BIOS + `ethtool -s <dev> wol g`); most PCs only wake over Ethernet. LG uses the bridge (`POST /v1/power`, same
body, needs "TV control" approved so the app can tell a real power-off from another app in front); LG/Samsung web
apps cannot send Wake-on-LAN.

**Event `liftoff`** (PC → TV): a build run with `omarchy-link liftoff -- <command>` or an update via the PC.
`{"id", "kind": "build"|"update", "name", "state": "running"|"ok"|"failed", "stage", "elapsedS", "expectedS"?,
"pct"?, "code"?, "tail": [last lines, failures only]}`. Sent on every change and every 5 s while it runs; a finished
one stays available for 90 s. `expectedS` is the last duration of the same name (T-minus countdown; T-plus without
it). The TV clips every field and draws it over Home; LG/Samsung read the same object from `GET /v1/status`
`"liftoff"`. Nothing is sent unless `liftoffToTv` is not `false`.

### Living screensaver (v2.14)

**Event `living_prefs`** (TV → PC, `{"notes": bool, "github": bool, "x": "off"|"notify"|"api"}`): what the TV's
Living screensaver wants, sent on connect and on every change (all off while the Living screensaver is off).

**Event `living`** (PC → TV, on every change while something is wanted): `{"github": [{repo, what, who, text, at}] (≤6),
"notes": [{app, title, body, at}] (≤12), "x": [{kind: mention|notify, user, text, at}] (≤8), "xMode", "xError"?}`.
- `notes`: every desktop notification (D-Bus `org.freedesktop.Notifications.Notify`, read with `dbus-monitor`), only
  while the TV asked; kept in memory, never written to disk.
- `x` with `notify`: browser notifications from X on the PC (free). With `api`: `GET /2/users/:id/mentions` with the
  user's bearer token (`omarchy-link x setup`, `~/.config/omarchy-link/x.json`, 0600), only while the TV screensaver
  runs, every `xPollMinutes` (3), only new posts (`since_id`), stopped at `xMonthlyUsd` (estimated, default 1 USD);
  `xError`: `x_not_set_up`, `x_budget`, `x_user`, `x_error: …`.
- `github`: `gh api users/<login>/events` (or the public API) and `repos/<r>/events` for `githubRepos`, every 5 min.
The TV clips every field. LG/Samsung: `POST /v1/living` on `omarchy-tv webos-serve` with the prefs as body and the ask
code, every 3 s while the screensaver runs → the same object. The PC refuses all of it with `livingToTv: false`.

### Omastorm on the TV (v2.14)

**Event `omastorm`** (TV → PC): `{"action": "start"}` | `{"action": "key", "key": <name>}` | `{"action": "stop"}`, only
with the TV's Omastorm plugin on. `start`: the PC summons Omastorm (`omarchy shell shell summon com.omastorm.radar '{}'`),
resizes the window to 1280×720 and casts just that rectangle (`OMARCHY_LINK_SCREEN_REGION`, gpu-screen-recorder
`-w region` or wf-recorder `-g`) as a live cast titled `Omastorm`. `key` names (`left right up down play next prev
oldest newest zoom_in zoom_out reset pixels glyphs stipple nearest mosaic locate aviation focus weak help close`) become
Omastorm's own default bindings via `hyprctl dispatch sendshortcut … address:<that window>`. `stop` ends the stream and
closes the window. `omastormFromTv: false` refuses.
**Event `omastorm_state`** (PC → TV, `{"state"}`): why it did not start (`disabled`, `no_omarchy`, `not_installed`, `failed`).

### Widgets (`PUT /v1/widgets`)

```json
{ "panes": [ { "id": "pc", "title": "omarchy", "icon": "omarchy", "ttl": 180,
               "lines": [ {"label":"CPU","value":"12%"}, {"label":"RAM","value":"41% of 32 GB"},
                          {"label":"♪","value":"Daft Punk - Veridis Quo"} ] } ],
  "shortcuts": [ { "id": "lofi", "label": "Lofi", "icon": "",
                   "action": {"type":"view","uri":"https://www.youtube.com/watch?v=jfKfPfyJRdk","package":"com.google.android.youtube.tv"} },
                 { "id": "netflix", "label": "Netflix", "action": {"type":"app","package":"com.netflix.ninja"} },
                 { "id": "lock", "label": "Lock PC", "action": {"type":"pc","command":"lock"} } ] }
```

Limits: 8 panes × 8 lines, title ≤ 48, icon ≤ 16, label ≤ 16 and value ≤ 64 printable characters,
16 shortcuts. `id` matches `^[a-z0-9][a-z0-9._-]{0,47}$`. The TV stores the
lists in `link.panes` / `link.shortcuts` (plus `link.widgetsAt`) and
renders text only, never HTML. A pane is stale after `ttl` seconds: dim it, or
hide it after 2×ttl. The PC pushes `pc` every 60 s, only while `homeVisible`.

Shortcut actions on the TV:
- `app`: launch `package`.
- `view`: `ACTION_VIEW` on `uri`, which must be `https://`, `vnd.youtube:` or
  `nflx://`. Use `setPackage(package)` when given. Never `intent:`/`file:`/`content:`.
- `pc`: send the event `{"type":"shortcut","data":{"command":"lock"}}` to the
  PC (§7). The PC runs only commands defined in its own `config.json`, and by
  default asks for confirmation with a desktop notification. The TV never sends
  a command line.

### Home widgets v2 (`/v1/widgets/*`, v2.22, #157)

Positioned, typed widgets on a grid of **12 × 6 cells per page** (pages 1–1000; page 1 is the Home). Stored in
omarchytv.json `widgets`; each one is `{id, type, page, x, y, w, h, title, icon, ttl?, data, updatedAt, owner}`.
Widgets never overlap and never leave the grid. The paired PC and app tokens use the same routes:

| Method | Path | Scope | |
|---|---|---|---|
| GET | `/v1/widgets/types` | read | the types, the shape of their `data`, the grid and the limits |
| GET | `/v1/widgets/list?page=N` | read | the widgets (all pages without `page`) and up to 8 free 1×1 cells |
| POST | `/v1/widgets/item` | control | create `{id, type, page?, x?, y?, w?, h?, title?, icon?, ttl?, data, push?}` |
| PATCH | `/v1/widgets/item/<id>` | notify for `title` / `icon` / `ttl` / `data`; control for `page` / `x` / `y` / `w` / `h` | partial update (`PUT` works too); the type cannot change |
| DELETE | `/v1/widgets/item/<id>` | control | |

- Without `x`/`y` a create takes the first free slot (row-major). An occupied or out-of-grid area answers
  `409 {"error": "cell_taken", "free": [{x, y}…]}`, unless `push: true`, which moves the widgets in the way to the
  first free slot on the same page, then on the next pages.
- Types: `lines` (≤ 8 label/value), `stat` (value, unit, label, delta, trend), `text` (≤ 1 KB, ≤ 30 lines),
  `image` (https:// or LAN http://, PNG/JPEG ≤ 512 KB, `fit`), `chart` (1–120 numbers, `spark` or `bars`), `page`
  (LAN / tailnet http://), `shortcuts` (≤ 16, same actions as `PUT /v1/widgets`), `homeassistant.scenes`,
  `homeassistant.entities`, `radio`, `qr`. Everything is text; nothing is rendered as HTML.
- Limits: 64 widgets per page, 2 000 in all, `data` ≤ 16 KB, 4 changes a second per widget (429 above).
- The PC's panes (`PUT /v1/widgets`) are listed as read-only `lines` widgets on page 1, with ids `pane:<id>`, in the
  cells the real widgets leave free; change them with `PUT /v1/widgets` as before (`409 pane_widget` here).
- Every change emits `widgets_changed {op, id, page}` on `/v1/events`.
- MCP (the TV's `/v1/mcp`, `omarchy-link mcp`, `omarchy-tv mcp`): `tv_widget_types`, `tv_widget_list` (read),
  `tv_widget_update` (notify), `tv_widget_create`, `tv_widget_move`, `tv_widget_delete` (control).

### Home widget pages (`/v1/widget-pages`, v2.22, #158 / #159)

Any number of widget pages (up to 1 000). The classic Home panels come first (index 0 in `current`); page 1 is the
first widget page. Optional names in omarchytv.json `widgetPages` [{index, id, name, rotate?, hidden?}].

| Method | Path | Scope | |
|---|---|---|---|
| GET | `/v1/widget-pages` | read | `{pages: [{index, id, name, widgets, hidden, rotate}], total, current}` |
| GET | `/v1/widget-pages/current` | read | `{index, id, name, total, classicHome}` |
| POST | `/v1/widget-pages` | control | `{name?, id?, after?}` → a new empty page |
| PATCH | `/v1/widget-pages/<page>` | control | `{name?, to?, rotate?, hidden?}` (`to` reorders; page 1 stays first) |
| DELETE | `/v1/widget-pages/<page>` | control | `{moveWidgetsTo?}` (or `?moveTo=`): the widgets move there, or go with the page; not page 1 |
| POST | `/v1/widget-pages/<page>/show` | control | brings the page to the screen |

- `<page>` is an index or an id everywhere, also in `page` of `/v1/widgets/item`: a number past the end makes the
  next page (contiguous), an unknown id makes a page with that id; `strict: true` answers `404 no_such_page` instead.
- Empty pages other than page 1 go away by themselves after a day.
- `widgetPageRotateSec` (seconds, 0 = off): pages with `rotate: true` take turns while the Home is shown.
- `widgetNavPosition`: `bottom` (default, above the dock) or `top` (under the bar).
- `/v1/events`: `widget_page_changed {index, id, by: remote | agent | rotate}`.
- MCP: `tv_page_list`, `tv_page_current` (read), `tv_page_create`, `tv_page_rename`, `tv_page_reorder`,
  `tv_page_delete`, `tv_page_show` (control). Not to be confused with `tv_list_pages` / `tv_show_page` /
  `tv_remove_page`, which are about LAN agent pages (`tv_publish_page`, now up to 200).

On the TV: the navigator `⌂ ‹ 1 2 3 4 5 › 8 / 42 · Casa` (OK opens a page, RIGHT on the last number shows the next
five, LEFT on the first the previous five, a long press lists every page); CH+ / CH- (PAGE UP / DOWN) go through the
classic Home and the visible pages, then on to the workspaces. The number keys keep switching workspaces as before.

**LG / Samsung (the bridge, v2.22).** `omarchy-tv webos-serve` keeps the widgets and pages itself
(`~/.config/omarchy-tv/home-widgets.json`, 0600) and answers the same `/v1/widgets/*` and `/v1/widget-pages*` paths,
bodies and errors, with the agents' key (`X-Omarchy-Agent`; GET, POST, PATCH, PUT, DELETE; bodies up to 32 KB), so
`omarchy-tv mcp --bridge` needs nothing else. The TV app reads `GET /v1/home` with its ask code (`X-Omarchy-Token`) →
`{grid, widgets[], pages[], visible[], show: {index, at}, now}` every 10 s and reports the page on screen with
`POST /v1/home/shown {index}` (what `/v1/widget-pages/current` answers). Home Assistant widgets call Home Assistant
from the TV. Not on LG / Samsung in 2.22: editing with the remote, `/v1/ha/*` and `tv_ha_*`.

### Home Assistant (`/v1/ha/*`, v2.22, #160)

The TV talks to Home Assistant itself, with the URL and long-lived token of Settings › Ambilight & Lights (also
settable without turning the lights hub on). The token stays on the TV: no route, MCP answer, log line or
diagnostics ever contains it.

| Method | Path | Scope | |
|---|---|---|---|
| GET | `/v1/ha/status` | read | `{configured, reachable, version, host}` |
| GET | `/v1/ha/states?domain=scene&q=…` | read | `{entities: [{entity_id, name, state, unit?}]}` (≤ 200, by name) |
| POST | `/v1/ha/run` | control | `{entity_id}`: scene / script `turn_on`, automation `trigger`, light / switch / fan / input_boolean `toggle` |

Widgets: `homeassistant.scenes` `{items: [...] | "all", columns}` (buttons; ✓ / ✗ feedback; `confirm: true` asks
first) and `homeassistant.entities` `{items: [...]}` (state and unit, live over the HA websocket `subscribe_entities`
while on screen, a 30 s poll if the websocket fails; OK toggles switch-like entities). MCP: `tv_ha_status`,
`tv_ha_list` (read), `tv_ha_run` (control).

### Radio (`/v1/radio`, `/v1/radio/stations`, v2.22, #162)

| Method | Path | Scope | |
|---|---|---|---|
| GET | `/v1/radio` | read | now playing: `{playing, title, artist, station, stationId, volume, sleepMinutes}` |
| POST | `/v1/radio` | control | `{action}`: `play` (optional `station`: name or id), `pause`, `next`, `previous`, `stop`, `volume` (`volume` 0-100, the radio's own), `sleep` (`minutes` 0-240, 0 = off) |
| GET | `/v1/radio/stations` | read | `{stations: [{id, name, url, logo?, fav?}]}`, Omarchy Radio (`omarchy`) first, then favourites |
| POST | `/v1/radio/stations` | control | `{name, url, logo?}` → `{id}`; 400 `bad_url`, 409 `too_many` (200) |
| DELETE | `/v1/radio/stations/{id}` | control | 400 for `omarchy`, 404 if unknown |

A station URL is `https://`, or `http://` on the LAN; other `http://` streams only with `radio.allowHttp` (Settings ›
Plugins › Radio). `.pls` / `.m3u` playlists are resolved to their first stream. Config: `plugins.radio` (the
plugin: bar pill with the mini panel and the `radio` widget), `radio.key` (`off`, `red`, `green`, `yellow`, `blue`,
`play_pause`), `radio.stations`. MCP: `tv_radio_now`, `tv_radio_stations` (read), `tv_radio`,
`tv_radio_station_add`, `tv_radio_station_remove`, `tv_radio_sleep` (control).

### Settings (`/v1/settings`, v2.22, #163)

| Method | Path | Scope | |
|---|---|---|---|
| GET | `/v1/settings/schema` | read | `{version, sections: [{id, label, fields: [{key, type, label, values?, min?, max?, maxLength?, default?}]}]}` |
| GET | `/v1/settings?section=…` | read | `{values: {key: value}, secrets: {key: {set}}, rev}`; a secret's value is never returned |
| PATCH | `/v1/settings` | control | `{key: value, …}`: every value is checked first, one bad value → 400 `bad_value` and nothing changes |

Types: `bool`, `int`, `number` (`null` clears), `enum`, `string`, `url` (`http(s)://host[:port]`), `secret`. Keys are
paths in omarchytv.json (`plugins.radio`, `link.notifySound`), except `ha.url` / `ha.token`, kept in the TV's private
store; a new `ha.url` without a new token forgets the old token. Event: `settings_changed {keys}`. MCP:
`tv_settings_get {section?}` (read), `tv_settings_set {key, value}` (control).

**The web page** (`link.webSettings`, off by default): `GET /settings/` (CSP `default-src 'none'`, no frames, no
referrer). `POST /v1/settings/session {device, code?}` (one per address every 30 s, three waiting) shows Deny / Allow
read-only / Allow on the TV; `GET /v1/settings/session/{id}` (long poll, only from the asking address) answers
`pending | denied | expired | approved` and, when approved, sets `otv_web` (an app token named `web · <device>`,
scope read or control, 30 days) as an `HttpOnly; SameSite=Strict` cookie. With the cookie: `GET /v1/settings/me`
(`{device, scope, csrf}`), `GET /v1/settings/theme`, `DELETE /v1/settings/session` (sign out), `GET/POST
/v1/settings/tokens`, `DELETE /v1/settings/tokens/{id}` (control), and the app routes above. Every write needs
`X-Omarchy-CSRF` and `Origin: http://<Host>`; the Host must be an IP address or a `*.ts.net` name. No CORS headers.

### AI LIVE, the night shift, talk and skills (v2.22, Android TV)

| Method | Path | Scope | |
|---|---|---|---|
| POST | `/v1/live` | notify | `{text ≤120, progress 0-100 / -1, preview?}`: what the agent does now (memory only) |
| GET | `/v1/live` | read | `{agents: [{agent, text, progress, at, since, waiting?: {id, question}, preview?}], events: [{seq, at, agent, kind, text}]}` |
| GET | `/v1/shift` | read | `{state: none | running | ended, startedAt, until, wake, by, tasks[], counts: {ok, fail, info, waiting}}` |
| POST | `/v1/shift/start` | control | `{tasks[1-20], until: "07:00" or ms (≤16 h), wake?, replace?}` |
| POST | `/v1/shift/end` | control | |
| POST | `/v1/shift/log` | notify | `{level: ok | fail | info, text ≤200, detail?, task?}`; 409 `no_shift` outside a shift (2 h of grace after `until`) |
| POST | `/v1/shift/queue` | notify | `{title ≤120, detail?, risk?}` → `{item: {id: "q1", state: "pending"}}`; 50 waiting at most |
| GET | `/v1/shift/queue/{id}` | notify | `pending | approved | denied`; only the TV's Night shift page answers |
| GET | `/v1/skills` | read | `{catalog: [{id, name, author, version, description, permissions}], installed: {id: {…, agent}}}` |
| POST | `/v1/skills/{id}/install` | control | shows the skill and its permissions on the TV; the owner answers there |
| DELETE | `/v1/skills/{id}` | control | removes its widgets and its page |

**LG / Samsung (the bridge).** `omarchy-tv webos-serve` answers the same `/v1/live`, `/v1/shift*` and `/v1/skills*`
paths with the agents' key (`from` in the body names the agent), keeps the shift in
`~/.config/omarchy-tv/night-shift.json` (0600) and the catalogue in `lib/omarchy_tv/skills` (a copy of the TV's, checked
by a test). The TV app reads `GET /v1/tvlive` with its ask code → `{live, shift (with log and queue), skillAsk, skills,
installed}` and answers with `POST /v1/shift/answer {id, yes}`, `POST /v1/skills/answer {id, yes}`, `POST
/v1/tvskills/install | remove {id}` (the ask code only: agents get 401). During a shift `POST /v1/notify` answers
`kept_for_morning`. While the bridge runs, omarchy-link's agent monitor (when turned on, already redacted) feeds the
channel every 5 s.

A preview (on `/v1/live` and `/v1/ask`): `{kind: image, url}` (https, or http to a LAN / tailnet IP),
`{kind: diff | text, text}`, `{kind: chart, points[], label?}`, optional `title`; anything else is 400 `bad_preview`.
During a running shift `POST /v1/notify` answers `kept_for_morning` (the note goes to the diary), and speech is off.
Events: `live`, `shift_changed {op}`. Talk (web settings session, control): `GET /v1/settings/agents`,
`POST /v1/settings/talk {agentId, text}` → the PC's `agent_ask`; the `agent_answer` is spoken on the TV.
`tv_open` targets `live` and `replay`. MCP: `tv_live_update`, `tv_live`, `tv_shift_start | end | status | log | queue |
decision`, `tv_skill_list | install | remove`.

### The studio: the morning briefing, the debate, scenes (v2.22)

| Method | Path | Scope | |
|---|---|---|---|
| GET | `/v1/briefing` | read | the briefing, or `{state: "none"}` |
| POST | `/v1/briefing` | notify | `{title?, sections: [1-8 {title ≤40, lines: [1-8, ≤120]}], say? ≤1500, wake?: "07:30" or ms (≤24 h)}` |
| POST | `/v1/briefing/show` | control | on AI LIVE now; 409 `no_briefing` |
| POST | `/v1/debate` | notify | `{topic ≤160}` → `{debate: {id: "d1", state: "open", entries: []}}`; on AI LIVE at once |
| POST | `/v1/debate/{id}` | notify | `{text ≤1200, preview?}`: your answer (by the token's name; a second post replaces it); 4 agents at most; 409 `closed` |
| GET | `/v1/debate/{id}` | notify | `{topic, state: open | chosen, entries[], winner?}`; only the TV picks |
| GET | `/v1/scenes` | read | `{scenes: {name: {steps, by, at}}}` |
| POST | `/v1/scene/run` | control | `{name}`: a saved scene, at once → `{results: [{step, ok, error?}]}`; `{name?, steps}`: asks the owner on the TV → `{id}` |
| POST | `/v1/scene/save` | control | `{name ≤40, steps}`: asks the owner on the TV → `{id}`; 24 scenes at most |
| GET | `/v1/scene/{id}` | control | `pending | ran (results) | saved | denied` |

| GET | `/v1/teletext` | read | `{pages: [{page, title, by, at}], max: 60}` |
| GET | `/v1/teletext/{n}` | read | `{page, title, lines: [{text ≤40, color}], by, at}`; 100 is the index, made by the TV |
| PUT | `/v1/teletext/{101-899}` | notify | `{title ≤32, lines: [1-22, "text" or {text, color: white | red | green | yellow | blue | magenta | cyan}]}`; 60 pages at most |
| DELETE | `/v1/teletext/{101-899}` | control | |
| GET | `/v1/guide` | read | `{programmes: [{id, kind: agent | shift | briefing, agent, title, detail, start, end, state, now: past | on_air | next}], now}` |
| POST | `/v1/guide` | notify | `{title ≤60, start?: "23:30" or ms (≤48 h ahead, default now), end? (≤16 h, default 1 h), detail?}` → `{programme: {id: "p1"}}`; 50 at most |
| POST | `/v1/guide/{id}` | notify | `{state: on_air | done | failed | cancelled, detail?}` |
| DELETE | `/v1/guide/{id}` | control | |

A scene step is `{tool, args}`, with `tool` one of `tv_ha_run`, `tv_launch_app`, `tv_set_theme`, `tv_radio`,
`tv_send_key`, `tv_open`, `tv_notify`, `tv_screensaver`, `tv_page_show` (12 steps at most). Steps run as the TV's
own MCP calls, and a failed step does not stop the others. Event: `debate {id, op: start | post | chosen}`. MCP:
`tv_briefing_set | show`, `tv_debate_start | post | result`, `tv_scene_run | save | list | result`,
`tv_teletext_publish | list | remove`, `tv_guide | tv_guide_add | tv_guide_update`. Events: `teletext {page}`,
`guide {id}`. `tv_open` also takes `teletext` and `guide`. On LG / Samsung the bridge keeps the pages and the Guide
too (`GET /v1/tvlive` has `teletext` and `guide`). On LG / Samsung
the PC bridge has the briefing and the debate (not scenes): the TV reads them in `GET /v1/tvlive` (`briefing`,
`debate`) and answers with `POST /v1/tvstudio/briefing-shown` and `POST /v1/tvstudio/debate {id, index}`.

### AI credits (`PUT /v1/ai`)

```json
{ "ai": [ { "name": "Grok API", "used": 7.0, "limit": 25.0, "unit": "$", "resetsAt": null,
            "updatedAt": "2026-10-19T08:00:00Z", "remaining": 18.0, "provider": "xai", "status": "ok" },
          { "name": "Claude Max week", "used": 42, "limit": 100, "unit": "%",
            "resetsAt": "2026-10-23T09:00:00Z", "updatedAt": "…", "status": "manual" } ] }
```

The required fields are `name, used, limit, unit, resetsAt, updatedAt`. `used`,
`limit` and `resetsAt` may be `null`. `unit` is `"$"`, `"tokens"`, `"%"`, `"credits"`, or an
ISO currency code. The optional fields are `remaining`, `provider`,
`status` (`ok|error|manual`) and `error` (short text). Entries mirrored from a PC bar
widget (`provider: "mirror"`) may also carry `id`, `source` (widget name), `detail` (the
widget's own one-line text, e.g. `"$96.60 used of $120.00"`), `severity`
(`ok|low|critical|unknown`), `percentRemaining` (0..1), `stale` and `estimated` (booleans).
A TV that wants to look identical to the PC should prefer `detail` when present.
Unknown fields must be ignored. The list has at most 16
entries. **Canonical storage: the TV's Link service writes the list verbatim to
the top-level `"ai"` key of `omarchytv.json`, plus `"aiAt"` (unix seconds).** That
is where `LauncherConfig` already reads it (first 6 entries, AI pane). There is no `link.ai`.
`used`/`limit` may be JSON `null` ("unknown"). The TV MUST show those as "?" and not as 0
(`optDouble` turns null into NaN, so check `isNull`). Optional extra fields (`source`, `resetsText`,
`observedAt`) can be ignored. **API keys never reach the TV**:
the PC collects (docs/AI-CREDITS.md) and pushes numbers only. Most entries come from
AI tools already signed in on the PC (Claude Code `/usage`, Codex logs), without any API key.

**Sources (optional, same body):** when the PC mirrors bar widgets, `PUT /v1/ai` also carries

```json
"aiSources": [ {"id":"omarchy-agents","name":"Omarchy Agents panel","enabled":true,"available":true,"inBar":true},
               {"id":"omacash","name":"Omacash","enabled":false,"available":true,"inBar":false} ]
```

These are the AI-usage widgets found on the PC that the AI pane can mirror (at most 16; `id` is
a fixed preset name: `omarchy-agents`, `omacash`, `agent-usage`, `claudebar`, `ai-usagebar`,
`model-usage`). Enabled ones come first, in the order their rows appear. `available:false`
means the source is enabled on the PC but the widget was not found there. The TV stores the
list as top-level **`aiSources`** in `omarchytv.json`, next to `ai`, and MAY show one switch
per entry in the AI pane options. An `aiSources` field in a `PUT /v1/ai` body is how the TV
knows the PC accepts the `ai_sources` event. Without it, the TV must not show switches.

**Event `ai_sources`** (TV → PC), sent when the user flips a switch. `enabled` is the complete
new list of enabled ids, in display order, not a delta:

```json
{"type":"ai_sources","data":{"id":"a1b2…","enabled":["omarchy-agents","omacash"]}}
```

The PC replies with **`ai_sources_ok`** `{"id","enabled","sources"}` (`sources` has the same
shape as `aiSources`), then pushes a fresh `PUT /v1/ai` with the new rows and `aiSources`.
On failure it replies **`ai_sources_error`** `{"id","error","message"}`, where `error` is one of:
- `bad_request`: not a list of at most 8 strings;
- `unknown_source`: not a known preset;
- `not_installed`: the widget is not on the PC;
- `disabled`: the user turned remote switching off with `"aiSourcesFromTv": false`;
- `io`.

The TV should then revert the switch and show `message`. The TV can only switch known presets
that are already installed. It can never add commands, files, paths or keys. The PC keeps every
other option in its `ai.json` (`include`, manual entries, …). An empty list is allowed and
empties the pane.

### Agents (live AI agent activity)

The PC watches its AI coding agents (docs/AGENTS.md) and tells the TV what they are doing. This is off on
the PC until the user enables it. The TV advertises capability `agents` once it stores `PUT /v1/agents`.

**Activity list** (the same shape everywhere: `agent_activity` event data, `PUT /v1/agents` body, `GET /v1/agents`):

```json
{ "at": "2026-10-19T08:12:03Z", "enabled": true,
  "agents": [ { "id": "claude-code:7d0c6a2e-111", "agent": "claude-code", "agentName": "Claude",
                "project": "shop", "title": null, "status": "waiting", "step": "Read: .env",
                "since": "2026-10-19T08:11:58Z", "startedAt": "2026-10-19T08:02:10Z",
                "updatedAt": "2026-10-19T08:11:58Z", "elapsed": 5,
                "needsInput": true, "question": "Allow Read: .env?", "canAsk": true,
                "steps": [ {"at": "2026-10-19T08:11:40Z", "text": "Bash: npm test", "status": "error"},
                           {"at": "2026-10-19T08:11:58Z", "text": "Read: .env", "status": "running"} ] } ] }
```

| field | meaning |
|---|---|
| `id` | opaque, stable per session. Use it in `agent_ask`. |
| `agent` | `claude-code` \| `codex` \| `grok` \| `hermes` \| `gemini` \| `grok-bot` \| `t3-code` (more may come) |
| `status` | `thinking` \| `running` (a tool) \| `waiting` (needs the user) \| `idle` \| `done` \| `error` |
| `step` | current step, ≤ 72 characters, already sanitised. Plain text only. |
| `since` / `elapsed` | when the current step began, and seconds at send time. The TV counts up from `since`. |
| `needsInput`, `question` | `question` is ≤ 160 characters, plain text |
| `canAsk` | the PC may accept `agent_ask` for this agent (still subject to the PC's opt-in) |
| `steps` | the last ≤ 8 steps: `status` `running` \| `ok` \| `error` |

At most 8 agents, sorted waiting → running → thinking → error → done → idle. `enabled:false` with
an empty list means the user turned the monitor off: hide the widget.

`t3-code` rows contain active-thread metadata and always set `canAsk:false`. Their IDs are hashes rather than raw thread IDs. An idle placeholder means no active threads; an error placeholder means metadata is unavailable. Neither placeholder contains a thread title. T3 does not support `agent_ask`.

**Event `agent_activity`** (PC → TV):
- sent on every change, at most **2 per second**;
- always the full list, not a delta;
- `elapsed` changes alone do not trigger a send.

**Event `agent_snapshot`** (TV → PC, `{}`): asks for an immediate full `agent_activity`, e.g. when the widget opens.

**`PUT /v1/agents`:** the same list, once on connect and every 60 s. The TV stores it as `link.agents` and `link.agentsAt`, and answers `GET /v1/agents` with it.

**Event `agent_ask`** (TV → PC), an instruction typed or spoken on the TV:

```json
{"type":"agent_ask","data":{"id":"b71e…","agentId":"claude-code:7d0c6a2e-111","text":"now run the e2e tests"}}
```

`text` is 1-2000 characters. The PC answers on the same socket, echoing `id`:
- **`agent_ask_state`** `{id, agentId, state}`:
  - `awaiting_approval`: the user must confirm on the PC (the default). Show "Confirm on your PC".
  - `running`.
- **`agent_answer`** `{id, agentId, text}`: the agent's reply, redacted, ≤ 1200 characters, plain text.
- **`agent_ask_error`** `{id, agentId, error, message}`, where `error` is one of:

| `error` | meaning |
|---|---|
| `disabled` | the PC has not enabled instructions from the TV, or the monitor is off |
| `unsupported` | this agent cannot take input (e.g. Grok Bot), or it is waiting for a terminal answer |
| `busy` | the agent is working; ask again when it is done |
| `not_found` | no such active session |
| `not_approved` | the user did not confirm on the PC within 2 minutes |
| `cannot_confirm` | the PC cannot show its confirmation |
| `bad_request` | empty or too-long text |
| `timeout` / `failed` | the run failed |

Show `message`. The PC never auto-approves the agent's tool permissions because of a TV instruction, unless
the user explicitly enabled that on the PC.

### What the TV launcher must implement (agents)

**Protocol**
- [ ] Capability `agents`. Store `PUT /v1/agents` (≤ 8 agents, ≤ 64 KiB) as `link.agents` and `link.agentsAt`; `GET /v1/agents` returns it.
- [ ] Handle the `agent_activity` event; it replaces the whole list. Send `agent_snapshot` when the widget becomes visible.

**Widget**
- [ ] One row per agent: name, project, status chip, `step`, and a timer counting up from `since`.
- [ ] Expand to the last `steps`.
- [ ] `needsInput` gets a highlighted row with `question` and a "Answer on your PC" hint.
- [ ] Hide it when `enabled` is false or the list is empty.
- [ ] Render every string as plain text.
- [ ] Optional: a screensaver/notification when an agent switches to `waiting`.

**Ask**
- [ ] Show an "Ask" action only when `canAsk` is true and the status is `done`/`idle`.
- [ ] Input is the remote microphone (`SpeechRecognizer`, as for `> ask`) or the on-screen keyboard. Send `agent_ask` with a fresh `id`.
- [ ] Show `agent_ask_state` (`awaiting_approval` → "Confirm on your PC"), then `agent_answer` (TTS optional), or `agent_ask_error.message`.
- [ ] Rate-limit it to 1 per 3 s like `ask`.

**Security**
- [ ] Never send anything but `text` (no tool approvals, no commands, no paths).

### Cast ("Send to TV")

The PC sends something for the TV to show now. The launcher advertises it in Status:
- capability `cast`;
- capability `cast-upload` when it accepts `PUT /v1/cast/file`;
- `castKinds`, the kinds it can open right now;
- `castUploadMax`, in bytes.

The PC never sends a kind that is not listed. A launcher without `cast` keeps working: the PC
uses Google Cast instead (docs/CAST.md).

**`POST /v1/cast`** (PC → TV):

```json
{ "id": "9f2c4e1ab0d37a55", "kind": "youtube", "videoId": "dQw4w9WgXcQ",
  "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "title": "YouTube", "position": 90, "from": "omarchy" }
```

| field | rules |
|---|---|
| `id` | 1-64 characters. It names this cast in `cast_state` and `control`. |
| `kind` | `url` \| `youtube` \| `video` \| `audio` \| `image` \| `text` |
| `url` | `http`/`https` only, ≤ 4096 characters. Refuse anything else (`intent:`, `file:`, `content:`, `javascript:`). |
| `videoId` | `youtube` only, `^[A-Za-z0-9_-]{11}$` |
| `file` | a sha256 returned by `PUT /v1/cast/file`, instead of `url` |
| `mime` | media type hint, e.g. `video/mp4`, `video/mp2t`, `application/vnd.apple.mpegurl` |
| `title` | ≤ 200 characters, shown on the player or viewer |
| `position` | start offset in seconds (video/audio/youtube) |
| `text` | `text` only, ≤ 32 KiB UTF-8, rendered as **plain text** |
| `live` | `true` for a live stream (screen): no seek bar, small buffer, no "ended" at the end of buffered data |
| `size`, `from` | informational (bytes; PC hostname) |

What the launcher opens (`app` in the answer):

| kind | app | how |
|---|---|---|
| `youtube` | `youtube` | `Intent(ACTION_VIEW, "https://www.youtube.com/watch?v=<videoId>")` with `t`/`position`, package `com.google.android.youtube.tv`. Fall back to `vnd.youtube:<videoId>` (YouTube TV 5.30 accepts it but does not play it) |
| `video`, `audio` | `player` | the launcher's own player activity: Media3/ExoPlayer, or `VideoView` as a minimum. Title overlay, Omarchy colours, D-pad play/pause/seek, back to stop. |
| `image` | `viewer` | full-screen viewer on the theme background, the title in the theme font |
| `text` | `text` | a full-screen card in the theme colours, large font, scrollable, no links or HTML |
| `url` | `browser` | `Intent(ACTION_VIEW, url)` with `CATEGORY_BROWSABLE`; `409 {"error":"no_app"}` when nothing handles it |

Errors (all signed):
- `400 bad_cast` (bad or missing field);
- `415 unsupported_kind`;
- `404 no_such_file`;
- `409 capability_missing`;
- `409 no_app`;
- `429`.

A new cast replaces the one playing; send `cast_state stopped` for the old one.

**`PUT /v1/cast/file`:** raw body bytes, at most `castUploadMax`; anything larger gets `413`. The TV:
- stores the file under `getCacheDir()/cast/<sha256>`, never in shared storage;
- answers `{file: sha256, size}`. The PC checks that the hash matches its own;
- keeps at most a few files or 512 MiB, deleting the oldest first;
- deletes each one within 24 h.

**Event `cast_state`** (TV → PC), on every change:

```json
{"type":"cast_state","data":{"id":"9f2c4e1ab0d37a55","state":"playing","position":12.5,"duration":3600}}
```

- `state` is one of `opening`, `buffering`, `playing`, `paused`, `ended`, `stopped` (user, control or replaced) or `error`, with `error` holding a short text.
- `position` and `duration` are in seconds and optional.
- Send it at least on each state change and every 10 s while playing.
- The PC stops its temporary server on `ended`, `stopped` or `error`.

**Local files the TV fetches from the PC** (an UNENCRYPTED mode, off by default; `url` like
`http://192.168.1.20:41234/cast/<token>/film.mkv`): the PC answers only the TV's address and
supports `Range` (use it for seeking). The URL works only while the cast lasts. The TV must not
store it or show it to other apps. These bytes are plain HTTP on the LAN: the Link's encryption does not cover
them (§9). The PC serves them only when its user turned on `--serve` or `"castServe": true` in `config.json`.
Nothing the TV sends can turn that on, and the plugin never serves a byte in plaintext otherwise (2.23.2).

**What the PC does when the TV asks for a file of its own** (`media_play`, Cinemarchy › PC folders), and for
`cast <file>`: a file up to the PC's limit (`min(64 MiB, castUploadMax)`, checked with `stat()` before any read) goes as an encrypted `PUT /v1/cast/file` (A256GCM-STREAM, §5.1) and
is cast by its `file` hash, with no port. A bigger file, or a launcher without `cast-upload`, is declined with a
message (for `media_play`, a `media_list` event with `error` set, which Cinemarchy shows as a row above the folder), unless the PC user allowed unencrypted serving, which is then the
fallback for that file only. A file that fits is always uploaded encrypted, even when serving is allowed. A live
screen (`cast --screen`, the TV's mirror request) cannot be uploaded, so it needs the same opt-in, and `console`
too.

**`POST /v1/cast/control`:** `{action, id?, position?}`, where `id` defaults to the current cast and `seek` takes `position` in seconds. The reply is `{ok:true}`, or `409 {"error":"nothing_playing"}`.

### What the TV launcher must implement (cast)

**Protocol**
- [ ] Status: add `cast` and `cast-upload` to `capabilities`, plus `castKinds` (only the kinds that work, e.g. drop `youtube` if the YouTube app is missing) and `castUploadMax`.
- [ ] `POST /v1/cast` with the validation above, including the http/https-only URL rule and `videoId` regex. Answer `{id, state:"opening", app}` quickly and open the app on the main thread.
- [ ] `PUT /v1/cast/file`: stream it to `getCacheDir()/cast/<sha256>` while hashing, and enforce `castUploadMax` before reading. Add the quota and 24 h cleanup.
- [ ] `POST /v1/cast/control`: play, pause, stop and seek on the current player. `stop` also closes the viewer or text card.
- [ ] Event `cast_state` on the PC sockets: on every change, every 10 s while playing, and `stopped` when replaced or when the user presses Back.

**Apps it opens**
- [ ] YouTube intent with a fallback.
- [ ] Player activity: Media3/ExoPlayer is recommended (HLS, DASH, MKV, MPEG-TS) and `VideoView` is the minimum.
  - For `live:true`, use a small `DefaultLoadControl` buffer (about 300-500 ms) and hide the seek bar.
  - Show the title and the sender (`from`) in the Omarchy theme.
  - Keep the screen awake while playing.
- [ ] Image viewer and text card in the theme colours and font. Text is plain text only.
- [ ] `url` via `ACTION_VIEW` + `CATEGORY_BROWSABLE`, with `409 no_app` when nothing handles it.

**Security**
- [ ] Never pass PC-supplied strings into intents other than the fixed ones above. No `Intent.parseUri`.
- [ ] Cast is only for paired PCs (every request above is signed). Opening the player must not bypass the screensaver PIN or parental controls, if the launcher has them.
- [ ] Do not log full URLs, since the token is a secret for the cast's lifetime.

**Nice to have**
- [ ] A notification when a cast starts ("Playing from omarchy").
- [ ] A "Received from PC" row in the launcher's recents.

### Assistant (`> ask`): providers and the ask flow

The TV cannot call the PC (the PC opens no port, §1), so the assistant rides on the
PC-initiated, sealed event socket (§7). This adopts the launcher's v1.1 proposal
(`launcher/PLUGINS.md`). There is no HTTP `GET /ai/providers` or `POST /ai/ask`. Their roles
are taken by `PUT /v1/ai/providers` and the `ask` event.

**`PUT /v1/ai/providers`** (PC → TV, right after the socket opens and whenever the list
changes):

```json
{ "providers": [ {"id":"claude-code","name":"Claude","kind":"cli","model":"haiku","streaming":true},
                 {"id":"codex","name":"ChatGPT (Codex)","kind":"cli","model":null,"streaming":false},
                 {"id":"ollama","name":"Local (ollama)","kind":"local","model":"llama3.2","streaming":true},
                 {"id":"grok-api","name":"Grok (API)","kind":"api","model":"grok-4.7","streaming":true} ],
  "default": "claude-code" }
```

The list holds at most 16 entries. `id` matches `^[a-z0-9][a-z0-9._-]{0,31}$` and `name` is ≤ 32 characters. Only
providers that work right now are listed: CLI tools installed and signed in on the PC first,
then local models, then API fallbacks. The TV stores the list as `link.aiProviders`
(read by `LauncherConfig`: `id`, `name`; other fields are informational) and `default` as
`link.aiDefault`. The user's choice stays in the TV's `assistant.provider`. When that
is empty or no longer listed, the TV omits `provider` and the PC uses its default. The TV adds
capability `ai-ask` to Status while `link.aiProviders` is non-empty.
No credential is ever in this list.

**Event `ask`** (TV → PC):

```json
{"seq":7,"type":"ask","data":{"id":"6f1c…","text":"che tempo fa domani a Roma?","lang":"it-IT",
                               "provider":"claude-code","session":"tv-1729324800"}}
```

- `id` is 1–64 characters, unique per question.
- `text` is the recognised speech, at most 2000 characters.
- `provider` is optional.
- `session` is optional, `^[A-Za-z0-9._-]{1,64}$`. Questions with the same `session` share short-term memory
  (the last 6 exchanges, forgotten after 15 minutes idle; set on the PC). The TV starts a new
  session when the ask screen opens, so "and tomorrow?" works within one visit.
- `lang` is an optional BCP-47 tag.
- `stream:false` is optional and asks for one final message.

**Event `answer`** (PC → TV): zero or more chunks, then exactly one `done:true`:

```json
{"type":"answer","data":{"id":"6f1c…","text":"Domani a Roma ","done":false}}
{"type":"answer","data":{"id":"6f1c…","text":"sole e 24 gradi.","done":false}}
{"type":"answer","data":{"id":"6f1c…","text":"","done":true,"final":"Domani a Roma sole e 24 gradi.",
                         "session":"tv-1729324800","provider":"claude-code","model":"haiku"}}
```

- The TV **appends** each `text`, typewriter style. The `done:true` message's `text` is
  appended too. It holds the whole answer when nothing was streamed (non-streaming providers)
  and is empty otherwise.
- `final` is the complete cleaned answer. Use it for TTS and to replace the streamed text
  if they differ (markdown markers are stripped on the PC).
- `session` echoes the session used, or one the PC created. Send it back to continue the conversation.
- Answers are plain text, ≤ 16 KiB in total, never HTML. Render them as text only.

**Event `answer_error`** (PC → TV): `{"id","error","message"}`, where `error` is one of
`no_provider` (nothing signed in, or the requested provider is not available), `quota` (the
provider reported a usage limit), `timeout` (no answer within 90 s by default), `busy` (asked
again within 3 s or more than 20 per minute), `bad_request` (empty or too long text, bad
session), `provider_error` (anything else; `message` says what) or `disabled` (the user
turned the assistant off on the PC). Show `message` to the user.

The PC answers with a fixed TV system prompt: at most three short sentences, plain text, the
user's language, no tools. CLI agents run with tools and MCP servers disabled, in an empty
temporary directory. See docs/ASSISTANT.md.

## 7. Events (WebSocket `GET /v1/events`)

The upgrade request is authenticated as in §5 (empty body). It carries
`Sec-WebSocket-Protocol: omarchytv-link.v1`. The TV answers `101` with:

```
X-OTV-Nonce: <b64u 16 random bytes>      (server nonce)
X-OTV-Sig:   b64u(HMAC(token, "OTV1-R\n" + clientNonce + "\n101\n" + hex(SHA256(serverNonce_ascii))))
```

Session key: `ks = HMAC(token, "OTV1-WS\n" + clientNonce + "\n" + serverNonce)`.
Since 2.23.1 the PC asks for `X-OTV-Enc: A256GCM` on the upgrade, the TV echoes it, and every text frame in
either direction is encrypted (§5.1): `"e1 " + b64u(iv || AES-256-GCM(wsEncKey, payload) || tag)` with
`wsEncKey = HKDF-SHA256(ks, "OTV1 ws enc salt", "OTV1 ws enc", 32)` and AAD `"OTV1-WS-E\n" + ("pc" | "tv")`.
The PC closes the socket if the TV does not echo the header, and drops a frame that is not `e1`. (Launchers
before 2.23.1 send `b64u(HMAC(ks, payload)) + " " + payload`, the form below, which the PC no longer accepts.)

```
b64u(HMAC(ks, payload)) + " " + payload        payload = {"seq":n,"type":"…","data":{…}}
```

`seq` starts at 1 per direction and increases by exactly 1. A bad MAC or seq
closes the socket. Opening is MAC verification of the exact payload bytes, so no
JSON canonicalisation is needed.

| TV → PC | when |
|---|---|
| `hello` | first frame, data = Status |
| `status` | foreground app, homeVisible, screensaver or screen state changed, data = Status |
| `apps` | an app was installed/removed/hidden, data = `{apps:[…]}` |
| `shortcut` | the user pressed a `pc` shortcut, data = `{command}` |
| `unpaired` | the user chose *Forget PC* on the TV. Close afterwards. |
| `ping` | optional keep-alive. The PC answers `pong`. |
| `ask` | voice question for the assistant (§6, Assistant) |
| `ai_sources` | the user switched AI-pane sources (§6, AI credits) |
| `cast_state` | playback state of a cast (§6, Cast) |
| `agent_snapshot` | ask for a full `agent_activity` now (§6, Agents) |
| `agent_ask` | instruction for a PC agent session (§6, Agents) |

PC → TV: `ping` (every 25 s), `pong`, `answer`, `answer_error`, `ai_sources_ok`, `ai_sources_error`,
`agent_activity`, `agent_ask_state`, `agent_answer`, `agent_ask_error`. The TV also uses WebSocket ping frames.
The TV holds sockets only while the launcher process runs. It SHOULD keep them
during the screensaver (that is when the PC shows "screensaver"), with at most
4 clients.

## 8. What lives where on the TV

| Data | Where | Why |
|---|---|---|
| tvId, paired PCs and tokens | internal storage (`getFilesDir()/link.json`, `MODE_PRIVATE`) | `/sdcard/Android/data/<pkg>` is readable by other apps with storage permission on Android 8/9 |
| current pairing code | memory only (regenerated when the page opens) | same |
| `link.pcs[] {name,address,lastSeen}` | `omarchytv.json` | shown on the pairing page |
| `theme`, `wallpaper`, `link.panes`, `link.shortcuts`, **top-level `ai` + `aiAt` + `aiSources`**, `link.aiProviders`, `link.aiDefault` | `omarchytv.json` | the launcher's live reload |

### Differences from the current launcher draft (branch `omarchytv`)

| Launcher today (`MainActivity.linkPage`) | This protocol | Action for the TV |
|---|---|---|
| port 47800 (`LINK_PORT`, provisional) | **47800** | keep, now final |
| page label "Connect Omarchy Linux" | same, used in PC messages | none |
| `link.pairingCode` in `omarchytv.json` | **memory only** | move it out: any app with storage access could read it and pair |
| `link.token` in `omarchytv.json` | **internal storage, per PC** | move it out. *Forget PC* deletes the internal entry. |
| `link.pc {name,address}` (one PC) | `link.pcs[]` (up to 8) | show the list. *Forget PC* per entry, which also sends the `unpaired` event. |
| shows `ip:47800` + code `123 456` | same | none. Show `pair=1` in TXT while the page is open. |
| top-level `ai` read by `LauncherConfig` | top-level `ai` (+ `aiAt`), canonical | keep. The Link service writes it from `PUT /v1/ai`. |
| `link.aiProviders [{id,name}]` + `ask`/`answer`/`answer_error` (PLUGINS.md v1.1 proposal) | adopted as-is, plus optional `kind`, `model`, `streaming`, `default` and the `answer.final` / `session` fields | none. Optionally use `final` for TTS. |
| example provider `grok-bot` | **not offered**: Grok Bot has no official request/reply API (only webhook routines that start a run and return 200, with no answer) | do not hard-code provider ids. Show what the PC sends. |
| "Omarchy Link for PC: coming soon" row | remove | add rows for the *Remote control (Back)* accessibility setting and Usage access |

## 9. Security notes and limits of v1

- **Authenticated and encrypted.** Integrity and authenticity hold for every request, response and event
  (HMAC-SHA256 with the pairing token, timestamp, nonce). Since 2.23.1 the confidentiality of the bodies is
  mandatory on the PC side (§5.1): JSON bodies and answers, file uploads (cast files, theme ZIPs, wallpaper) and
  WebSocket events (pane text, telemetry, AI `ask`/`answer` text) are all AES-256-GCM with keys derived from
  the pairing token. The PC has no plaintext mode and no fallback; it refuses a launcher that cannot decrypt.
  (2.13 to 2.23.0 encrypted only the in-memory REST bodies, and only when the TV advertised it. The 2.23.0
  plugin sent cast files and theme ZIPs signed but not sealed, and events with an HMAC only. That is fixed.)
  Still visible to someone on the same Wi-Fi: request paths, query strings, headers, sizes and timing. Cast
  streams are not part of Link: a URL is fetched by the TV from its source over whatever that source speaks. The
  PC's own plain-HTTP stream (`--serve`: a file too big to upload, `--screen`, and the `console` page) is
  UNENCRYPTED, readable by anyone who can see the LAN traffic, and exists only when the PC user turned it on
  (`--serve` or `"castServe": true`, off by default; nothing the TV sends can turn it on). Files within
  `castUploadMax` never use it (2.23.2). No tokens or keys are ever sent.
  There is no TLS: encryption and authentication both rest on the pairing token, so a LAN attacker who watches
  the pairing sees only the SPAKE2 messages (no offline guessing of the 6-digit code). v2 can add TLS with the TV's
  AndroidKeyStore self-signed certificate. Its SHA-256 would be bound into the
  SPAKE2 transcript (`LP("cert:"+fp)`), so pinning would come with pairing.
- **Runtime files.** The per-user runtime directory (`$XDG_RUNTIME_DIR/omarchy-link-<uid>`, or under the system
  temp dir if `$XDG_RUNTIME_DIR` is not an absolute, real, 0700 directory of yours) is created `0700`, checked
  with `lstat` (a real directory, not a symlink, owned by you) and tightened through an `O_NOFOLLOW`
  descriptor. If it is anything else the plugin refuses to use it and writes nothing (fail closed).
- This section covers Omarchy Link (Android TV). The LG webOS / Samsung Tizen bridge
  (`omarchy-tv webos serve`) is plain HTTP with a static ask code in the
  `X-Omarchy-Token` header: no encryption and no per-request signing.
- No unauthenticated endpoint does anything: `/v1/info` and `GET /v1/theme` (colours and wallpaper, v2.21) are read-only,
  and `pair/*` only work while the user has the pairing page open.
- LAN only, enforced on both sides. The TV checks its subnet. The PC refuses
  non-private targets and, by default, targets outside its own subnets
  (`allowOtherSubnets`).
  v2.21 Tailscale (off by default on both sides): with `link.tailscale` on the TV and
  `"tailscale": true` on the PC, Tailscale's ranges (`100.64.0.0/10`,
  `fd7a:115c:a1e0::/48`) count as local too; the TV then listens on all IPv4 interfaces
  and still refuses every other peer with `403 not_lan`. Under any VPN the TV's LAN is
  the Wi-Fi/Ethernet network beneath it. docs/TAILSCALE.md.
- No shell or arbitrary intents from either side. Shortcuts that run on the PC are
  ids, mapped to argv lists the user wrote in `config.json` and confirmed per run.
- The assistant passes TV text to AI tools on the PC. Only a paired TV can send `ask`
  (sealed socket). CLI tools run with tools and MCP disabled (Claude Code `--tools ""
  --strict-mcp-config`, Codex `--sandbox read-only -c mcp_servers={}`, Grok `--max-turns 1`),
  in an empty temp dir, with a timeout, 1 question per 3 s and 20 per minute.
- Brute force: 10^6 codes, one guess per attempt, 5 attempts per code, plus the
  rate limit. The expected attacker success is 5/10^6 per code shown.
