# Send to TV ("AirPlay for Omarchy")

`omarchy-link cast` sends a link, a local file, the clipboard, some text or (experimental) the
screen from the Omarchy PC to the TV.

```sh
omarchy-link cast https://www.youtube.com/watch?v=dQw4w9WgXcQ --at 1:30   # YouTube app on the TV
omarchy-link cast https://example.org/talk.mp4                           # plays in the TV player
omarchy-link cast ~/Pictures/holiday.jpg                                 # image on the TV
omarchy-link cast ~/Videos/film.mkv --serve                              # file too big to upload: UNENCRYPTED, opt-in (see below)
omarchy-link cast --clipboard                                            # whatever you copied
omarchy-link cast --text "Dinner is ready"                               # a text card (OmarchyTV)
omarchy-link cast --screen                                               # EXPERIMENTAL mirroring (unencrypted: needs --serve or castServe)
omarchy-link cast --stop | --control pause | --control seek --at 10:00
omarchy-link cast --devices                                              # what can receive
omarchy-link cast --to "Living Room TV" --via cast|link …
omarchy-link desktop                                                     # launcher + "Open with" entries
```

## Options considered

| | (a) Google Cast (`catt`) | (b) OmarchyTV Link `cast` | (c) Screen mirroring |
|---|---|---|---|
| Needs the launcher | no: any Cast TV (Sony Android TV has Cast built in) | yes, a launcher with the `cast` capability | yes (b) |
| YouTube | the TV's YouTube app (catt drives the YouTube receiver) | the YouTube app via intent | n/a |
| Media URLs | the Cast player (via yt-dlp for sites) | launcher player (Media3/ExoPlayer) or `ACTION_VIEW` | n/a |
| Web pages | DashCast (`catt cast_site`), patchy | the TV browser via `ACTION_VIEW` | n/a |
| Images | Cast default receiver | Omarchy-styled viewer | n/a |
| Text | no | yes, text card in Omarchy colours | n/a |
| Local files | catt serves them from the PC (port 45000-47000) | encrypted upload over the signed channel (≤ `castUploadMax`; launcher 2.23.1+), a bigger file is declined, unless you allowed UNENCRYPTED serving (`--serve` / `castServe`) | live stream from the PC, only with that same opt-in (unencrypted) |
| Auth | none (Cast is open on the LAN by design) | paired, HMAC-signed, LAN-only | the same plus a one-time URL |

**Choice:**
- **Cast first when `catt` is installed:** it works today on any Cast TV and needs nothing on the TV.
- **The Link channel** is the Omarchy-native path. It handles text, the screen and images in Omarchy style, and it is the fallback when no Cast device answers.
- `--via` forces a route, and `"castPrefer": "link"` in `config.json` flips the order.
- A local file goes to Link first (encrypted upload, no port opened), because Cast would need catt's server (plain HTTP). catt serves a file only with `--serve` / `castServe`.

## Ports and privacy

**Nothing is served from this PC in plaintext unless you turn that on.** The PC opens **no listening port**, and a
file you send, or one the TV asks for from Cinemarchy's PC folders, goes as an encrypted upload (up to the TV's
`castUploadMax`, and never more than 64 MiB from this PC; launcher 2.23.1 or newer). The size is checked before the file is read, the file is encrypted from disk in 64 KiB pieces (memory does not grow with the file), and one upload runs at a time: a second request is declined with a "busy" message. A file that does not fit, or a launcher that cannot
receive encrypted files, is **declined with a message** (for a file the TV asked for, a `[!]` row in Cinemarchy's folder list), not streamed in the clear.

One switch allows plain HTTP from this PC, and it is yours: `--serve` on the command, or `"castServe": true` in
`config.json` (off by default; nothing the TV sends can turn it on). It is **unencrypted**: anyone who can see the
LAN traffic can read the bytes. It covers:
- a local file too big to upload (a file that fits is still uploaded encrypted, even with `--serve`);
- `--screen`, the screen mirror (a live stream cannot be uploaded), including the bar's Mirror button and the TV's
  own request for it;
- `omarchy-link console` (a terminal page).

When it is on:
- **Link route:** omarchy-link's own server binds only to the PC address that faces the TV, on a random port by default. Set `"castPort": 0` to keep that default, or an integer from 1024 through 65535 in `config.json` to use a fixed port for a scoped firewall rule. It answers only the TV's IP and serves one URL with a 192-bit random token, with Range support for seeking. It closes when the TV reports `ended`/`stopped`/`error`, after 10 minutes idle (1 minute for the screen), or after 4 hours at most. The CLI stays running until then.
- **Cast route:** catt's own server is used (also plain HTTP), and it serves while catt runs.

### Firewall (ufw on Omarchy)

Stock Omarchy turns **ufw** on and denies incoming connections, so when the PC serves a file or the screen
(`--serve`, `--screen`) the TV can't fetch it: the cast ends as `disconnected`, `error` or `timeout` and nothing
plays ([#82](https://github.com/piermark/omarchytv/issues/82)). Allow your TV once:

```sh
sudo ufw allow from <tv-ip> proto tcp comment 'OmarchyTV'
```

The rule lets only that TV in, on any TCP port (the stream port is random). With a fixed `castPort` the rule can name that one port: `sudo ufw allow from <tv-ip> to any port <castPort> proto tcp comment 'OmarchyTV'`. The CLI prints this hint, with the TV's
address filled in, when a served cast fails while ufw is active. Uploads and links the TV fetches from the internet
need no rule.

## Screen mirroring on Hyprland (experimental)

**It is unencrypted.** A live stream cannot go through the encrypted upload, so the mirror is plain MPEG-TS over HTTP on the LAN, readable by anyone who can see the traffic. It therefore stays off until you allow it: `"castServe": true` in `config.json` (or `--serve` on the command). Without it, `cast --screen`, the bar's Mirror button and the TV's mirror request refuse with a message.

**Pipeline:**
1. Capture and encode with `gpu-screen-recorder` (hardware H.264 via VA-API/NVENC; capture plus encode is about one frame). The fallback is `wf-recorder` (wlr-screencopy plus x264 `ultrafast`/`zerolatency`).
2. The encoder writes MPEG-TS to stdout.
3. The temporary server streams it to the launcher's player as `kind:"video", live:true`. The recorder only starts when the TV connects and is stopped with the stream.

**Latency:** capture plus encode is about 20-50 ms and the LAN adds a few ms. The TV player's buffer dominates:
- about **0.5-1.5 s** with Media3/ExoPlayer and a small buffer (see the checklist);
- **2-5 s** with plain `MediaPlayer`/`VideoView`.

That is fine for slides, photos and videos, but not for games or typing.

**Why not Cast:** the Cast default receiver does not play a progressive MPEG-TS live stream well, and HLS would add 3-10 s. Mirroring is therefore Link-only.

**Notes:**
- Many Sony Android TVs also have Miracast ("Screen mirroring"). Wayland Miracast senders such as gnome-network-displays exist but are outside this plugin, and Wi-Fi Direct tends to be fragile.
- Override the recorder with `"screenCommand": ["gpu-screen-recorder", …, "-o", "/dev/stdout"]`. Any command that writes MPEG-TS to stdout works.

## Omarchy integration

- **Bar widget:** **SEND CLIPBOARD** and **STOP** buttons in the remote view, and key `C`. They work with Cast even before an OmarchyTV is paired.
- **Launcher (Super+Space):** `omarchy-link desktop` installs "Send clipboard to TV", "Stop casting to TV" and "Mirror screen to TV (experimental)". `--remove` takes them out.
- **File managers:** the same command adds **Open with → Send to TV** (`omarchy-link-share.desktop`, for video/audio/image/text and http(s) links).
- **Browser:** copy the URL, then run "Send clipboard to TV". Chromium's own Cast menu also works for tabs.
- **Hyprland binding:** `bind = SUPER ALT, T, exec, omarchy-link cast --clipboard --notify`
- **Results** appear as an Omarchy notification (`--notify`).

## Requirements

- `catt` for the Cast route: `pipx install catt` or AUR `catt`. It is BSD-2-Clause and uses pychromecast (MIT) and yt-dlp.
- `wl-clipboard` for `--clipboard` (macOS: the built-in `pbpaste`).
- `gpu-screen-recorder` or `wf-recorder` for `--screen`.
