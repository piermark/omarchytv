# Install OmarchyTV on Hisense VIDAA, on the TV itself (advanced, experimental)

> **Experimental, unsupported, at your own risk.** This is the community method from #179 by Egly443, kept as he
> wrote it (addresses replaced by placeholders). It **modifies a service of the TV's firmware**, runs a bridge **as
> root** on your laptop, and opens a shell on the TV and a server on port 9223 of your network. A Hisense update can
> undo it or leave the TV in an odd state, and it may affect your warranty. OmarchyTV does not support it.
>
> **The two files it relies on are not in this repository**: the patched service (`phoenix-server-patched.js`) and
> the laptop bridge (`vidaa-webapp.py`). They are the contributor's; ask for them in #179 and read them before you
> run anything as root.
>
> The safe way, with nothing changed on the TV, is in [README.md](README.md): the PC serves the app and the TV's browser
> opens it.

The VIDAA build shares its interface with `webos/app/`. It discovers installed apps
from the TV's own launcher catalogue, displays brand artwork for known streaming
services, and launches web apps directly. Native ROM apps (Netflix, Spotify, etc.)
redirect through the VIDAA home screen because the VIDAA 9 browser provides no API
to launch them programmatically.

Validated on **Hisense 55U7KQTUK, VIDAA 9**, firmware `V0CF-10.5.5.52.1-230525-NF`.
Other models and firmware versions need hardware testing.

VIDAA has no developer-mode mechanism equivalent to Samsung or LG. Shell access
is obtained through a patched Node.js service already running on the TV — see
[Shell access prerequisite](#shell-access-prerequisite) below.

---

## Build the deployment archive

Python 3 and the full repository (including the Android launcher tree for fonts)
are required. Run from the repository root:

```bash
python3 vidaa/build-tar.py vidaa/out/my-build
```

The Bash entry point uses the same builder:

```bash
./vidaa/build-tar.sh vidaa/out/my-build
```

Each build produces `omarchytv-vidaa-<version>.tar.gz` and its SHA-256. The version
comes from `webos/app/data.js`. The builder includes the shared fonts, wallpapers,
screensaver, and licence files. It injects `vidaa-shim.js` before `compat.js` in
`index.html` automatically — do not add the shim tag by hand. The Android launcher
tree must be present for the `CaskaydiaMono` font assertion to pass; if it is not,
copy `fonts/caskaydia_mono_regular.ttf` and `fonts/caskaydia_mono_bold.ttf` into
`launcher/app/src/main/res/font/` before building.

Existing builds are preserved. Use a new output directory for another build.

---

## Shell access prerequisite

VIDAA does not expose a developer ADB socket. Shell access requires patching the
Node.js service that VIDAA runs at boot. The source of truth for the patched file
is the contributor's `phoenix-server-patched.js` (not in this repository; see #179).

**What the patch adds** (three IIFEs prepended to `phoenix.server.js`):

1. **CDP shell** — Chrome DevTools Protocol listener on `localhost:9222`.
2. **Reverse bridge** — the TV polls an HTTPS endpoint on your laptop for shell
   commands and POSTs results back (outbound-only; bypasses the TV firewall that
   blocks all custom inbound ports).
3. **Standalone backend** — an HTTP server on `0.0.0.0:9223` that serves
   OmarchyTV without a laptop present.

**Laptop bridge** (the contributor's `vidaa-webapp.py`, not in this repository) must run as root on port 8443 to relay
commands between your terminal and the TV:

```bash
sudo python3 vidaa-webapp.py
```

**Sending a shell command** (Python example):

```python
import requests, urllib3
urllib3.disable_warnings()
r = requests.post("https://<laptop-IP>:8443/shell",
    json={"cmd": "ls /APPS/omarchytv"}, verify=False, timeout=5)
print(r.json())
```

Replace `<laptop-IP>` with your laptop's LAN IP. The TV must be on the same
network. No static IP or port-forwarding is required on the TV.

---

## Deploy to the TV

> **Important:** close the OmarchyTV browser tab on the TV before transferring
> files. When the tab is open, both the browser bridge and the phoenix bridge poll
> for shell commands — each command executes twice (double-poller).

Transfer uses base64 chunks written to RAM tmpfs, then decoded into place. Single
`echo` with a large base64 string is unreliable on the VIDAA shell; use the
chunk-write pattern below.

```python
import base64, requests, urllib3
urllib3.disable_warnings()
LAPTOP = "https://<laptop-IP>:8443"

# Example: deploy a freshly built archive
with open("vidaa/out/my-build/omarchytv-vidaa-<version>.tar.gz", "rb") as f:
    b64 = base64.b64encode(f.read()).decode()

tmp = "/dev/shm/shm_tmp/push.b64"
for i, pos in enumerate(range(0, len(b64), 2000)):
    op = ">" if i == 0 else ">>"
    requests.post(f"{LAPTOP}/shell",
        json={"cmd": f"printf '%s' '{b64[pos:pos+2000]}' {op} {tmp}"},
        verify=False, timeout=5)

requests.post(f"{LAPTOP}/shell",
    json={"cmd": f"base64 -d {tmp} | tar -xzf - -C /APPS/"},
    verify=False, timeout=30)
```

This unpacks to `/APPS/omarchytv/` on the TV.

**On first install only**, create the directory first:

```python
requests.post(f"{LAPTOP}/shell",
    json={"cmd": "mkdir -p /APPS/omarchytv/fonts"},
    verify=False, timeout=5)
```

**After deploying**, restart the phoenix service so IIFE3 picks up the new files:

```python
# Step 1: find the PID (kill $() syntax is not available on this shell)
r = requests.post(f"{LAPTOP}/shell", json={"cmd": "ps | grep phoenix"}, verify=False)
print(r.json())
# Step 2: kill by PID — the VIDAA watchdog restarts phoenix automatically
requests.post(f"{LAPTOP}/shell", json={"cmd": "kill -15 <PID>"}, verify=False)
```

---

## First launch

Open the TV's built-in web browser and navigate to:

```
http://127.0.0.1:9223/
```

The browser address bar accepts URL input when focused with the remote's OK button.
OmarchyTV loads from IIFE3's local server. The weather follows your IP location until you pick a city in
**Settings > Weather**.

To set up the PC MCP bridge (optional — adds live notifications, AI, and PC status):
configure `pcHost` in OmarchyTV Settings to `https://<laptop-IP>:8443` and run
`sudo python3 vidaa-webapp.py` on the laptop.

---

## Remote control

The VIDAA 9 remote operates as a pointer (cursor + click), not a D-pad. Arrow keys
move the on-screen cursor; they do not send keydown events to the page.

| Key | Behaviour |
|-----|-----------|
| Arrows | Move cursor — no keydown events reach OmarchyTV |
| OK / Enter | Opens the VIDAA virtual keyboard over text inputs; fires click elsewhere |
| Back | Browser back navigation — does not reach OmarchyTV as keydown |
| **Red (403)** | Keydown reaches OmarchyTV — dismisses screensaver, triggers AI Live "live" |
| **Green (404)** | Keydown reaches OmarchyTV — AI Live "replay" |
| **Yellow (405)** | Keydown reaches OmarchyTV — AI Live "skills" |
| **Blue (406)** | Keydown reaches OmarchyTV — toggle Grok Bot |
| Play / Pause | Intercepted by VIDAA |

**The colour buttons are the only discovered remote keys that reach OmarchyTV as keydown events.**
General navigation uses the cursor and click (all `onclick` handlers work normally).

---

## App launch

OmarchyTV can open web apps (Plex, Jellyfin, any app with a URL in Appinfo.json)
by navigating the browser directly. For native ROM apps (Netflix, Spotify, etc.)
it displays a brief toast — "Opening Netflix from home screen…" — then returns to
the VIDAA home screen via `history.back()`. The user then opens the app from there.
No VIDAA API exists to launch ROM apps from an IP-based browser page.

---

## Verify a change

Run the VIDAA shim tests from the repository root:

```bash
node --test vidaa/shim.test.cjs
```

Then test on a real TV. Check that the dock populates with apps, launch a web app,
confirm the screensaver dismisses with the Red button, open Grok Bot with Blue, and
verify box-drawing characters render correctly in the arcade game (indicates the
CaskaydiaMono font deployed successfully). Include the TV model, firmware, observed
limitations, and a screenshot with your contribution.

---

## Known Current limitations/issues

- **No native ROM app launch.** `vidaa://app/` URI scheme returns
  `ERR_UNKNOWN_URL_SCHEME`. `Hisense_getInstalledApps()` returns null for ROM apps.
  `omi_platform.sendPlatformMessage` is silently ignored from an IP-based origin.
  Workaround: `history.back()` returns to the VIDAA home screen.
- **No OTA self-update.** The PC plugin's `/v1/update/tv` endpoint checks for VIDAA updates but cannot
  install them. Updates require a manual re-deploy via the
  chunk-write procedure above.
- **Browser close goes to new tab, not VIDAA home.** `Hisense_CloseBrowser()` has
  two firmware bugs (inverted guard condition, array instead of object for the event
  payload). `history.back()` is the reliable alternative.
- **VIDAA home screen tile is non-functional.** The tile registered in
  `/APPS/websdk/Appinfo.json` as `http://127.0.0.1:9223/` opens in a fresh WebView
  context that the TV firewall blocks from reaching port 9223. Use the browser URL
  approach above instead.
- **Pointer-only remote.** See [Remote control](#remote-control) above. D-pad
  navigation solutions do not apply to VIDAA 9.
