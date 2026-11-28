"""Read-only views for the Omarchy bar widget (ui/Widget.qml): what the popup shows besides the TV status.

Everything here only reads what the CLI already keeps on this PC (config.json, the theme, pending agent approvals,
Claude Code's settings). Nothing leaves the PC: these dicts go to the widget over the session's stdout only.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

from . import config, theme

THEME_SWATCHES = ("background", "foreground", "accent", "red", "green", "yellow", "blue", "magenta", "cyan")


def theme_preview(cfg: dict, last_sync: str | None) -> dict | None:
    """What a theme sync would send: name, palette and the wallpaper file (shown as a thumbnail in the popup)."""
    if not theme.has_theme():
        return None
    p = theme.theme_payload(None)
    bg = theme.current_background()
    colors = p.get("colors", {})
    return {
        "name": p["name"], "mode": p["mode"], "accent": p["accent"], "accent2": p["accent2"],
        "swatches": [{"key": k, "color": colors[k]} for k in THEME_SWATCHES if k in colors],
        "background": colors.get("background"), "foreground": colors.get("foreground"),
        "wallpaper": str(bg) if bg else None,
        "synced": bool(last_sync) and last_sync == p["name"],
        "themeSync": cfg.get("themeSync", True) is not False,
        "wallpaperSync": cfg.get("wallpaperSync", True) is not False,
        "userTheme": _user_theme(p["name"]) is not None,   # only your own themes go into the TV's theme list
    }


def _user_theme(name: str | None) -> str | None:
    import re
    if name and re.fullmatch(r"[A-Za-z0-9 _.-]{1,64}", name) and \
            (Path.home() / ".config/omarchy/themes" / name / "colors.toml").is_file():
        return name
    return None


def pending_approvals(snap: dict | None) -> list[dict]:
    """Instructions from the TV that wait for the PC's OK (the same ones the desktop notification asks about)."""
    from .agents import ask as agent_ask
    d = config.STATE_DIR / agent_ask.PENDING_DIR
    if not d.is_dir():
        return []
    names = {a.get("id"): a for a in (snap or {}).get("agents", [])}
    now, out = time.time(), []
    for f in sorted(d.glob("*.json")):
        rec = config.read_json(f, None)
        if not isinstance(rec, dict) or rec.get("approved") or rec.get("expires", 0) < now:
            continue
        a = names.get(rec.get("agentId")) or {}
        out.append({"token": f.stem, "agentName": a.get("agentName") or str(rec.get("agentId", "agent"))[:24],
                    "project": a.get("project"), "text": str(rec.get("text", ""))[:160],
                    "expiresIn": int(rec.get("expires", now) - now)})
    return out[:6]


def ai_settings(cfg: dict) -> dict:
    """The switches that decide what the AI features do, as the CLI reads them (shown, not changed, by the popup,
    except the agent monitor which `omarchy-link agents enable|disable` also flips)."""
    from . import agents
    from .agents import permission
    from .agents.ask import claude_settings
    try:
        f = claude_settings()
        txt = f.read_text() if f.exists() else ""
    except OSError:
        txt = ""
    tv_approvals = ("speak" if permission.MARK + " --speak" in txt else "on") if permission.MARK in txt else "off"
    st = agents.settings(cfg)
    return {
        "monitor": bool(st["enabled"]), "monitorAgents": st.get("agents"),
        "controlFromTv": bool(cfg.get("agentControlFromTv", False)),
        "tvApprovals": tv_approvals,
        "aiCredits": cfg.get("aiCredits", True) is not False,
        "assistant": cfg.get("assistant", True) is not False,
        "agentAlerts": cfg.get("agentAlertToTv", True) is not False,
    }


def set_monitor(cfg: dict, on: bool) -> dict:
    """`omarchy-link agents enable|disable` without agent arguments."""
    from . import agents
    m = dict(agents.settings(cfg), enabled=bool(on))
    keep = ("enabled", "agents", "projects", "hideProjects", "steps", "activeMinutes", "maxAgents")
    return config.save_config({"agentMonitor": {k: v for k, v in m.items() if k in keep}})


# ------------------------------------------------------------------ LG webOS / Samsung Tizen (omarchy-tv webos-serve)
# Those TVs pair the other way round: the PC runs `omarchy-tv webos-serve` (port 8765) and the TV types this PC's
# LAN address. There is no 6-digit code and no mDNS. The popup can start that bridge (a separate tool, omarchy-tv)
# and shows the address to type; the Grok Bot ask code stays in its 0600 file and is never sent to the widget whole.
BRIDGE_PORT = 8765
ASK_CODE_FILE = Path.home() / ".config/omarchy-tv/webos-bridge.token"


def lan_address() -> str | None:
    """The address other devices on the LAN reach this PC at (no packet is sent: a UDP socket only picks a route)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()
    return ip if ip and not ip.startswith("127.") else None


def bridge_running(port: int | None = None) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port or BRIDGE_PORT}/v1/status", timeout=1.5) as r:
            return r.status == 200
    except (OSError, ValueError):
        return False


def ask_code_hint() -> str | None:
    """First 2 characters of the ask code and dots: enough to tell which code the TV has, not enough to use it."""
    try:
        t = ASK_CODE_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return (t[:2] + "•" * max(0, len(t) - 2)) if len(t) >= 8 else None


def copy_ask_code() -> bool:
    """The whole code to the clipboard (wl-copy), for typing it on the TV; it is never printed."""
    tool = shutil.which("wl-copy")
    try:
        t = ASK_CODE_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return False
    if not tool or len(t) < 8:
        return False
    subprocess.run([tool], input=t, text=True, timeout=5, check=False)
    return True


def bridge_view(owned: bool) -> dict:
    exe = shutil.which("omarchy-tv")
    return {"available": bool(exe), "running": bridge_running(), "owned": owned, "port": BRIDGE_PORT,
            "agentKey": bool(ensure_bridge_agent_token()),
            "address": lan_address(), "askCode": ask_code_hint()}


# ------------------------------------------------------------------ one-click actions (real CLI commands only)
# id -> (tool, argv, long_running). The popup can only ask for these ids; nothing else is ever run from it.
ACTIONS = {
    **{f"radio:{a}": ("link", ["radio", a], False) for a in ("now", "play", "pause", "next", "previous", "stop")},
    **{f"open:{t}": ("link", ["open", t], False) for t in ("home", "radiomarchy", "cinemarchy", "arcade", "office")},
    "page:close": ("link", ["page", "--close"], False),
    "push-ai": ("link", ["push-ai"], False),
    "push-widgets": ("link", ["push-widgets"], False),
    "screen:mirror": ("link", ["cast", "--screen", "--notify"], True),      # experimental "Schermo PC"
    "screen:extend": ("tv", ["screen", "extend"], True),                   # the TV as a second Hyprland display
    "screen:mirror-audio": ("tv", ["screen", "start", "--audio"], True),   # this screen and its sound
    "screen:stop": ("tv", ["screen", "stop"], False),
    "handoff": ("tv", ["handoff"], False),                                 # local mpv -> Cinemarchy on the TV
    "send:pick": ("tv", ["send", "--pick"], True),                         # file picker, then Cinemarchy
    "themes:push": ("tv", ["themes", "push"], False),                      # this theme into the TV's library
    "themes:push-all": ("tv", ["themes", "push", "--all"], False),
    # Cinemarchy on the TV (omarchy-tv pause | stop | ls | iptv list); pause and resume are the same play_pause key
    "media:pause": ("tv", ["pause"], False),
    "media:stop": ("tv", ["stop"], False),
    "cinemarchy:library": ("tv", ["ls"], False),
    "iptv:list": ("tv", ["iptv", "list"], False),
}
LISTING = {"cinemarchy:library", "iptv:list"}   # their whole output is shown, not just the last line


def action_argv(action_id: str, link_exe: str) -> tuple[list[str], bool]:
    if action_id not in ACTIONS:
        raise ValueError(f"unknown action {action_id[:40]}")
    tool, args, long_running = ACTIONS[action_id]
    if action_id == "themes:push":   # the theme in use, never the interactive chooser
        name = _user_theme(theme.theme_payload(None)["name"] if theme.has_theme() else None)
        if not name:
            raise ValueError("this is a built-in theme: only your own themes (~/.config/omarchy/themes) go to the TV's list")
        args = [*args, name]
    exe = link_exe if tool == "link" else shutil.which("omarchy-tv")
    if not exe:
        raise ValueError("omarchy-tv is not installed (it ships with the OmarchyTV PC tools)")
    return [exe, *args], long_running


def tools() -> dict:
    return {"omarchyTv": bool(shutil.which("omarchy-tv")), "catt": bool(shutil.which("catt")),
            "wlCopy": bool(shutil.which("wl-copy"))}


def clipboard_image() -> Path | None:
    """An image on the Wayland clipboard (a screenshot just taken), saved privately so `cast` can upload it.
    `cast --clipboard` only sends text, links and paths; this gives it the picture itself."""
    tool = shutil.which("wl-paste")
    if not tool:
        return None
    try:
        types = subprocess.run([tool, "--list-types"], capture_output=True, text=True, timeout=3).stdout.split()
    except (OSError, subprocess.SubprocessError):
        return None
    mime = next((t for t in ("image/png", "image/jpeg", "image/webp") if t in types), None)
    if not mime:
        return None
    d = config.STATE_DIR / "clipboard"
    d.mkdir(parents=True, exist_ok=True, mode=0o700)
    for old in d.glob("clipboard-*"):      # only the newest one is kept
        old.unlink(missing_ok=True)
    out = d / f"clipboard-{int(time.time())}.{mime.split('/')[1].replace('jpeg', 'jpg')}"
    try:
        data = subprocess.run([tool, "--no-newline", "--type", mime], capture_output=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    if not data:
        return None
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    return out


def grokbot_view(cfg: dict) -> dict | None:
    from . import grokbot
    try:
        b = grokbot.current(cfg)
    except (OSError, ValueError):
        return None
    return b and {k: b.get(k) for k in ("name", "shortName", "color", "fill", "mode")}


def extend_view() -> dict:
    """`omarchy-tv screen extend` keeps the virtual output's name in ~/.cache/omarchy-tv/extend-output while on."""
    base = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    try:
        name = Path(base, "omarchy-tv", "extend-output").read_text().strip()[:32]
    except OSError:
        name = ""
    return {"active": bool(name), "output": name or None}


# ------------------------------------------------------------------ photo slideshow (each photo through `cast`)
PHOTO_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic", ".avif"}


def photo_folder(path: str | None) -> Path:
    p = Path(os.path.expanduser(path or "")) if path else None
    if not p or not p.is_dir():
        xdg = subprocess.run(["xdg-user-dir", "PICTURES"], capture_output=True, text=True, timeout=3).stdout.strip() \
            if shutil.which("xdg-user-dir") else ""
        p = Path(xdg) if xdg and Path(xdg).is_dir() else Path.home() / "Pictures"
    return p


MUSIC_EXT = {".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".wav"}


def music_folder(path: str | None) -> Path:
    p = Path(os.path.expanduser(path or "")) if path else None
    if not p or not p.is_dir():
        xdg = subprocess.run(["xdg-user-dir", "MUSIC"], capture_output=True, text=True, timeout=3).stdout.strip() \
            if shutil.which("xdg-user-dir") else ""
        p = Path(xdg) if xdg and Path(xdg).is_dir() else Path.home() / "Music"
    return p


def tracks(folder: Path, limit: int = 500) -> list[Path]:
    """Audio files in the folder and one level below (an album per folder), in name order."""
    try:
        files = [f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in MUSIC_EXT]
        for d in sorted(x for x in folder.iterdir() if x.is_dir() and not x.name.startswith(".")):
            files += sorted((f for f in d.iterdir() if f.is_file() and f.suffix.lower() in MUSIC_EXT),
                            key=lambda f: f.name.lower())
    except OSError:
        return []
    return files[:limit]


def photos(folder: Path, limit: int = 500) -> list[Path]:
    try:
        files = [f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in PHOTO_EXT]
    except OSError:
        return []
    return sorted(files, key=lambda f: f.name.lower())[:limit]


EXTEND_MODES = ("1280x720@30", "1920x1080@30", "1920x1080@60", "2560x1440@30")
EXTEND_SIDES = {"right": "auto-right", "left": "auto-left", "above": "auto-up", "below": "auto-down"}


def hyprctl(*args) -> bool:
    exe = shutil.which("hyprctl")
    if not exe:
        return False
    return subprocess.run([exe, *args], capture_output=True, text=True, timeout=5).returncode == 0


# ------------------------------------------------------------------ the LG bridge's pid file
# `omarchy-tv webos-serve` keeps no pid file of its own, so the bar keeps one for the bridge it started: after a
# shell restart the popup still knows that bridge is its own and can stop it. A pid is trusted only while
# /proc/<pid>/cmdline is still `… omarchy-tv webos-serve …` of this user (no stale or recycled pid is ever killed).
BRIDGE_PID_FILE = config.STATE_DIR / "webos-bridge.pid"


def _is_bridge(pid: int) -> bool:
    try:
        st = os.stat(f"/proc/{pid}")
        cmd = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
    except OSError:
        return False
    return st.st_uid == os.getuid() and b"webos-serve" in cmd and any(x.endswith(b"omarchy-tv") for x in cmd)


def bridge_pid_save(pid: int) -> None:
    config.STATE_DIR.mkdir(parents=True, exist_ok=True)
    BRIDGE_PID_FILE.write_text(str(int(pid)) + "\n")
    BRIDGE_PID_FILE.chmod(0o600)


def bridge_pid() -> int | None:
    """The bridge the bar started earlier, if it still runs; a stale file is removed."""
    try:
        pid = int(BRIDGE_PID_FILE.read_text().strip())
    except (OSError, ValueError):
        return None
    if _is_bridge(pid):
        return pid
    BRIDGE_PID_FILE.unlink(missing_ok=True)
    return None


def bridge_pid_clear() -> None:
    BRIDGE_PID_FILE.unlink(missing_ok=True)


def bridge_agent_token() -> str | None:
    """The agents' key to the bridge (omarchy-tv keeps it 0600 next to the ask code): the same key `omarchy-tv mcp
    --bridge` uses. It is read here only to call the bridge on 127.0.0.1, never sent to the widget."""
    try:
        t = (ASK_CODE_FILE.parent / "bridge-agent-token").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return t if len(t) >= 24 else None


def bridge_call(method: str, path: str, body: dict | None = None, timeout: float = 8):
    """One call to the LG / Samsung bridge on this PC, with the agents' key (127.0.0.1 only)."""
    token = ensure_bridge_agent_token()
    if not (token and bridge_running()):
        raise ValueError("no TV: pair an Android TV, or start the LG / Samsung bridge")
    import http.client
    import json
    h = http.client.HTTPConnection("127.0.0.1", BRIDGE_PORT, timeout=timeout)
    try:
        h.request(method, path, body=json.dumps(body).encode() if body is not None else None,
                  headers={"X-Omarchy-Agent": token, "Content-Type": "text/plain"})
        r = h.getresponse()
        out = json.loads(r.read(1 << 20) or b"{}")
    except (OSError, ValueError) as e:
        raise ValueError(f"bridge: {e}"[:160]) from e
    finally:
        h.close()
    if r.status >= 400:
        raise ValueError(str(out.get("message") or out.get("error") or f"HTTP {r.status}")[:160])
    return out


def ensure_bridge_agent_token() -> str | None:
    """A bridge that never had an agent call has no agents' key yet: webos-serve makes it on the first keyed request
    (its own bridge_agent_token()), so one deliberately wrong-keyed GET makes it; the answer is a 401."""
    t = bridge_agent_token()
    if t or not bridge_running():
        return t
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{BRIDGE_PORT}/v1/live", headers={"X-Omarchy-Agent": "-"})
        urllib.request.urlopen(req, timeout=2).close()
    except (OSError, ValueError):
        pass
    return bridge_agent_token()


# ------------------------------------------------------------------ the TV's own AI features (v2.22 App API)
# Calls the paired PC may make (signed, docs/PROTOCOL.md §6) or, for LG / Samsung, the bridge with the agents' key.
# call id -> (method, path builder, body builder, where): where = "both" | "android" (no such route on the bridge).
OPEN_TARGETS = ("home", "radiomarchy", "cinemarchy", "arcade", "office", "skill", "live", "replay", "teletext", "guide")
TT_COLORS = ("white", "red", "green", "yellow", "blue", "magenta", "cyan")
HA_DOMAINS = ("light", "scene", "script", "switch", "automation", "fan", "input_boolean")
AMBILIGHT_MODES = ("off", "theme", "hybrid", "video", "cinema")
PROG_RE = r"p\d{1,6}"
STUDIO_READS = ("teletext", "guide", "live", "shift", "briefing", "skills", "scenes", "pages", "radio")


def _id(v, pattern: str, what: str) -> str:
    import re
    v = str(v or "")
    if not re.fullmatch(pattern, v):
        raise ValueError(f"bad {what}")
    return v


def _page(v, lo: int = 101, hi: int = 899) -> int:
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise ValueError(f"page {lo}-{hi}") from None
    if not lo <= n <= hi:
        raise ValueError(f"page {lo}-{hi}")
    return n


def teletext_lines(text: str, color: str = "white") -> list[dict]:
    """The popup's text box as a Televideo page: up to 22 lines of 40 characters (longer lines are wrapped)."""
    import textwrap
    if color not in TT_COLORS:
        raise ValueError("colour must be " + ", ".join(TT_COLORS))
    out = []
    for raw in str(text or "").replace("\r", "").split("\n"):
        out += textwrap.wrap(raw, 40) or [""]
    while out and not out[-1].strip():
        out.pop()
    if not out:
        raise ValueError("an empty page")
    if len(out) > 22:
        raise ValueError("22 lines at most")
    return [{"text": x, "color": color} for x in out]


def tv_call(call: str, a: dict) -> tuple[str, str, dict | None, str]:
    """(method, path, body, where) for one whitelisted call; anything else is refused."""
    a = a or {}
    if call == "open":
        t = str(a.get("target", ""))
        if t not in OPEN_TARGETS:
            raise ValueError("unknown place")
        return "POST", "/v1/open", {"target": t}, "android"
    if call in ("teletext", "guide", "live", "shift", "briefing", "skills", "pages", "radio"):
        return "GET", f"/v1/{call}", None, "android" if call in ("pages", "radio") else "both"
    if call == "scenes":
        return "GET", "/v1/scenes", None, "android"
    if call == "teletext.get":
        return "GET", f"/v1/teletext/{_page(a.get('page'), 100)}", None, "both"
    if call == "teletext.publish":
        title = " ".join(str(a.get("title", "")).split())[:32]
        if not title:
            raise ValueError("a title")
        return "PUT", f"/v1/teletext/{_page(a.get('page'))}", \
            {"title": title, "lines": teletext_lines(a.get("text", ""), str(a.get("color") or "white"))}, "both"
    if call == "teletext.remove":
        return "DELETE", f"/v1/teletext/{_page(a.get('page'))}", None, "both"
    if call == "guide.add":
        title = " ".join(str(a.get("title", "")).split())[:60]
        if not title:
            raise ValueError("a title")
        body = {"title": title, "from": "Omarchy bar"}
        if a.get("start"):
            body["start"] = _id(a["start"], r"[0-2]\d:[0-5]\d", "time (HH:MM)")
        return "POST", "/v1/guide", body, "both"
    if call == "guide.update":
        st = str(a.get("state", ""))
        if st not in ("on_air", "done", "failed", "cancelled"):
            raise ValueError("bad state")
        return "POST", f"/v1/guide/{_id(a.get('id'), PROG_RE, 'programme')}", {"state": st}, "both"
    if call == "guide.remove":
        return "DELETE", f"/v1/guide/{_id(a.get('id'), PROG_RE, 'programme')}", None, "both"
    if call == "debate.start":   # agents answer it; only the TV picks the winner
        topic = " ".join(str(a.get("topic", "")).split())[:160]
        if not topic:
            raise ValueError("a topic")
        return "POST", "/v1/debate", {"topic": topic}, "both"
    if call == "debate.get":
        return "GET", f"/v1/debate/{_id(a.get('id'), r'd[0-9]{1,6}', 'debate')}", None, "both"
    if call == "shift.end":
        return "POST", "/v1/shift/end", {}, "both"
    if call == "briefing.show":
        return "POST", "/v1/briefing/show", {}, "both"
    if call in ("skills.install", "skills.remove"):
        sid = _id(a.get("id"), r"[a-z0-9][a-z0-9-]{0,39}", "skill")
        return ("POST", f"/v1/skills/{sid}/install", {}, "both") if call == "skills.install" \
            else ("DELETE", f"/v1/skills/{sid}", None, "both")
    if call == "scene.run":
        name = str(a.get("name", ""))[:40]
        if not name:
            raise ValueError("a scene")
        return "POST", "/v1/scene/run", {"name": name}, "android"
    if call in ("pages.show", "pages.remove"):
        pid = _id(a.get("id"), r"[a-z0-9-]{1,40}", "page")
        return ("POST", f"/v1/pages/{pid}/show", {}, "android") if call == "pages.show" \
            else ("DELETE", f"/v1/pages/{pid}", None, "android")
    if call == "ha.status":
        return "GET", "/v1/ha/status", None, "android"
    if call == "ha.states":
        dom = str(a.get("domain", "light"))
        if dom not in HA_DOMAINS:
            raise ValueError("bad domain")
        return "GET", f"/v1/ha/states?domain={dom}", None, "android"
    if call == "ha.run":
        return "POST", "/v1/ha/run", {"entity_id": _id(a.get("entity_id"), r"[a-z_]{1,32}\.[a-z0-9_]{1,64}", "entity")}, "android"
    raise ValueError(f"unknown call {call[:40]}")


def ambilight_view(tv_config: dict) -> dict:
    """Ambilight as the TV keeps it in omarchytv.json (mode, brightness, a WLED / Hyperion host). The Hue and Home
    Assistant lights hub lives in the TV's private store: only the TV's own Settings change it."""
    mode = str(tv_config.get("ambilight_mode", tv_config.get("ambilightMode", "off")))
    return {"mode": mode if mode in AMBILIGHT_MODES else "off",
            "brightness": max(0, min(100, int(tv_config.get("ambilight_brightness", 70) or 0))),
            "host": bool(str(tv_config.get("ambilight_host", tv_config.get("ambilightHost", ""))).strip()),
            "philips": bool(str(tv_config.get("ambilight_tv_ip", "")).strip())}   # a Philips TV's own LEDs (JointSpace)


def ambilight_patch(tv_config: dict, mode: str | None, brightness) -> dict:
    """omarchytv.json with only the Ambilight keys changed (the TV keeps its own `link` on PUT /v1/config)."""
    out = {k: v for k, v in tv_config.items() if k != "link"}
    if mode is not None:
        if mode not in AMBILIGHT_MODES:
            raise ValueError("mode must be " + ", ".join(AMBILIGHT_MODES))
        out["ambilight_mode"] = mode
        out.pop("ambilightMode", None)
    if brightness is not None:
        b = int(brightness)
        if not 0 <= b <= 100:
            raise ValueError("brightness 0-100")
        out["ambilight_brightness"] = b
    return out


# ------------------------------------------------------------------ PC-side tools the CLI has (argv only, checked)
def tool_argv(tool: str, a: dict) -> list[str]:
    """omarchy-link arguments for one popup tool. User text is passed as one argv item, never through a shell."""
    a = a or {}

    def text(k, n):
        v = " ".join(str(a.get(k, "")).split()).lstrip("-").strip()[:n]   # never read as an option
        if not v:
            raise ValueError(f"{k} is empty")
        return v
    if tool == "remind":
        when = _id(str(a.get("when", "")).strip(), r"(\d{1,4}[smh]?(\d{1,2}m)?|[0-2]?\d:[0-5]\d)", "time (10m, 1h30m, HH:MM)")
        return ["remind", when, text("text", 200)]
    if tool == "remind.cancel":
        return ["remind", "cancel", _id(a.get("id"), r"[0-9a-f]{6}", "reminder")]
    if tool == "room.post":
        return ["room", "post", _id(a.get("room"), r"[A-Za-z0-9 _.-]{1,24}", "room"), text("text", 300), "--from", "Omarchy bar"]
    if tool == "room.clear":
        return ["room", "clear", _id(a.get("room"), r"[A-Za-z0-9 _.-]{1,24}", "room")]
    if tool == "prompt.set":
        user = _id(a.get("user"), r"[A-Za-z0-9_.-]{1,24}", "user")
        host = str(a.get("host") or "").strip()
        return ["prompt", "set", user] + ([_id(host, r"[A-Za-z0-9_.-]{1,32}", "host")] if host else []) + ["--now"]
    if tool == "prompt.clear":
        return ["prompt", "clear"]
    if tool == "approvals":
        m = str(a.get("mode", ""))
        if m not in ("on", "off", "speak"):
            raise ValueError("on, off or speak")
        return ["agents", "approvals", "off"] if m == "off" else ["agents", "approvals", "on"] + (["--speak"] if m == "speak" else [])
    if tool == "hooks":
        return ["agents", "hooks", "remove" if a.get("remove") else "install"]
    if tool == "providers.push":
        return ["ai", "providers-push"]
    if tool == "office.push":
        return ["office", "push"]
    if tool == "desktop":
        return ["desktop"] + (["--remove"] if a.get("remove") else [])
    if tool == "backup":
        return ["tv", "backup", str(Path.home() / "omarchytv-backup.json")]   # one fixed file, never a path from the popup
    if tool == "keepalive":
        m = str(a.get("mode", "auto"))
        if m not in ("auto", "on", "off"):
            raise ValueError("auto, on or off")
        return ["tv", "keepalive", m]
    raise ValueError(f"unknown tool {tool[:40]}")


def extras_view(cfg: dict) -> dict:
    """What the popup's Tools show: reminders, rooms, the TV prompt, X for the Living screensaver, the Office."""
    from . import living, office, remind, rooms, sync
    out = {}
    try:
        out["reminders"] = remind.listing()[:8]
    except (OSError, ValueError, subprocess.SubprocessError):
        out["reminders"] = []
    try:
        out["rooms"] = [{"name": k, "messages": len(v.get("msgs", []))} for k, v in rooms.load().items()][:8]
    except (OSError, ValueError, AttributeError):
        out["rooms"] = []
    out["prompt"] = sync.prompt_of(cfg) or None
    try:
        d = living.x_load()
        out["x"] = {"configured": bool(d.get("bearer")), "username": d.get("username"),
                    "spent": living.x_spent(d), "limit": cfg.get("xMonthlyUsd", 1.0), "enabled": cfg.get("xApi", True) is not False}
    except (OSError, ValueError):
        out["x"] = {"configured": False}
    try:
        out["office"] = [{k: b.get(k) for k in ("name", "provider", "role")} for b in office.bots()][:8]
    except (OSError, ValueError):
        out["office"] = []
    out["clis"] = installed_ais()
    return out


AI_CLIS = ("claude", "codex", "grok", "grok-bot", "hermes", "gemini", "ollama")


def installed_ais() -> dict:
    """Which AI tools are installed and signed in here (clis.detect: binaries and sign-in files that exist, never
    read; cached 5 min). Only booleans reach the widget."""
    from . import clis
    out = {}
    for name in AI_CLIS:
        try:
            out[name] = clis.detect(name) is not None
        except (OSError, ValueError, subprocess.SubprocessError):
            out[name] = False
    return out


def channel_body(req: dict) -> dict:
    """v2.23 POST /v1/tv/channel: exactly one of id (an int), number ("5", "5-1", "5.1") or step (1 or -1)."""
    given = [k for k in ("id", "number", "step") if req.get(k) not in (None, "")]
    if len(given) != 1:
        raise ValueError("one of id, number or step")
    k = given[0]
    v = req[k]
    if k == "id":
        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
            raise ValueError("id: a channel id")
        return {"id": v}
    if k == "step":
        if v not in (1, -1) or isinstance(v, bool):
            raise ValueError("step: 1 or -1")
        return {"step": v}
    n = str(v).strip()
    import re
    if not re.fullmatch(r"[0-9]{1,5}([.-][0-9]{1,3})?", n):
        raise ValueError("number: like 5 or 5-1")
    return {"number": n}

