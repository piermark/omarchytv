"""LAN HTTP bridge for OmarchyTV on LG webOS (`omarchy-tv webos-serve`).

Since LG webOS TVs run a sandboxed Chromium web app without Android's mutual-TLS daemon or ADB,
this lightweight stdlib HTTP server exposes live Omarchy PC stats, active theme/palette, user themes,
AI credit balances, and desktop wallpaper over LAN HTTP with CORS enabled:
  GET /v1/status (or /status.json) -> JSON {host, kernel, cpu, ram, uptimeSec, theme, palette, ai, deploys, nowPlaying, hasWallpaper}
  GET /v1/themes                   -> JSON {"themes": [...]}
  GET /v1/wallpaper                -> active desktop wallpaper image (webp/png/jpg)
  GET /v1/grokbot                  -> JSON {available, bot, roster, dispatch, version}: @tcballard's Grok Bot
                                      Desktop (Agent Desktop) v0.3.3 as omarchy-link's bridge sees it (no secrets)
  GET /v1/office                   -> JSON {bots, usage?, providers_usage?, source}: GrokBot Office (2.20), what omarchy-tv office push saved,
                                      else the Agent Desktop roster (names and colours, never usage numbers).
  POST /v1/office/hire             -> same token as /v1/ai/ask; {name, provider: claude|chatgpt|gemini|hermes|ollama, role?, description?}:
                                      hire a bot on this PC (omarchy-link office) -> {ok, bot, office} or {ok:false, error, message}
  POST /v1/grokbot/ask             -> {text, bot?} with header X-Omarchy-Token: the ask code printed when the
                                      bridge starts (~/.config/omarchy-tv/webos-bridge.token, mode 0600).
                                      Answers like omarchy-link's grokbot_answer {bot, text, mode, links, note?}.
  POST /v1/grokbot/sync            -> same token; runs his bin/grokbot-sync and returns the new roster.
  POST /v1/ai/providers            -> same token; {providers:[{id,name,kind,model}], default}: the AI agents signed
                                      in on the PC (Claude, Codex, Grok, Grok Bot, Hermes, Gemini, ollama, APIs),
                                      exactly the list Android's Grok Bot TUI gets over omarchy-link.
  POST /v1/ai/ask                  -> same token; {text, provider?, session?, lang?} -> {text, provider, model, session}
  POST /v1/theme/set               -> same token; {name}: reverse theme sync, the TV picked a theme and the PC follows
                                      (omarchy-theme-set, installed themes only, themeFromTv in omarchy-link's config)
                                      -> {result: ok|same|unknown|busy|failed}
  POST /v1/update/tv               -> same token; {action: check|install, platform: webos|tizen, version, want?}:
                                      "Update via PC" (tvupdate.py): newest official release for that TV, checked,
                                      installed with ares-install / your Samsung profile + tizen install
                                      (updateFromTv in omarchy-link's config) -> {current, latest} | {result}
  POST /v1/power                   -> same token; {state: standby|on}: TV and PC power together (omarchy-link
                                      power.py: suspend after powerGraceS, cancelled when the TV comes back)
  POST /v1/pulse                   -> same token; this PC's Omarchy Pulse state for the TV's Pulse screensaver
                                      (private panels, calendar titles, device names removed), 404 if Pulse is off
  POST /v1/living                  -> same token; {notes, github, x: off|notify|api}: the Living screensaver asks
                                      while it runs (every few seconds) -> {github, notes, x, xMode, xError?}
                                      (omarchy-link living.py; notifications only when asked, never stored)
  GET /v1/media/list?path=<root/sub>  -> same token as a header; Cinemarchy browses the PC's own folders (XDG
                                   Videos, Music, Pictures, Download, ~/Movies; omarchy-link media.py), read-only;
                                   each file carries a signed "url" (and "subUrl" for a film.srt/.vtt next to it).
  GET /v1/media/f/<sig>/<path>     -> the file, with Range (seek), for the TV's own player; sig = HMAC of the path
                                   with the ask code, so only URLs from an authorised listing work.
  GET /v1/media/s/<sig>/<path>     -> the subtitle as WebVTT (an .srt converted on the fly).
                                   These media routes are plain HTTP on the LAN (an LG/Samsung TV cannot do
                                   Omarchy Link's encryption), so they answer 403 "plaintext_off" unless the PC
                                   user turned on "castServe": true in omarchy-link's config.json (off by default).
  GET /v1/status also carries "liftoff": a running/just finished build or update (omarchy-link liftoff) or null.
"""
from __future__ import annotations

import json
import re
import urllib.parse
import os
import platform
import shutil
import socket
import subprocess
import time
import hashlib
import hmac
import ipaddress
import secrets
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from . import VERSION, agent_inbox, themes, ui

AI_CFG = Path.home() / ".config/omarchy-link/ai.json"
LINK_CFG = Path.home() / ".config/omarchy-link/config.json"

_last_cpu: tuple[int, int] | None = None

TOKEN_FILE = Path.home() / ".config/omarchy-tv/webos-bridge.token"
ASK_GAP_S = 3.0            # one question every 3 seconds, like the Android link
_ask_lock = threading.Lock()
_last_ask = 0.0


def bridge_token() -> str:
    """The ask code the TV must send (X-Omarchy-Token). Created once, 8 characters, file mode 0600."""
    try:
        t = TOKEN_FILE.read_text(encoding="utf-8").strip()
        if len(t) >= 8:
            return t
    except OSError:
        pass
    t = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(TOKEN_FILE), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(t + "\n")
    return t


AGENT_TOKEN_FILE = TOKEN_FILE.with_name("bridge-agent-token")


def bridge_agent_token() -> str:
    """v2.21 the agents' key to the inbox (notify, page, ask), not the TV's ask code: an agent cannot answer its own
    question, only the TV can. 32 characters, file mode 0600, next to the ask code; read by omarchy-tv on this PC."""
    try:
        t = AGENT_TOKEN_FILE.read_text(encoding="utf-8").strip()
        if len(t) >= 24:
            return t
    except OSError:
        pass
    t = secrets.token_urlsafe(24)
    AGENT_TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(AGENT_TOKEN_FILE), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(t + "\n")
    return t


def _link_theme():
    try:
        from omarchy_link import theme   # noqa: PLC0415 (optional: omarchy-link may not be installed)
        return theme
    except Exception:
        return None


def _link_mod(name: str):
    try:
        return __import__(f"omarchy_link.{name}", fromlist=[name])   # optional: omarchy-link may not be installed
    except Exception:
        return None


def _plain_media_allowed() -> bool:
    """The PC user's one switch for unencrypted serving ("castServe": true in omarchy-link's config.json). Fails closed."""
    cast, cfg = _link_mod("cast"), _link_mod("config")
    try:
        return bool(cast and cfg and cast.plaintext_allowed(cfg.load_config()))
    except Exception:
        return False


PLAIN_OFF = ("This PC does not stream media to LG/Samsung TVs: that is plain HTTP on the LAN (unencrypted) and is off. "
             "Allow it with \"castServe\": true in omarchy-link's config.json.")


def _liftoff_public():
    lo = _link_mod("liftoff")
    try:
        return lo.public(lo.read_state()) if lo else None
    except Exception:
        return None


class _NoTracker:
    """Without omarchy-link the update still runs; there is just no countdown to show."""

    def __init__(self, *a):
        pass

    def stage(self, *a, **k):
        pass

    def done(self, *a, **k):
        pass


_living_obj = None
_living_lock = threading.Lock()


def _living_collector():
    """omarchy-link's Living feed collector for this bridge process (lazy: nothing runs until a TV asks)."""
    global _living_obj
    mod = _link_mod("living")
    if not mod:
        return None
    with _living_lock:
        if _living_obj is None:
            _living_obj = mod.Living(link_cfg, lambda m: ui.say(m))
        return _living_obj


def _tracker(kind: str, name: str):
    lo = _link_mod("liftoff")
    return lo.Tracker(kind, name, 90) if lo else _NoTracker()


def _grokbot():
    try:
        from omarchy_link import grokbot   # noqa: PLC0415 (optional: omarchy-link may not be installed)
        return grokbot
    except Exception:
        return None


_assistant_obj = None
_assistant_lock = threading.Lock()


def _assistant():
    """omarchy-link's Assistant (the same agent runner Android's TUI uses), or None if omarchy-link is missing."""
    global _assistant_obj
    with _assistant_lock:
        if _assistant_obj is None:
            try:
                from omarchy_link import assistant   # noqa: PLC0415 (optional)
                _assistant_obj = (assistant, assistant.Assistant())
            except Exception:
                return None
        return _assistant_obj


def link_cfg() -> dict:
    try:
        d = json.loads(LINK_CFG.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def build_office_payload() -> dict:
    from omarchy_tv import office   # noqa: PLC0415
    roster = None
    if office.load() is None:
        try:
            g = build_grokbot_payload()
            roster = g.get("roster") if g.get("available") else None
        except Exception:
            roster = None
    return office.payload(roster)


def build_grokbot_payload() -> dict:
    g = _grokbot()
    if not g:
        return {"available": False, "reason": "omarchy-link is not installed"}
    cfg = link_cfg()
    cur = g.current(cfg)
    if not cur:
        return {"available": False, "reason": "Agent Desktop (Grok Bot Desktop Companion) is not installed on this PC"}
    roster = []
    for b in g.roster(cfg)[:40]:
        c = g.color_name(b.get("avatarColor"))
        roster.append({"id": g.plain(b.get("id"), 80), "name": g.plain(b.get("name"), 40),
                       "shortName": g.plain(b.get("shortName") or b.get("name"), 24),
                       "avatarShape": g.avatar_shape(b.get("avatarShape")), "color": c, "fill": g.PALETTE[c]})
    return {"available": True, "bot": cur, "roster": roster, "dispatch": cur.get("dispatch"),
            "version": cur.get("version"), "source": g.UPSTREAM, "ref": g.UPSTREAM_REF}


def cpu_percent() -> int:
    global _last_cpu
    try:
        for _ in range(2 if _last_cpu is None else 1):
            f = [int(x) for x in Path("/proc/stat").read_text().split("\n", 1)[0].split()[1:]]
            idle, total = f[3] + (f[4] if len(f) > 4 else 0), sum(f)
            prev, _last_cpu = _last_cpu, (idle, total)
            if prev and total > prev[1]:
                return max(0, min(100, round(100 * (1 - (idle - prev[0]) / (total - prev[1])))))
            time.sleep(0.05)
    except (OSError, ValueError):
        pass
    return 0


def ram_percent() -> int:
    try:
        m = {l.split(":")[0]: int(l.split()[1]) for l in Path("/proc/meminfo").read_text().splitlines() if ":" in l}
        return max(0, min(100, round(100 * (1 - m["MemAvailable"] / m["MemTotal"]))))
    except (OSError, KeyError, ValueError, ZeroDivisionError, IndexError):
        return 0


def uptime_seconds() -> int:
    try:
        return int(float(Path("/proc/uptime").read_text().split()[0]))
    except (OSError, ValueError, IndexError):
        return 0


def _current_dirs() -> list[Path]:
    """omarchy-theme-set writes the live theme under the state dir. The config path is the older location."""
    home = Path.home()
    return [
        home / ".local/state/omarchy/current",
        home / ".config/omarchy/current",
    ]


def current_theme_name() -> str:
    for root in _current_dirs():
        for p in (root / "theme.name", root / "theme"):
            try:
                if p.is_symlink():
                    return Path(os.readlink(p)).name
                if p.is_file():
                    return p.read_text().strip() or "tokyo-night"
            except OSError:
                pass
    return "tokyo-night"


def current_wallpaper_path() -> Path | None:
    for root in _current_dirs():
        bg = root / "background"
        try:
            real = Path(os.path.realpath(bg))
            if real.is_file():
                return real
        except OSError:
            pass
    return None


THEME_SCHEMA = "omarchytv-theme/1"
_TN = {"background": "#1a1b26", "foreground": "#a9b1d6", "accent": "#7aa2f7", "accent2": "#bb9af7"}
_wp_cache: dict = {}


def current_theme_dir() -> Path | None:
    """The live theme folder (colors.toml, light.mode): state dir first, then the older config path."""
    for root in _current_dirs():
        d = root / "theme"
        try:
            if (d / "colors.toml").is_file():
                return d
        except OSError:
            pass
    return None


def _image_type(data: bytes, name: str = "") -> str:
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:4] == b"\x89PNG":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    ext = Path(name).suffix.lower()
    return "image/webp" if ext == ".webp" else ("image/png" if ext == ".png" else "image/jpeg")


def theme_wallpaper() -> tuple[bytes, str, str] | None:
    """(bytes, type, sha256) of the live wallpaper, hashed once per file change."""
    wp = current_wallpaper_path()
    if not wp:
        return None
    try:
        st = wp.stat()
        if st.st_size > 32 * 1024 * 1024:
            return None
        key = (str(wp), st.st_mtime_ns, st.st_size)
        hit = _wp_cache.get("wp")
        if hit and hit[0] == key:
            return hit[1]
        data = wp.read_bytes()
    except OSError:
        return None
    val = (data, _image_type(data, wp.name), hashlib.sha256(data).hexdigest())
    _wp_cache["wp"] = (key, val)
    return val


def build_theme_payload() -> dict:
    """GET /v1/theme: the same schema the TV serves (PROTOCOL.md 6.x), read from the live Omarchy theme."""
    d = current_theme_dir()
    c: dict = {}
    if d:
        try:
            c = themes.parse_colors((d / "colors.toml").read_text())
        except OSError:
            c = {}
    colors = dict(c)
    for k in ("background", "foreground"):
        colors.setdefault(k, _TN[k])
    accent = c.get("accent") or c.get("color4") or _TN["accent"]
    wp = theme_wallpaper()
    return {
        "schema": THEME_SCHEMA,
        "name": current_theme_name(),
        "mode": "light" if d and (d / "light.mode").exists() else "dark",
        "source": "omarchy-pc",
        "background": colors["background"],
        "foreground": colors["foreground"],
        "accent": accent,
        "accent2": c.get("color5") or accent,
        "colors": colors,
        "wallpaper": {"url": "/v1/theme/wallpaper", "type": wp[1], "sha256": wp[2], "bytes": len(wp[0])} if wp else None,
    }


def now_playing() -> dict | None:
    if not shutil.which("playerctl"):
        return None
    try:
        r = subprocess.run(["playerctl", "metadata", "--format", "{{status}}\t{{artist}}\t{{title}}"],
                           capture_output=True, text=True, timeout=2)
        parts = r.stdout.strip().split("\t")
        if r.returncode == 0 and len(parts) >= 3 and parts[0] == "Playing" and parts[2]:
            return {"artist": parts[1][:64], "title": parts[2][:96]}
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def read_ai_credits() -> dict:
    try:
        if AI_CFG.is_file():
            data = json.loads(AI_CFG.read_text())
            if isinstance(data, dict):
                return data
    except (OSError, ValueError):
        pass
    return {"claude": "24.80", "openai": "51.20", "xai": "110.00"}


def ai_meter() -> list:
    """Rows from omarchy-link. A manual ai.json wins inside collect().

    With no file, the collector mirrors the Omarchy Agents bar
    (~/.local/state/omarchy/agents/usage/). Old TV builds ignore this list.
    """
    try:
        from omarchy_link.ai import collect
        data = collect()
        rows = data.get("ai") if isinstance(data, dict) else None
        return rows if isinstance(rows, list) else []
    except Exception:
        return []


def build_status_payload() -> dict:
    ai = read_ai_credits()
    wp = current_wallpaper_path()
    return {
        "version": VERSION,
        "host": socket.gethostname(),
        "kernel": f"Linux {platform.release()}",
        "cpu": cpu_percent(),
        "ram": ram_percent(),
        "uptimeSec": uptime_seconds(),
        "theme": current_theme_name(),
        "palette": ui.colors(),
        "claude": str(ai.get("claude", "24.80")),
        "openai": str(ai.get("openai", "51.20")),
        "xai": str(ai.get("xai", "110.00")),
        "ai": ai_meter(),
        "nowPlaying": now_playing(),
        "hasWallpaper": wp is not None,
        "deploy": "omarchytv-webos 2.11.0-testing ✓",
        "liftoff": _liftoff_public(),
    }


def build_themes_payload() -> dict:
    out = []
    for t in themes.user_themes(include_bundled=True):
        try:
            out.append({"name": themes.tv_name(t.name), "theme": themes.theme_json(t), "backgrounds": len(t.backgrounds)})
        except Exception:
            pass
    return {"themes": out}


_home_store = None
_home_shown = 0   # the widget page the TV shows now (POST /v1/home/shown); 0: the classic Home


def home_store():
    """v2.22 #157-#159 the widgets and pages of an LG / Samsung TV, kept by this bridge (home_grid)."""
    global _home_store
    if _home_store is None:
        from .home_grid import Store
        _home_store = Store()
    return _home_store


class WebOSHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send_json(self, data: dict, status: int = 200):
        raw = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self._cors()
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Omarchy-Token")   # Chrome 38 has no "*"
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self):
        if not self._origin_gate():
            return
        self.send_response(204)
        self._cors()
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Omarchy-Token, X-Omarchy-Agent, If-None-Match")   # Chrome 38 has no "*"
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.end_headers()

    def _origin(self) -> str | None:
        return self.headers.get("Origin")

    def _cors(self) -> None:
        """2.23.3: the caller's own origin, only when origin_ok() allows it (never "*"); nothing without an Origin."""
        o = self._origin()
        if o is not None and origin_ok(o):
            self.send_header("Access-Control-Allow-Origin", o)
            self.send_header("Vary", "Origin")

    def _origin_gate(self) -> bool:
        """A browser page from anywhere else (a public website open on a PC of the LAN) gets 403 on every route, not
        just no CORS: a "simple" POST would otherwise still reach the handler, unread. True when the request may go on."""
        o = self._origin()
        if o is None or origin_ok(o):
            return True
        raw = b'{"error":"forbidden_origin"}'
        self.send_response(403)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(raw)
        return False

    def _authorized(self) -> bool:
        got = (self.headers.get("X-Omarchy-Token") or "").strip().upper()
        return bool(got) and hmac.compare_digest(got.encode(), bridge_token().upper().encode())

    def _agent_authorized(self) -> bool:
        got = (self.headers.get("X-Omarchy-Agent") or "").strip()
        return bool(got) and hmac.compare_digest(got.encode(), bridge_agent_token().encode())

    def _peer_ok(self) -> bool:
        """v2.21 inbox routes: loopback, a private LAN address, or the tailnet when omarchy-link's switch is on."""
        from .agent_inbox import peer_ok
        return peer_ok(self.client_address[0])

    def do_POST(self):
        if not self._origin_gate():
            return
        global _last_ask
        if self._home_route("POST") or self._ai_route("POST"):
            return
        path = self.path.split("?", 1)[0]
        if path not in ("/v1/grokbot/ask", "/v1/grokbot/sync", "/v1/ai/providers", "/v1/ai/ask", "/v1/theme/set",
                        "/v1/update/tv", "/v1/power", "/v1/living", "/v1/pulse", "/v1/office/hire",
                        "/v1/notify", "/v1/page", "/v1/ask") and not re.fullmatch(r"/v1/ask/[0-9a-f]{16}", path):
            self._send_json({"error": "not found"}, 404)
            return
        agent_route = path in ("/v1/notify", "/v1/page", "/v1/ask")
        if agent_route or path.startswith("/v1/ask/"):
            if not self._peer_ok():
                self._send_json({"error": "not_lan"}, 403)
                return
            if not (self._agent_authorized() if agent_route else self._authorized()):   # only the TV answers
                self._send_json({"error": "unauthorized", "message": "wrong or missing key"}, 401)
                return
        elif not self._authorized():
            self._send_json({"error": "unauthorized", "message": "wrong or missing ask code"}, 401)
            return
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if n < 0 or n > 8192:
            self._send_json({"error": "bad_request"}, 400)
            return
        try:
            body = json.loads(self.rfile.read(n).decode("utf-8") or "{}") if n else {}
        except (ValueError, UnicodeDecodeError):
            body = None
        if not isinstance(body, dict):
            self._send_json({"error": "bad_request"}, 400)
            return
        if path in ("/v1/notify", "/v1/page", "/v1/ask") or path.startswith("/v1/ask/"):
            self._agent_post(path, body)
            return
        if path.startswith("/v1/ai/"):
            self._ai(path, body)
            return
        if path == "/v1/theme/set":
            self._theme_set(body)
            return
        if path == "/v1/office/hire":
            self._office_hire(body)
            return
        if path == "/v1/update/tv":
            self._update_tv(body)
            return
        if path == "/v1/power":
            self._power(body)
            return
        if path == "/v1/living":
            self._living(body)
            return
        if path == "/v1/pulse":   # 2.15 Pulse on the TV: this PC's Pulse state, private parts removed
            ps = _link_mod("pulse_state")
            st = ps.read() if ps else None
            self._send_json(st if st else {"error": "pulse_off"}, 200 if st else 404)
            return
        g = _grokbot()
        if not g:
            self._send_json({"error": "not_installed", "message": "omarchy-link is not installed"}, 503)
            return
        with _ask_lock:
            now = time.monotonic()
            if now - _last_ask < ASK_GAP_S:
                self._send_json({"error": "busy", "message": "one question every 3 seconds"}, 429)
                return
            _last_ask = now
        cfg = link_cfg()
        try:
            if path == "/v1/grokbot/sync":
                res = g.sync_roster(cfg)
                self._send_json({**res, **build_grokbot_payload()})
            else:
                bot = body.get("bot")
                self._send_json(g.ask(cfg, body.get("text"), str(bot) if bot else None))
        except g.GrokbotError as e:
            self._send_json({"error": e.code, "message": str(e)[:200]}, 400 if e.code in ("empty", "unknown_bot") else 502)

    def _theme_set(self, body: dict) -> None:
        th = _link_theme()
        if not th:
            self._send_json({"error": "not_installed", "message": "omarchy-link is not installed"}, 503)
            return
        if link_cfg().get("themeFromTv", True) is False:
            self._send_json({"error": "disabled", "message": "themeFromTv is off on the PC"}, 403)
            return
        res = th.set_theme(body.get("name"))
        code = {"ok": 200, "same": 200, "unknown": 404, "busy": 429}.get(res, 502)
        self._send_json({"result": res}, code)

    def _update_tv(self, body: dict) -> None:
        from . import tvupdate   # noqa: PLC0415
        cfg = link_cfg()
        if cfg.get("updateFromTv", True) is False:
            self._send_json({"error": "disabled", "message": "updateFromTv is off on the PC"}, 403)
            return
        plat, cur = str(body.get("platform", "")), str(body.get("version", ""))[:32]
        try:
            if body.get("action") == "install":
                res = tvupdate.start(plat, cur, str(body.get("want", ""))[:32], self.client_address[0], cfg, _tracker)
                self._send_json({"result": res}, 409 if res == "busy" else 200)
            else:
                self._send_json(tvupdate.check(plat, cur))
        except tvupdate.UpdateError as e:
            bad = e.code in ("bad_platform", "bad_request", "changed")
            self._send_json({"error": e.code, "message": str(e)[:200]}, 400 if bad else 502)

    def _living(self, body: dict) -> None:
        lv = _living_collector()
        if not lv:
            self._send_json({"error": "not_installed", "message": "omarchy-link is not installed"}, 503)
            return
        if link_cfg().get("livingToTv", True) is False:
            self._send_json({"error": "disabled", "message": "livingToTv is off on the PC"}, 403)
            return
        lv.set_prefs(body)
        lv.touch()
        self._send_json(lv.payload())

    def _power(self, body: dict) -> None:
        pw = _link_mod("power")
        if not pw:
            self._send_json({"error": "not_installed", "message": "omarchy-link is not installed"}, 503)
            return
        self._send_json({"result": pw.tv_power(body.get("state"), link_cfg(), lambda m: ui.say(m))})

    def _office_hire(self, body: dict) -> None:
        """2.20 GrokBot Office: hire a Claude / ChatGPT bot on this PC (omarchy-link office). The key stays here and is
        checked with the provider first; the answer says what really happened."""
        global _last_ask
        lo = _link_mod("office")
        if not lo:
            self._send_json({"error": "not_installed", "message": "omarchy-link is not installed on the PC"}, 503)
            return
        if link_cfg().get("assistant", True) is False:
            self._send_json({"error": "disabled", "message": "the assistant is off on the PC"}, 403)
            return
        with _ask_lock:
            now = time.monotonic()
            if now - _last_ask < ASK_GAP_S:
                self._send_json({"error": "busy", "message": "one request every 3 seconds"}, 429)
                return
            _last_ask = now
        try:
            bot = lo.hire(body.get("name"), body.get("provider"), body.get("role") or "", body.get("description") or "")
        except lo.HireError as e:
            self._send_json({"ok": False, "error": e.code, "message": str(e)[:200]}, 400 if e.code in ("bad_request", "bad_provider", "exists", "full") else 502)
            return
        except (OSError, ValueError) as e:
            self._send_json({"ok": False, "error": "pc_error", "message": str(e)[:200]}, 500)
            return
        self._send_json({"ok": True, "bot": bot, "office": build_office_payload()})

    def _ai(self, path: str, body: dict) -> None:
        a = _assistant()
        if not a:
            self._send_json({"error": "not_installed", "message": "omarchy-link is not installed"}, 503)
            return
        mod, asst = a
        if link_cfg().get("assistant", True) is False:
            self._send_json({"error": "disabled", "message": "the assistant is off on the PC"}, 403)
            return
        try:
            if path == "/v1/ai/providers":
                self._send_json(asst.listing())
                return
            prov = body.get("provider")
            res = asst.ask(str(body.get("text") or "")[:2000], provider=str(prov) if prov else None,
                           conversation=str(body["session"]) if body.get("session") else None,
                           lang=str(body["lang"]) if body.get("lang") else None)
            self._send_json({"text": res["text"], "provider": res["provider"], "model": res.get("model"),
                             "session": res["conversationId"]})
        except ValueError as e:
            self._send_json({"error": "bad_request", "message": str(e)[:160]}, 400)
        except mod.NoProvider as e:
            self._send_json({"error": "no_provider", "message": str(e)[:200]}, 404)
        except mod.RateLimited as e:
            self._send_json({"error": "busy", "message": str(e)[:200]}, 429)
        except Exception as e:   # ProviderError, timeouts: the TV shows the message
            self._send_json({"error": "provider_error", "message": str(e)[:200]}, 502)

    # ---- v2.21 agents on LG / Samsung (agent_inbox) ----
    def _agent_post(self, path: str, body: dict) -> None:
        from .agent_inbox import INBOX
        from . import ai_bridge
        try:
            if path == "/v1/notify":
                src, text, title = body.get("from") or "PC", body.get("text") or body.get("body") or "", body.get("title", "")
                note = (title + " · " + text) if title and text else (title or text)
                ai_bridge.LIVE.event(src, "alert" if body.get("level") == "alert" else "note", note)   # v2.22 AI LIVE
                if ai_bridge.SHIFT.quiet():   # v2.22 the night shift: no note on the TV, a line in the diary
                    try:
                        ai_bridge.SHIFT.log(src, {"level": "fail" if body.get("level") == "alert" else "info", "text": note})
                    except ai_bridge.Bad:
                        pass
                    self._send_json({"ok": True, "shown": False, "kept_for_morning": True})
                    return
                self._send_json(INBOX.notify(text, title, body.get("level", "info"), src, body.get("speak") is True))
            elif path == "/v1/page":
                urls = body.get("urls") or []   # LG / Samsung show one page: the first
                url = "" if body.get("close") else str(body.get("url") or (urls[0] if urls else ""))
                self._send_json(INBOX.set_page(url or None, body.get("from") or "PC"))
            elif path == "/v1/ask":
                if body.get("preview") is not None:   # v2.22 see the work before you approve it
                    pv = ai_bridge.preview(body.get("preview"))
                    if pv is None:
                        self._send_json({"error": "bad_preview", "message": "{kind: image, url}, {kind: diff | text, text}, {kind: chart, points}"}, 400)
                        return
                    ai_bridge.LIVE.now(body.get("from") or "PC", {"preview": pv})
                a = INBOX.ask(body.get("question", ""), body.get("choices"), body.get("timeout", 120), body.get("from") or "PC")
                ai_bridge.LIVE.waiting(a["from"], a["id"], a["question"])
                self._send_json(a)
            else:   # the TV's answer: POST /v1/ask/<id> {answer}
                ok = INBOX.answer(path.rsplit("/", 1)[1], str(body.get("answer", "")))
                if ok:
                    ai_bridge.LIVE.answered(path.rsplit("/", 1)[1], str(body.get("answer", "")))
                self._send_json({"ok": ok}, 200 if ok else 409)
        except OverflowError:
            self._send_json({"error": "busy"}, 429)
        except ValueError as e:
            self._send_json({"error": str(e) if str(e) == "not_lan_url" else "bad_request", "message": str(e)}, 400)

    # ---- v2.22 #157-#159 Home widgets and pages on LG / Samsung (home_grid) ----
    def _home_route(self, method: str) -> bool:
        """Agents (their key) use the Android paths; the TV (its ask code) reads GET /v1/home, reports /v1/home/shown."""
        global _home_shown
        from . import home_grid
        path = self.path.split("?", 1)[0]
        tv = path in ("/v1/home", "/v1/home/shown")
        if not tv and not home_grid.handles(path):
            return False
        if not self._peer_ok():
            self._send_json({"error": "not_lan"}, 403)
            return True
        if not (self._authorized() if tv else self._agent_authorized()):
            self._send_json({"error": "unauthorized", "message": "wrong or missing key"}, 401)
            return True
        body = {}
        if method in ("POST", "PATCH", "PUT", "DELETE"):
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = -1
            if n < 0 or n > 32 * 1024:
                self._send_json({"error": "too_big", "message": "32 KB at most"}, 413 if n > 0 else 400)
                return True
            try:
                body = json.loads(self.rfile.read(n).decode("utf-8") or "{}") if n else {}
            except (ValueError, UnicodeDecodeError):
                body = None
            if not isinstance(body, dict):
                self._send_json({"error": "bad_json"}, 400)
                return True
        if path == "/v1/home":
            if method != "GET":
                self._send_json({"error": "bad_method"}, 405)
                return True
            self._send_json(home_grid.tv_view(home_store()))
            return True
        if path == "/v1/home/shown":
            if method != "POST":
                self._send_json({"error": "bad_method"}, 405)
                return True
            idx = body.get("index")
            _home_shown = idx if isinstance(idx, int) and not isinstance(idx, bool) and 0 <= idx <= home_grid.MAX_PAGE else 0
            self._send_json({"ok": True})
            return True
        status, out = home_grid.route(home_store(), method, self.path, body, "pc", shown=_home_shown)
        self._send_json(out, status)
        return True

    # ---- v2.22 AI LIVE, the night shift and skills on LG / Samsung (ai_bridge) ----
    def _ai_route(self, method: str) -> bool:
        from . import ai_bridge
        path = self.path.split("?", 1)[0]
        if not ai_bridge.handles(path):
            return False
        tv = ai_bridge.tv_only(path)
        if not self._peer_ok():
            self._send_json({"error": "not_lan"}, 403)
            return True
        if not (self._authorized() if tv else self._agent_authorized()):
            self._send_json({"error": "unauthorized", "message": "wrong or missing key"}, 401)
            return True
        body = {}
        if method in ("POST", "PUT", "DELETE"):
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = -1
            if n < 0 or n > 32 * 1024:
                self._send_json({"error": "too_big", "message": "32 KB at most"}, 413 if n > 0 else 400)
                return True
            try:
                body = json.loads(self.rfile.read(n).decode("utf-8") or "{}") if n else {}
            except (ValueError, UnicodeDecodeError):
                body = None
            if not isinstance(body, dict):
                self._send_json({"error": "bad_json"}, 400)
                return True
        who = "TV" if tv else (str(body.get("from", "")) or "agent")
        status, out = ai_bridge.route(home_store(), method, path, body, who)
        self._send_json(out, status)
        return True

    def do_PATCH(self):
        if not self._home_route("PATCH"):
            self._send_json({"error": "not found"}, 404)

    def do_PUT(self):
        if not self._origin_gate():
            return
        if self._ai_route("PUT"):   # v2.22 Televideo AI pages
            return
        if not self._home_route("PUT"):
            self._send_json({"error": "not found"}, 404)

    def do_DELETE(self):
        if not self._origin_gate():
            return
        if self._ai_route("DELETE"):
            return
        if not self._home_route("DELETE"):
            self._send_json({"error": "not found"}, 404)

    def _agent_get(self, path: str) -> bool:
        if path != "/v1/inbox" and not re.fullmatch(r"/v1/ask/[0-9a-f]{16}", path):
            return False
        if not self._peer_ok():
            self._send_json({"error": "not_lan"}, 403)
            return True
        ok = self._authorized() if path == "/v1/inbox" else self._agent_authorized()   # the inbox is the TV's
        if not ok:
            self._send_json({"error": "unauthorized", "message": "wrong or missing key"}, 401)
            return True
        from urllib.parse import parse_qs, urlsplit
        from .agent_inbox import INBOX
        q = parse_qs(urlsplit(self.path).query)
        if path == "/v1/inbox":
            try:
                since = int((q.get("since") or ["0"])[0])
            except ValueError:
                since = 0
            self._send_json(INBOX.since(since))
            return True
        try:
            wait = float((q.get("wait") or ["0"])[0])
        except ValueError:
            wait = 0
        a = INBOX.get_ask(path.rsplit("/", 1)[1], wait)
        self._send_json(a if a else {"error": "no_such_ask"}, 200 if a else 404)
        return True

    def do_GET(self):
        if not self._origin_gate():
            return
        path = self.path.split("?", 1)[0]
        if path == "/tv" or path.startswith("/tv/"):   # v2.24 the TV web app from this PC (--tv-app, VIDAA)
            from . import tvapp
            if path == "/tv":
                self.send_response(301)
                self.send_header("Location", "/tv/")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            st, ctype, body = tvapp.get(path)
            self.send_response(st)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            for k, v in tvapp.headers().items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)
            return
        if self._home_route("GET") or self._ai_route("GET"):
            return
        if self._agent_get(path):
            return
        if path in ("/v1/status", "/status.json", "/"):
            self._send_json(build_status_payload())
            return
        if path == "/v1/grokbot":
            self._send_json(build_grokbot_payload())
            return
        if path == "/v1/office":   # 2.20 GrokBot Office: the pushed bots (omarchy-tv office push), else the Agent Desktop roster
            self._send_json(build_office_payload())
            return
        if path == "/v1/themes":
            self._send_json(build_themes_payload())
            return
        if path in ("/v1/theme", "/v1/theme/wallpaper"):
            self._shared_theme(path)
            return
        if path == "/v1/media/list":
            self._media_list()
            return
        if path.startswith("/v1/media/f/") or path.startswith("/v1/media/s/"):
            self._media_file(path)
            return
        if path == "/v1/wallpaper":
            wp = current_wallpaper_path()
            if not wp:
                self._send_json({"error": "no wallpaper configured"}, 404)
                return
            data = wp.read_bytes()
            ext = wp.suffix.lower()
            ctype = "image/webp" if ext == ".webp" else ("image/png" if ext == ".png" else "image/jpeg")
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self._cors()
            self.end_headers()
            self.wfile.write(data)
            return
        self._send_json({"error": "not found"}, 404)


    # ---- Cinemarchy: the PC's media folders (read-only) ----
    def _media_list(self) -> None:
        m = _link_mod("media")
        if not m:
            self._send_json({"error": "not_installed", "message": "omarchy-link is not installed"}, 503)
            return
        if not self._authorized():
            self._send_json({"error": "unauthorized"}, 401)
            return
        if not _plain_media_allowed():
            self._send_json({"error": "plaintext_off", "message": PLAIN_OFF}, 403)
            return
        q = urllib.parse.parse_qs(self.path.split("?", 1)[1] if "?" in self.path else "")
        res = m.listing((q.get("path") or [""])[0])
        key = bridge_token()
        for f in res.get("files", []):
            f["url"] = f"/v1/media/f/{m.sign(key, f['path'])}/{urllib.parse.quote(f['path'])}"
            if f.get("sub"):
                f["subUrl"] = f"/v1/media/s/{m.sign(key, f['sub'])}/{urllib.parse.quote(f['sub'])}"
        self._send_json(res)

    def _media_file(self, path: str) -> None:
        m = _link_mod("media")
        parts = path.split("/", 5)   # ["", "v1", "media", "f|s", sig, rel]
        if not m or len(parts) < 6:
            self._send_json({"error": "not found"}, 404)
            return
        sub, sig, rel = parts[3] == "s", parts[4], urllib.parse.unquote(parts[5])
        if not _plain_media_allowed():
            self._send_json({"error": "plaintext_off", "message": PLAIN_OFF}, 403)
            return
        if not m.verify(bridge_token(), rel, sig):
            self._send_json({"error": "forbidden"}, 403)
            return
        p = m.resolve(rel)
        if p is None or not p.is_file():
            self._send_json({"error": "not found"}, 404)
            return
        if sub:
            text = p.read_text(encoding="utf-8", errors="replace")[:2_000_000]
            raw = (m.srt_to_vtt(text) if p.suffix.lower() == ".srt" else text).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/vtt; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self._cors()
            self.end_headers()
            self.wfile.write(raw)
            return
        size = p.stat().st_size
        start, end = 0, size - 1
        rng = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range") or "")
        if rng and (rng.group(1) or rng.group(2)):
            if rng.group(1):
                start = int(rng.group(1))
                end = min(size - 1, int(rng.group(2))) if rng.group(2) else size - 1
            else:
                start = max(0, size - int(rng.group(2)))
            if start > end or start >= size:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", m.mime_of(p.name))
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self._cors()   # lets Cinemarchy's ASCII mode read the frames
        self.end_headers()
        if self.command == "HEAD":
            return
        try:
            with p.open("rb") as fh:
                fh.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = fh.read(min(256 * 1024, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    # ---- v2.21 one canonical theme for every app on the LAN (read-only, no token) ----
    def _shared_theme(self, path: str, head: bool = False) -> None:
        if path == "/v1/theme":
            body = json.dumps(build_theme_payload(), sort_keys=True).encode("utf-8")
            ctype = "application/json; charset=utf-8"
            tag = hashlib.sha256(body).hexdigest()[:32]
        else:
            wp = theme_wallpaper()
            if not wp:
                self._send_json({"error": "no_wallpaper"}, 404)
                return
            body, ctype, tag = wp[0], wp[1], wp[2][:32]
        etag = f'"{tag}"'
        inm = [t.strip() for t in (self.headers.get("If-None-Match") or "").split(",")]
        if etag in inm or "*" in inm:
            self.send_response(304)
            self._theme_headers(etag)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self._theme_headers(etag)
        self.end_headers()
        if not head:
            self.wfile.write(body)

    def _theme_headers(self, etag: str) -> None:
        self.send_header("ETag", etag)
        self.send_header("Cache-Control", "no-cache")
        self._cors()
        self.send_header("Access-Control-Expose-Headers", "ETag")

    def do_HEAD(self):
        if not self._origin_gate():
            return
        path = self.path.split("?", 1)[0]
        if path.startswith("/v1/media/f/"):
            self._media_file(path)
            return
        if path in ("/v1/theme", "/v1/theme/wallpaper"):
            self._shared_theme(path, head=True)
        else:
            self.send_response(404)
            self.end_headers()


def origin_ok(origin: str) -> bool:
    """2.23.3 (audit): which browser pages may call the bridge. The TV apps are packaged pages (webOS, Tizen):
    Origin "null", file:// or app://. Pages served from this PC, the LAN or (switch on) the tailnet are allowed too.
    Any other origin, a public website first of all, is refused."""
    o = (origin or "").strip()
    if o in ("null", "file://") or o.startswith(("file://", "app://")):
        return True
    try:
        u = urlparse(o)
        if u.scheme not in ("http", "https") or not u.hostname or u.path not in ("", "/"):
            return False
        if u.hostname == "localhost":
            return True
        ip = ipaddress.ip_address(u.hostname)
    except ValueError:
        return False
    if getattr(ip, "ipv4_mapped", None):
        ip = ip.ipv4_mapped
    return ip.is_loopback or agent_inbox.lan_ip(ip, agent_inbox.tailnet_on())


def lan_address(probe: str = "192.0.2.1") -> str | None:
    """This PC's address on the LAN: the source address of its default route, if private (RFC 1918 / ULA, not the
    tailnet). No packet is sent (a UDP connect only picks the route). None when the PC has no private address."""
    for fam, dst in ((socket.AF_INET, probe), (socket.AF_INET6, "2001:db8::1")):
        try:
            with socket.socket(fam, socket.SOCK_DGRAM) as so:
                so.connect((dst, 9))
                addr = so.getsockname()[0]
        except OSError:
            continue
        try:
            if agent_inbox.lan_ip(ipaddress.ip_address(addr), False):
                return addr
        except ValueError:
            continue
    return None


def default_binds(tailnet_on=None, lan=None, tailnet=None) -> list[str]:
    """2.23.3 (audit): never every interface. Localhost (the bar, agents on this PC), the LAN address (the TV) and,
    only with the tailnet switch on, the Tailscale address."""
    out = ["127.0.0.1"]
    a = lan_address() if lan is None else lan
    if a:
        out.append(a)
    if (agent_inbox.tailnet_on() if tailnet_on is None else tailnet_on):
        t = mcp_tailnet_ip() if tailnet is None else tailnet
        if t:
            out.append(t)
    return list(dict.fromkeys(out))


def mcp_tailnet_ip():
    from .mcp_server import tailnet_ip   # noqa: PLC0415
    return tailnet_ip()


def serve(bind: str | None = None, port: int = 8765, once: bool = False) -> int:
    """bind: one address (--bind, as before; 0.0.0.0 still works when asked for), or None for default_binds()."""
    import threading   # noqa: PLC0415
    binds = [bind] if bind else default_binds()
    servers = []
    for b in binds:
        fam = socket.AF_INET6 if ":" in b else socket.AF_INET
        cls = type("Srv", (ThreadingHTTPServer,), {"address_family": fam, "daemon_threads": True})
        try:
            servers.append(cls((b, port), WebOSHandler))   # an ask can take minutes; status keeps answering
        except OSError as e:
            ui.say(f"webos-serve: cannot listen on {b}:{port}: {e}")
    if not servers:
        return 1
    if not any(b not in ("127.0.0.1", "::1") for b in binds):
        ui.say("webos-serve: no LAN address found, listening on this PC only (the TV cannot reach it). Use --bind ADDRESS.")
    srv = servers[0]
    for extra in servers[1:]:
        threading.Thread(target=extra.serve_forever, daemon=True, name=f"bridge-{extra.server_address[0]}").start()
    from . import ai_bridge   # noqa: PLC0415
    stop = threading.Event()   # v2.22 AI LIVE goes on air by itself from the agent monitor, as on Android TV
    threading.Thread(target=ai_bridge.monitor_loop, args=(stop,), daemon=True, name="ai-live-monitor").start()
    ui.say(f"Grok Bot ask code for the TV (Settings > Grok Bot companion > PC ask code): {bridge_token()}")
    for b in servers:
        h = b.server_address[0]
        ui.say(f"OmarchyTV webOS bridge on http://{'[' + h + ']' if ':' in h else h}:{port}/v1/status (CTRL+C to stop)")
    try:
        if once:
            srv.handle_request()
        else:
            srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        for b in servers[1:]:
            b.shutdown()
        for b in servers:
            b.server_close()
    return 0
