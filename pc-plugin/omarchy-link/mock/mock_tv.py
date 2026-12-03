#!/usr/bin/env python3
"""Mock OmarchyTV launcher: the TV side of docs/PROTOCOL.md, for tests and demos.

    python3 mock/mock_tv.py --data /tmp/mocktv --code 123456 [--mdns] [--simulate]

It keeps the same split the real launcher must keep: secrets (paired PCs and
their tokens) in a private "internal" file, everything displayable in
omarchytv.json. Stdlib only.
"""

from __future__ import annotations

import argparse
import base64
import queue
import re
import hashlib
import hmac
import ipaddress
import json
import os
import secrets
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from omarchy_link import crypto, mdns, ws  # noqa: E402

JSON_MAX = 64 * 1024
JPEG_MAX = 8 * 1024 * 1024
SKEW = 120
KEYS = {"home", "back", "up", "down", "left", "right", "select", "play_pause", "play", "pause", "stop",
        "next", "previous", "rewind", "fast_forward", "volume_up", "volume_down", "mute", "settings", "notifications", "sleep_lock"}
# v2.23, off unless a test (or --tv-223) turns them on: what an Android 13 TV with a tuner and a lights hub reports
TV_223 = ["key:up", "key:down", "key:left", "key:right", "key:select", "key:settings", "key:notifications", "key:sleep_lock",
          "lights", "assistant:listen", "tv:channels", "tv:inputs", "media:camera-in"]
CHANNELS = [{"id": 11, "number": "1", "name": "Demo One", "input": "tuner.local"},
            {"id": 12, "number": "5-1", "name": "Demo Five", "input": "tuner.local"},
            {"id": 13, "number": "20", "name": "Demo Twenty", "input": "tuner.local"}]
INPUTS = [{"id": "hdmi1", "label": "HDMI 1", "type": "hdmi", "passthrough": True},
          {"id": "hdmi2", "label": "HDMI 2", "type": "hdmi", "passthrough": True},
          {"id": "tuner.local", "label": "TV", "type": "tuner", "passthrough": False}]
CAPS = ["theme", "wallpaper", "widgets", "ai", "apps", "launch",
        "key:home", "key:back", "key:play_pause", "key:play", "key:pause", "key:stop", "key:next",
        "key:previous", "key:rewind", "key:fast_forward", "key:volume_up", "key:volume_down", "key:mute",
        "events"]


STUDIO_ROOTS = {"teletext", "guide", "live", "shift", "briefing", "debate", "skills", "scenes", "scene", "ha"}
TT_COLORS = {"white", "red", "green", "yellow", "blue", "magenta", "cyan"}


class Studio:
    """v2.22 AI features kept by the launcher (docs/PROTOCOL.md §6): Televideo AI, the Guide, AI LIVE, the night
    shift, the morning briefing, skills, scenes and Home Assistant. Memory only, the same bodies and errors."""

    def __init__(self):
        self.teletext = {}       # "101" -> {page, title, lines, by, at}
        self.guide = []          # [{id, kind, agent, title, detail, start, end, state}]
        self.live = {"agents": [], "events": []}
        self.shift = {"state": "none"}
        self.briefing = {"state": "none"}
        self.skills_catalog = [
            {"id": "night-shift", "name": "Night shift", "author": "omarchytv", "version": "1",
             "description": "The TV as a night worker", "permissions": ["notify", "widgets"]},
            {"id": "homelab", "name": "Homelab dashboard", "author": "omarchytv", "version": "1",
             "description": "Your servers on a Home page", "permissions": ["widgets"]},
            {"id": "movie-night", "name": "Movie night", "author": "omarchytv", "version": "1",
             "description": "Lights down, Cinemarchy up", "permissions": ["ha", "apps"]}]
        self.skills_installed = {}
        self.skill_asks = []      # install requests shown on the TV (the owner answers there)
        self.scenes = {}
        self.scene_runs = []
        self.ha = {"configured": False, "reachable": False, "version": None, "host": None, "entities": []}
        self.ha_runs = []
        self.debates = {}
        self.seq = 0

    def handle(self, m: str, path: str, a: dict):
        p, _, q = path.partition("?")
        parts = p.split("/")[2:]
        root, rest = parts[0], parts[1:]
        now = int(time.time() * 1000)
        if root == "teletext":
            if not rest and m == "GET":
                return 200, {"pages": [{k: v[k] for k in ("page", "title", "by", "at")} for _, v in sorted(self.teletext.items())],
                             "max": 60}
            if len(rest) == 1 and rest[0].isdigit():
                n = int(rest[0])
                if m == "GET":
                    if n == 100:
                        return 200, {"page": 100, "title": "INDEX", "by": "tv", "at": now,
                                     "lines": [{"text": f"{k} {v['title']}"[:40], "color": "white"} for k, v in sorted(self.teletext.items())]}
                    pg = self.teletext.get(str(n))
                    return (200, pg) if pg else (404, {"error": "no_such_page"})
                if not 101 <= n <= 899:
                    return 400, {"error": "bad_page", "message": "101-899"}
                if m == "DELETE":
                    return (200, {"ok": True}) if self.teletext.pop(str(n), None) else (404, {"error": "no_such_page"})
                if m == "PUT":
                    title, lines = str(a.get("title", ""))[:32], a.get("lines")
                    if not title or not isinstance(lines, list) or not 1 <= len(lines) <= 22:
                        return 400, {"error": "bad_page"}
                    out = []
                    for x in lines:
                        x = {"text": x} if isinstance(x, str) else x
                        if not isinstance(x, dict) or len(str(x.get("text", ""))) > 40 or x.get("color", "white") not in TT_COLORS:
                            return 400, {"error": "bad_line"}
                        out.append({"text": str(x.get("text", "")), "color": x.get("color", "white")})
                    if str(n) not in self.teletext and len(self.teletext) >= 60:
                        return 409, {"error": "too_many_pages"}
                    self.teletext[str(n)] = {"page": n, "title": title, "lines": out, "by": "pc", "at": now}
                    return 200, {"ok": True, "page": n}
        if root == "guide":
            if not rest and m == "GET":
                return 200, {"programmes": self.guide, "now": now}
            if not rest and m == "POST":
                title = str(a.get("title", ""))[:60]
                if not title:
                    return 400, {"error": "bad_programme"}
                self.seq += 1
                pr = {"id": f"p{self.seq}", "kind": "agent", "agent": a.get("from") or "pc", "title": title,
                      "detail": str(a.get("detail", ""))[:200], "start": now, "end": now + 3600_000, "state": "next",
                      "now": "on_air"}
                self.guide.append(pr)
                return 200, {"programme": {"id": pr["id"]}}
            if len(rest) == 1:
                pr = next((x for x in self.guide if x["id"] == rest[0]), None)
                if not pr:
                    return 404, {"error": "no_such_programme"}
                if m == "DELETE":
                    self.guide.remove(pr)
                    return 200, {"ok": True}
                if m == "POST" and a.get("state") in ("on_air", "done", "failed", "cancelled"):
                    pr["state"] = a["state"]
                    return 200, {"ok": True}
        if root == "live" and m == "GET":
            return 200, self.live
        if root == "shift":
            if not rest and m == "GET":
                return 200, self.shift
            if rest == ["end"] and m == "POST":
                if self.shift.get("state") != "running":
                    return 409, {"error": "no_shift"}
                self.shift = dict(self.shift, state="ended")
                return 200, {"ok": True}
        if root == "briefing":
            if not rest and m == "GET":
                return 200, self.briefing
            if rest == ["show"] and m == "POST":
                if self.briefing.get("state") == "none":
                    return 409, {"error": "no_briefing"}
                self.briefing["shownAt"] = now
                return 200, {"ok": True}
        if root == "skills":
            if not rest and m == "GET":
                return 200, {"catalog": self.skills_catalog, "installed": self.skills_installed}
            if len(rest) == 2 and rest[1] == "install" and m == "POST":
                if rest[0] not in {x["id"] for x in self.skills_catalog}:
                    return 404, {"error": "no_such_skill"}
                self.skill_asks.append(rest[0])        # the TV shows it; only the owner installs
                return 200, {"ok": True, "state": "asked"}
            if len(rest) == 1 and m == "DELETE":
                return (200, {"ok": True}) if self.skills_installed.pop(rest[0], None) else (404, {"error": "not_installed"})
        if root == "debate":
            if not rest and m == "POST":
                topic = str(a.get("topic", ""))[:160]
                if not topic:
                    return 400, {"error": "bad_debate"}
                self.seq += 1
                d = {"id": f"d{self.seq}", "topic": topic, "state": "open", "entries": []}
                self.debates[d["id"]] = d
                return 200, {"debate": {"id": d["id"], "state": "open", "entries": []}}
            if len(rest) == 1 and m == "GET":
                d = self.debates.get(rest[0])
                return (200, d) if d else (404, {"error": "no_such_debate"})
        if root == "scenes" and m == "GET":
            return 200, {"scenes": self.scenes}
        if root == "scene" and rest == ["run"] and m == "POST":
            name = a.get("name")
            if name not in self.scenes:
                return 404, {"error": "no_such_scene"}
            self.scene_runs.append(name)
            return 200, {"results": [{"step": i, "ok": True} for i, _ in enumerate(self.scenes[name]["steps"])]}
        if root == "ha":
            if rest == ["status"] and m == "GET":
                return 200, {k: self.ha[k] for k in ("configured", "reachable", "version", "host")}
            if rest == ["states"] and m == "GET":
                if not self.ha["configured"]:
                    return 409, {"error": "ha_not_configured"}
                dom = dict(x.split("=", 1) for x in q.split("&") if "=" in x).get("domain", "")
                return 200, {"entities": [e for e in self.ha["entities"] if not dom or e["entity_id"].startswith(dom + ".")]}
            if rest == ["run"] and m == "POST":
                e = next((x for x in self.ha["entities"] if x["entity_id"] == a.get("entity_id")), None)
                if not e:
                    return 404, {"error": "no_such_entity"}
                self.ha_runs.append(e["entity_id"])
                if e["entity_id"].split(".")[0] in ("light", "switch", "fan", "input_boolean"):
                    e["state"] = "off" if e["state"] == "on" else "on"
                return 200, {"ok": True}
        return 404, {"error": "not_found"}


class MockTV:
    def __init__(self, data_dir: Path, code: str = "", name: str = "Mock BRAVIA", host: str = "127.0.0.1",
                 port: int = 0, pairing_open: bool = True, cast: bool = True, cast_upload_max: int = 64 << 20,
                 cast_kinds=("url", "youtube", "video", "audio", "image", "text"), cast_play: bool = True,
                 pair_limit: bool = False, encryption: str = "full"):
        self.data_dir = Path(data_dir)
        # What the launcher decrypts: "full" (2.23.1: bodies, streamed uploads, events), "rest" (2.13 to 2.23.0:
        # in-memory bodies only), "none" (before 2.13). The PC must refuse to send in the clear to the last two.
        self.encryption = encryption
        self.extra_caps: list = []   # v2.23: TV_223 or a part of it
        self.channel = -1
        self.listened = 0
        self.lights_pushed = 0
        self.rtc, self.rtc_seq, self.rtc_consent, self.hangups = None, 0, "allow", 0
        (self.data_dir / "internal").mkdir(parents=True, exist_ok=True, mode=0o700)
        (self.data_dir / "files" / "link").mkdir(parents=True, exist_ok=True)
        self.secrets_file = self.data_dir / "internal" / "link.json"   # = Context.getFilesDir() on Android
        self.config_file = self.data_dir / "files" / "omarchytv.json"  # = getExternalFilesDir()
        sec = self._read(self.secrets_file, {})
        self.tv_id = sec.get("tvId") or secrets.token_hex(16)
        self.pcs: dict = sec.get("pcs", {})
        self.name = name
        self.code = code or f"{secrets.randbelow(10**6):06d}"
        self.pairing_open = pairing_open
        self.pair_limit = pair_limit        # pair/* 1 request per 2 s per peer (§3), as the launcher enforces
        self.pair_last: dict = {}
        self.pending: dict = {}
        self.failures = 0
        self.lock = threading.RLock()
        self.nonces: dict = {}
        self.received: "queue.Queue" = queue.Queue()
        self.seen: list = []                # every PC -> TV event, never consumed
        self.clients: list = []
        self.log: list = []
        self.wire: list = []                # (method, path, X-OTV-Enc) of every authenticated request
        self.wallpaper_sha = None
        # cast: what a launcher with the "cast" capability does (docs/PROTOCOL.md, Cast)
        self.cast_enabled, self.cast_upload_max, self.cast_kinds = cast, cast_upload_max, list(cast_kinds)
        self.cast_play = cast_play          # simulate the player fetching the URL, then "ended"
        self.casts: list = []
        self.cast_controls: list = []
        self.cast_fetched: dict = {}        # id -> bytes the "player" got from the PC
        self.cast_live_bytes = 4096         # a live stream is read this far, then "stopped"
        self.studio_data = Studio()
        self.now_playing = None             # GET /v1/state nowPlaying {title, artist, source}, set by --now-playing
        self.state = {"foreground": {"package": "com.omarchytv.home", "label": "OmarchyTV"},
                      "homeVisible": True, "screensaver": False, "screenOn": True}
        self.apps = [
            {"package": "com.netflix.ninja", "label": "Netflix", "dock": True},
            {"package": "com.amazon.amazonvideo.livingroom", "label": "Prime Video", "dock": True},
            {"package": "com.google.android.youtube.tv", "label": "YouTube", "dock": True},
            {"package": "com.disney.disneyplus", "label": "Disney+", "dock": True},
            {"package": "com.sony.dtv.tvx", "label": "TV", "dock": False},
        ]
        self._save_secrets()
        handler = type("H", (Handler,), {"tv": self})
        self.httpd = ThreadingHTTPServer((host, port), handler)
        self.httpd.daemon_threads = True
        self.host, self.port = self.httpd.server_address[:2]
        self.responder = None

    # -------------------------------------------------------- storage
    @staticmethod
    def _read(path: Path, default):
        try:
            return json.loads(path.read_text())
        except (OSError, ValueError):
            return default

    def _save_secrets(self):
        tmp = self.secrets_file.with_suffix(".tmp")
        tmp.write_text(json.dumps({"tvId": self.tv_id, "pcs": self.pcs}, indent=2))
        os.chmod(tmp, 0o600)
        os.replace(tmp, self.secrets_file)

    def config(self) -> dict:
        return self._read(self.config_file, {})

    def update_config(self, fn):
        """Read-modify-write keeping unknown keys, like LauncherConfig.update()."""
        with self.lock:
            j = self.config()
            j.setdefault("version", 1)
            fn(j)
            tmp = self.config_file.with_suffix(".tmp")
            tmp.write_text(json.dumps(j, indent=2))
            os.replace(tmp, self.config_file)

    def _public_pcs(self, j):
        j.setdefault("link", {})["pcs"] = [
            {"name": p["name"], "address": p.get("address", ""), "lastSeen": p.get("lastSeen", 0)}
            for p in self.pcs.values()]

    # -------------------------------------------------------- lifecycle
    def start(self, mdns_responder: bool = False, mdns_bind=("0.0.0.0", 5353), multicast=True) -> "MockTV":
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        if mdns_responder:
            self.responder = mdns.Responder(
                self.name, self.port,
                {"v": "1", "id": self.tv_id, "name": self.name, "pair": "1" if self.pairing_open else "0"},
                "127.0.0.1" if self.host in ("127.0.0.1", "0.0.0.0") else self.host,
                bind=mdns_bind, multicast=multicast).start()
        return self

    def close(self):
        for c in list(self.clients):
            try:
                c[0].close()
            except OSError:
                pass
        if self.responder:
            self.responder.close()
        self.httpd.shutdown()
        self.httpd.server_close()

    # -------------------------------------------------------- events
    def broadcast(self, msg_type: str, data: dict):
        for entry in list(self.clients):
            conn, key, seq_box, lock, enc = entry
            with lock:
                seq_box[0] += 1
                payload = json.dumps({"seq": seq_box[0], "type": msg_type, "data": data},
                                     separators=(",", ":")).encode()
                try:
                    conn.send_text(crypto.seal_ws(key, "tv", payload) if enc else crypto.seal_message(key, payload))
                except OSError:
                    pass

    def ask(self, text: str, provider: str | None = None, session: str | None = None,
            lang: str | None = None, timeout: float = 30) -> dict:
        """What the TV's "> ask" screen does: send an "ask" event, gather the answer.
        -> {"chunks":[...], "final": {...}} or {"error": {...}}"""
        rid = secrets.token_hex(8)
        data = {"id": rid, "text": text}
        for k, v in (("provider", provider), ("session", session), ("lang", lang)):
            if v:
                data[k] = v
        self.broadcast("ask", data)
        chunks, deadline = [], time.time() + timeout
        while time.time() < deadline:
            try:
                msg = self.received.get(timeout=max(0.05, deadline - time.time()))
            except queue.Empty:
                break
            d = msg.get("data") or {}
            if d.get("id") != rid:
                continue
            if msg.get("type") == "answer_error":
                return {"chunks": chunks, "error": d}
            if msg.get("type") == "answer":
                if d.get("done"):
                    return {"chunks": chunks, "final": d}
                chunks.append(d.get("text", ""))
        return {"chunks": chunks, "error": {"error": "timeout"}}

    def wait_event(self, kind: str, pred=lambda d: True, timeout: float = 15, after: int = 0) -> dict | None:
        """First PC event of `kind` (from index `after` of seen) whose data matches pred."""
        end = time.time() + timeout
        while time.time() < end:
            for m in list(self.seen[after:]):
                if m.get("type") == kind and pred(m.get("data") or {}):
                    return m["data"]
            time.sleep(0.05)
        return None

    def agent_ask(self, agent_id: str, text: str, timeout: float = 20) -> list:
        """What the TV's agent widget does: send "agent_ask", collect replies until answer/error."""
        rid = secrets.token_hex(8)
        start = len(self.seen)
        self.broadcast("agent_ask", {"id": rid, "agentId": agent_id, "text": text})
        end, out = time.time() + timeout, []
        while time.time() < end:
            out = [m for m in self.seen[start:] if (m.get("data") or {}).get("id") == rid]
            if any(m["type"] in ("agent_answer", "agent_ask_error") for m in out):
                break
            time.sleep(0.05)
        return [(m["type"], m["data"]) for m in out]

    def grokbot_ask(self, text: str, bot: str | None = None, timeout: float = 20) -> dict:
        """What the TV's Grok Bot tile does: send "grokbot_ask", wait for grokbot_answer/grokbot_error."""
        rid = secrets.token_hex(8)
        start = len(self.seen)
        self.broadcast("grokbot_ask", {"id": rid, "text": text, **({"bot": bot} if bot else {})})
        end = time.time() + timeout
        while time.time() < end:
            for m in list(self.seen[start:]):
                if (m.get("data") or {}).get("id") == rid and m.get("type") in ("grokbot_answer", "grokbot_error"):
                    return m
            time.sleep(0.05)
        return {"type": "timeout"}

    def set_ai_sources(self, enabled: list, timeout: float = 15) -> dict:
        """What the TV's AI-pane switches do: send "ai_sources", wait for the PC's reply."""
        rid = secrets.token_hex(8)
        self.broadcast("ai_sources", {"id": rid, "enabled": enabled})
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                msg = self.received.get(timeout=max(0.05, deadline - time.time()))
            except queue.Empty:
                break
            if (msg.get("data") or {}).get("id") == rid and msg.get("type") in ("ai_sources_ok", "ai_sources_error"):
                return msg
        return {"type": "timeout"}

    def studio(self, m: str, path: str, a: dict):
        with self.lock:
            return self.studio_data.handle(m, path, a)

    def status(self) -> dict:
        return {**self.state, "tvId": self.tv_id, "name": self.name, "launcherVersion": "mock",
                "protocol": 1, "capabilities": CAPS + list(self.extra_caps) + (["ai-ask"] if self.config().get("link", {}).get("aiProviders") else [])
                + (["cast", "cast-upload"] if self.cast_enabled else []) + ["agents"]
                + ([crypto.ENC_CAP] if self.encryption in ("rest", "full") else [])
                + ([crypto.ENC_STREAM_CAP, crypto.ENC_WS_CAP] if self.encryption == "full" else []),
                "time": int(time.time()),
                **({"castKinds": self.cast_kinds, "castUploadMax": self.cast_upload_max} if self.cast_enabled else {})}

    def cast_state(self, rid: str, state: str, **extra):
        self.broadcast("cast_state", {"id": rid, "state": state, **extra})

    def _play(self, c: dict):
        """The launcher's player: fetch the media like MediaPlayer would (Range first), report states."""
        import urllib.request
        rid = c["id"]
        time.sleep(0.2)
        self.cast_state(rid, "playing", position=c.get("position") or 0)
        if c.get("url") and c["kind"] in ("video", "audio", "image") and c["url"].startswith("http://"):
            try:
                if c.get("live"):
                    with urllib.request.urlopen(c["url"], timeout=10) as r:
                        got = b""
                        while len(got) < self.cast_live_bytes:
                            chunk = r.read(1024)
                            if not chunk:
                                break
                            got += chunk
                    self.cast_fetched[rid] = got
                    return self.cast_state(rid, "stopped")
                req = urllib.request.Request(c["url"], headers={"Range": "bytes=0-"})
                with urllib.request.urlopen(req, timeout=10) as r:
                    self.cast_fetched[rid] = r.read()
            except OSError as e:
                return self.cast_state(rid, "error", error=f"cannot open media: {e}")
        self.cast_state(rid, "ended", position=1.0, duration=1.0)

    def set_state(self, **kw):
        self.state.update(kw)
        self.broadcast("status", self.status())

    def open_app(self, package: str):
        app = next((a for a in self.apps if a["package"] == package), None)
        if not app:
            return False
        self.set_state(foreground={"package": package, "label": app["label"]}, homeVisible=False, screensaver=False)
        return True


class Handler(BaseHTTPRequestHandler):
    tv: MockTV = None
    protocol_version = "HTTP/1.1"
    server_version = "OmarchyTV-mock"

    def log_message(self, fmt, *args):
        pass

    # ---------------------------------------------------------- helpers
    def _lan_only(self) -> bool:
        ip = ipaddress.ip_address(self.client_address[0])
        if ip.is_loopback or ip.is_private or ip.is_link_local:
            return True
        self._json(403, {"error": "not_lan", "message": "LAN clients only"})
        return False

    def _json(self, status: int, obj, sign: tuple | None = None, extra: dict | None = None):
        body = json.dumps(obj).encode() if obj is not None else b""
        enc = bool(sign) and getattr(self, "_enc", False) and body
        if enc:   # as LinkServer: an encrypted request gets an encrypted answer (AAD: its nonce, direction R)
            body = crypto.seal(sign[0], "OTV1-E-R\n" + sign[1], body)
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-OTV-Time", str(int(time.time())))
        if enc:
            self.send_header(crypto.ENC_HEADER, crypto.ENC_ALG)
        if sign:
            token, nonce = sign
            self.send_header("X-OTV-Sig", crypto.sign_response(token, nonce, status, body))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _body(self, limit: int) -> bytes | None:
        n = int(self.headers.get("Content-Length") or 0)
        if n > limit:
            self._json(413, {"error": "too_large"})
            self.close_connection = True
            return None
        return self.rfile.read(n) if n else b""

    def _auth(self, body: bytes):
        """Returns (pc_id, token, nonce) or None after answering 401."""
        tv = self.tv
        try:
            f = crypto.parse_authorization(self.headers.get("Authorization", ""))
        except ValueError:
            self._json(401, {"error": "unauthorized", "message": "missing or bad Authorization"})
            return None
        pc = tv.pcs.get(f["pc"])
        if not pc:
            self._json(401, {"error": "unauthorized", "message": "unknown PC"})
            return None
        if not f["ts"].lstrip("-").isdigit() or abs(int(f["ts"]) - time.time()) > SKEW:
            self._json(401, {"error": "clock_skew", "message": "timestamp outside ±120 s"})
            return None
        token = base64.b64decode(pc["token"])
        expected = crypto.hmac256(token, crypto.request_string(self.command, self.path, f["ts"], f["nonce"], body))
        try:
            ok = hmac.compare_digest(crypto.unb64u(f["sig"]), expected)
        except ValueError:
            ok = False
        if not ok:
            self._json(401, {"error": "unauthorized", "message": "bad signature"})
            return None
        with tv.lock:
            now = time.time()
            for k in [k for k, t in tv.nonces.items() if now - t > 2 * SKEW]:
                del tv.nonces[k]
            if (f["pc"], f["nonce"]) in tv.nonces:
                self._json(401, {"error": "replay", "message": "nonce already used"})
                return None
            tv.nonces[(f["pc"], f["nonce"])] = now
            pc["lastSeen"] = int(now)
            pc["address"] = self.client_address[0]
        return f["pc"], token, f["nonce"]

    # ---------------------------------------------------------- routing
    def do_GET(self):
        self._route("GET")

    def do_POST(self):
        self._route("POST")

    def do_PUT(self):
        self._route("PUT")

    def do_DELETE(self):
        self._route("DELETE")

    def _route(self, method: str):
        self._enc = False
        if not self._lan_only():
            return
        tv, path = self.tv, self.path
        if method == "GET" and path == "/v1/info":
            return self._json(200, {"service": "omarchytv-link", "protocol": 1, "tvId": tv.tv_id,
                                    "name": tv.name, "pairingOpen": tv.pairing_open})
        if method == "POST" and path in ("/v1/pair/start", "/v1/pair/confirm"):
            body = self._body(JSON_MAX)
            if body is not None and tv.pair_limit:
                now, peer = time.time(), self.client_address[0]
                with tv.lock:
                    wait = 2.0 - (now - tv.pair_last.get(peer, 0.0))
                    if wait <= 0:
                        tv.pair_last[peer] = now
                if wait > 0:
                    return self._json(429, {"error": "rate_limited", "message": "1 pairing request per 2 s"},
                                      extra={"Retry-After": str(int(wait + 0.999))})
            return None if body is None else self._pair(path, body)
        if method == "GET" and path == "/v1/events" and self.headers.get("Upgrade", "").lower() == "websocket":
            return self._websocket()
        limit = JPEG_MAX if (method, path) == ("PUT", "/v1/wallpaper") else JSON_MAX
        if (method, path) == ("PUT", "/v1/cast/file"):
            limit = self.tv.cast_upload_max
        body = self._body(limit)
        if body is None:
            return
        who = self._auth(body)
        if not who:
            return
        pc_id, token, nonce = who
        sign = (token, nonce)
        alg = self.headers.get(crypto.ENC_HEADER, "")
        streamed = method == "PUT" and (path == "/v1/cast/file" or path.startswith("/v1/themes/"))
        if tv.encryption == "full" and alg == crypto.ENC_STREAM_ALG and streamed:
            import io
            out = io.BytesIO()
            try:
                crypto.open_stream(token, nonce, io.BytesIO(body).read, len(body), out.write)
            except ValueError:
                self._enc = True
                return self._json(400, {"error": "bad_enc", "message": "payload decryption failed"}, sign)
            body, self._enc = out.getvalue(), True
        elif tv.encryption in ("rest", "full") and alg == crypto.ENC_ALG and not streamed:
            self._enc = True
            if body:
                try:
                    body = crypto.unseal(token, "OTV1-E\n" + nonce, body)
                except Exception:
                    return self._json(400, {"error": "bad_enc", "message": "payload decryption failed"}, sign)
        tv.wire.append((method, path, alg))
        try:
            payload = json.loads(body) if body and path not in ("/v1/wallpaper", "/v1/cast/file") else {}
        except ValueError:
            return self._json(400, {"error": "bad_json"}, sign)
        tv.log.append((method, path, payload if path not in ("/v1/wallpaper", "/v1/cast/file") else len(body)))
        handler = {
            ("GET", "/v1/status"): self._status, ("GET", "/v1/apps"): self._apps,
            ("POST", "/v1/apps/launch"): self._launch, ("POST", "/v1/remote/key"): self._key,
            ("PUT", "/v1/theme"): self._theme, ("GET", "/v1/wallpaper"): self._wallpaper_get,
            ("PUT", "/v1/wallpaper"): self._wallpaper_put, ("PUT", "/v1/widgets"): self._widgets,
            ("PUT", "/v1/ai"): self._ai, ("PUT", "/v1/ai/providers"): self._ai_providers, ("POST", "/v1/unpair"): self._unpair,
            ("PUT", "/v1/agents"): self._agents_put, ("GET", "/v1/agents"): self._agents_get,
            ("POST", "/v1/cast"): self._cast, ("PUT", "/v1/cast/file"): self._cast_file,
            ("POST", "/v1/cast/control"): self._cast_control,
            ("PUT", "/v1/plugins/grokbot"): self._grokbot_put,
            ("POST", "/v1/notify"): self._notify, ("GET", "/v1/state"): self._state_get,
            ("POST", "/v1/tokens"): self._token_add, ("GET", "/v1/tokens"): self._token_list,
            ("POST", "/v1/ask"): self._ask, ("GET", "/v1/diagnostics"): self._diag,
            ("PUT", "/v1/link/keepalive"): self._keepalive,
            ("POST", "/v1/page"): self._page, ("DELETE", "/v1/page"): self._page_close,
            ("GET", "/v1/config"): lambda pc, a, b: (200, {"config": self.tv.config()}),
            ("PUT", "/v1/config"): self._config_put,
            ("PUT", "/v1/office"): lambda pc, a, b: (setattr(self.tv, "office", a), (200, {"ok": True}))[1],
            ("GET", "/v1/cinemarchy/library"): lambda pc, a, b: (200, {"items": getattr(self.tv, "library", [])}),
            ("GET", "/v1/cinemarchy/iptv"): lambda pc, a, b: (200, getattr(self.tv, "iptv", {"playlists": [], "epg": ""})),
            ("PUT", "/v1/cinemarchy/iptv"): lambda pc, a, b: (setattr(self.tv, "iptv", a), (200, {"ok": True}))[1],
            ("GET", "/v1/radio"): self._radio, ("POST", "/v1/radio"): self._radio, ("POST", "/v1/open"): self._open,
            ("GET", "/v1/lights"): self._lights_get, ("POST", "/v1/lights/push"): self._lights_push,
            ("POST", "/v1/assistant/listen"): self._listen,
            ("GET", "/v1/tv/channels"): self._channels, ("POST", "/v1/tv/channel"): self._channel,
            ("GET", "/v1/tv/inputs"): self._inputs, ("POST", "/v1/tv/input"): self._input,
            ("POST", "/v1/rtc"): self._rtc_offer, ("GET", "/v1/rtc"): self._rtc_get, ("POST", "/v1/rtc/hangup"): self._rtc_hangup,
        }.get((method, path))
        if not handler and path.split("?")[0].split("/")[2:3] and path.split("?")[0].split("/")[2] in STUDIO_ROOTS:
            handler = lambda pc, a, b, m=method, p=path: self.tv.studio(m, p, a)
        if not handler and path == "/v1/pages" and method == "GET":
            handler = lambda pc, a, b: (200, {"pages": getattr(self.tv, "agent_pages", [])})
        if not handler and path.startswith("/v1/pages/"):
            handler = lambda pc, a, b, m=method, p=path: self._page_tile(m, p, a)
        if not handler and method == "GET" and path.split("?")[0].startswith("/v1/ask/"):
            handler = self._ask_get
        if not handler and method == "DELETE" and path.startswith("/v1/tokens/"):
            handler = lambda pc, a, b, p=path: self._token_del(p.rsplit("/", 1)[1])
        if not handler and method == "PUT" and path.startswith("/v1/tokens/"):   # v2.22 maxLevel
            handler = lambda pc, a, b, p=path: self._token_level(p.rsplit("/", 1)[1], a.get("maxLevel"), a.get("minLevel"))
        if not handler:
            return self._json(404, {"error": "not_found"}, sign)
        status, obj = handler(pc_id, payload, body)
        self._json(status, obj, sign)

    # ---------------------------------------------------------- pairing
    def _pair(self, path, body):
        tv = self.tv
        if not tv.pairing_open:
            return self._json(403, {"error": "pairing_closed", "message": "open “Connect Omarchy Linux” on the TV"})
        try:
            req = json.loads(body)
        except ValueError:
            return self._json(400, {"error": "bad_json"})
        with tv.lock:
            if path == "/v1/pair/start":
                pc_id = str(req.get("pcId", ""))
                if not (8 <= len(pc_id) <= 64) or not pc_id.isalnum():
                    return self._json(400, {"error": "bad_request", "message": "pcId"})
                try:
                    b = crypto.TvPairing(tv.code, tv.tv_id, pc_id, crypto.unb64u(req.get("t", "")))
                except ValueError as e:
                    return self._json(400, {"error": "bad_request", "message": str(e)})
                pid = secrets.token_hex(8)
                tv.pending = {pid: {"b": b, "pcId": pc_id, "pcName": str(req.get("pcName", "omarchy"))[:40],
                                    "expires": time.time() + 60}}
                return self._json(200, {"pairingId": pid, "tvId": tv.tv_id, "tvName": tv.name,
                                        "s": crypto.b64u(b.message()), "expiresIn": 60})
            p = tv.pending.pop(str(req.get("pairingId", "")), None)
            if not p or p["expires"] < time.time():
                return self._json(400, {"error": "no_pairing", "message": "start again"})
            try:
                ok = hmac.compare_digest(crypto.unb64u(req.get("confirm", "")), p["b"].keys.confirm_pc)
            except ValueError:
                ok = False
            if not ok:
                tv.failures += 1
                left = max(0, 5 - tv.failures)
                if left == 0:
                    tv.code = f"{secrets.randbelow(10**6):06d}"
                    tv.failures = 0
                return self._json(401, {"error": "bad_code", "message": "wrong code", "attemptsLeft": left})
            tv.failures = 0
            tv.pcs[p["pcId"]] = {"name": p["pcName"], "token": base64.b64encode(p["b"].keys.token).decode(),
                                 "pairedAt": int(time.time()), "address": self.client_address[0]}
            tv._save_secrets()
            tv.code = f"{secrets.randbelow(10**6):06d}"   # a code is good for one pairing
            tv.update_config(tv._public_pcs)
            return self._json(200, {"confirm": crypto.b64u(p["b"].keys.confirm_tv), "tvId": tv.tv_id})

    # ---------------------------------------------------------- handlers
    def _status(self, pc, payload, body):
        return 200, self.tv.status()

    def _apps(self, pc, payload, body):
        return 200, {"apps": self.tv.apps}

    def _launch(self, pc, payload, body):
        return (200, {"ok": True}) if self.tv.open_app(str(payload.get("package", ""))) else \
            (404, {"error": "no_such_app"})

    # ---- v2.23 lights, the TV's microphone, channels and inputs (PROTOCOL.md) ----
    def _missing(self, what):
        return 409, {"error": "capability_missing", "message": f"the TV has no {what}"}

    def _lights_get(self, pc, a, b):
        if "lights" not in self.tv.extra_caps:
            return self._missing("lights hub")
        amb = (self.tv.config().get("ambilight") or {})
        return 200, {"hub": "homeassistant", "configured": True, "mode": amb.get("mode", "theme"),
                     "brightness": amb.get("brightness", 70), "status": "ok · 3 lights"}

    def _lights_push(self, pc, a, b):
        if "lights" not in self.tv.extra_caps:
            return self._missing("lights hub")
        self.tv.lights_pushed += 1
        return 200, {"ok": True}

    def _listen(self, pc, a, b):
        if "assistant:listen" not in self.tv.extra_caps:
            return self._missing("speech recognizer")
        self.tv.listened += 1
        return 200, {"ok": True}

    def _channels(self, pc, a, b):
        if "tv:channels" not in self.tv.extra_caps:
            return self._missing("channel listings")
        return 200, {"channels": CHANNELS}

    def _channel(self, pc, a, b):
        if "tv:channels" not in self.tv.extra_caps:
            return self._missing("channel listings")
        given = [k for k in ("id", "number", "step") if k in a]
        if len(given) != 1 or ("step" in a and a["step"] not in (1, -1)):
            return 400, {"error": "bad_request", "message": "one of id, number or step (1 or -1)"}
        ids = [c["id"] for c in CHANNELS]
        if "id" in a:
            if a["id"] not in ids:
                return 404, {"error": "no_such_channel"}
            self.tv.channel = a["id"]
        elif "number" in a:
            want = str(a["number"]).replace(".", "-")
            hit = [c for c in CHANNELS if c["number"] == want or c["number"].startswith(want + "-")]
            if not hit:
                return 404, {"error": "no_such_channel"}
            self.tv.channel = hit[0]["id"]
        else:
            if self.tv.channel not in ids:
                return 409, {"error": "capability_missing", "message": "no current channel to step from"}
            self.tv.channel = ids[(ids.index(self.tv.channel) + a["step"]) % len(ids)]
        return 200, {"ok": True}

    def _inputs(self, pc, a, b):
        if "tv:inputs" not in self.tv.extra_caps:
            return self._missing("TV Input Framework")
        return 200, {"inputs": INPUTS}

    # v2.23 the PC's camera: the mock "owner" answers at once (rtc_consent: "allow" | "deny" | "wait")
    def _rtc_offer(self, pc, a, b):
        if "media:camera-in" not in self.tv.extra_caps:
            return self._missing("WebRTC")
        sdp = str(a.get("sdp", ""))
        if not sdp.startswith("v=0"):
            return 400, {"error": "bad_request"}
        self.tv.rtc_seq += 1
        cid = f"c{self.tv.rtc_seq}"
        self.tv.rtc = {"id": cid, "state": "consent", "offer": sdp}
        if self.tv.rtc_consent == "allow":
            self.tv.rtc.update(state="answered", answer="v=0\r\na=mock-answer\r\n")
        elif self.tv.rtc_consent == "deny":
            self.tv.rtc.update(state="declined", reason="declined on the TV")
        return 200, {"id": cid, "state": "consent"}

    def _rtc_get(self, pc, a, b):
        r = self.tv.rtc or {"state": "ended"}
        return 200, {k: v for k, v in r.items() if k != "offer"}

    def _rtc_hangup(self, pc, a, b):
        if self.tv.rtc:
            self.tv.rtc["state"] = "ended"
            self.tv.rtc.pop("answer", None)
        self.tv.hangups += 1
        return 200, {"ok": True}

    def _input(self, pc, a, b):
        if "tv:inputs" not in self.tv.extra_caps:
            return self._missing("TV Input Framework")
        hit = [i for i in INPUTS if i["id"] == a.get("id")]
        if not hit:
            return 404, {"error": "no_such_input"}
        if not hit[0]["passthrough"]:
            return 409, {"error": "capability_missing", "message": "only passthrough inputs"}
        self.tv.input = hit[0]["id"]
        return 200, {"ok": True}

    def _key(self, pc, payload, body):
        key = payload.get("key")
        if key not in KEYS:
            return 400, {"error": "bad_key"}
        if "key:" + key not in CAPS and "key:" + key not in self.tv.extra_caps:
            return 409, {"error": "capability_missing", "message": f"TV cannot send {key}"}
        self.tv.keys = getattr(self.tv, "keys", []) + [key]
        if key == "home":
            self.tv.set_state(foreground={"package": "com.omarchytv.home", "label": "OmarchyTV"},
                              homeVisible=True, screensaver=False)
        return 200, {"ok": True}

    def _theme(self, pc, t, body):
        import re
        hexre = re.compile(r"^#[0-9a-fA-F]{6}$")
        if not all(hexre.match(str(t.get(k, ""))) for k in ("accent", "accent2")):
            return 400, {"error": "bad_theme", "message": "accent/accent2 must be #rrggbb"}
        colors = {k: v for k, v in (t.get("colors") or {}).items() if hexre.match(str(v))}
        wp = (t.get("wallpaper") or {}).get("sha256")
        if wp and wp != self.tv.wallpaper_sha:
            return 409, {"error": "unknown_wallpaper", "message": "PUT /v1/wallpaper first"}

        def edit(j):
            j["theme"] = {"name": str(t.get("name", ""))[:40], "mode": t.get("mode", "dark"),
                          "accent": t["accent"], "accent2": t["accent2"], "colors": colors, "source": "omarchy-link"}
            if wp:
                j["wallpaper"] = str(self.tv.data_dir / "files" / "link" / f"wallpaper-{wp[:12]}.jpg")
            pin = t.get("prompt") if isinstance(t.get("prompt"), dict) else {}
            part = lambda v: re.sub(r"[^a-z0-9._-]", "", str(v or "").lower())[:16]   # = LinkServer.promptPart
            pr = {k: part(pin.get(k)) for k in ("user", "host") if part(pin.get(k))}
            if pr:
                j["prompt"] = {**(j.get("prompt") or {}), **pr}
        self.tv.update_config(edit)
        return 200, {"ok": True}

    def _wallpaper_get(self, pc, payload, body):
        return 200, {"sha256": self.tv.wallpaper_sha}

    def _wallpaper_put(self, pc, payload, body):
        if self.headers.get("Content-Type") != "image/jpeg" or body[:3] != b"\xff\xd8\xff":
            return 415, {"error": "not_jpeg"}
        sha = hashlib.sha256(body).hexdigest()
        d = self.tv.data_dir / "files" / "link"
        for old in d.glob("wallpaper-*.jpg"):
            old.unlink()
        (d / f"wallpaper-{sha[:12]}.jpg").write_bytes(body)
        self.tv.wallpaper_sha = sha
        return 200, {"sha256": sha}

    def _widgets(self, pc, w, body):
        if len(w.get("panes", [])) > 8 or len(w.get("shortcuts", [])) > 16:
            return 400, {"error": "too_many"}
        self.tv.update_config(lambda j: j.setdefault("link", {}).update(
            panes=w.get("panes", []), shortcuts=w.get("shortcuts", []), widgetsAt=int(time.time())))
        return 200, {"ok": True}

    def _ai(self, pc, a, body):
        items = a.get("ai")
        if not isinstance(items, list) or len(items) > 16:
            return 400, {"error": "bad_ai"}
        # canonical place: top-level "ai" (+ "aiAt"), which LauncherConfig already reads
        srcs = a.get("aiSources")
        if srcs is not None and (not isinstance(srcs, list) or len(srcs) > 16):
            return 400, {"error": "bad_ai"}
        def upd(j):
            j["ai"], j["aiAt"] = items, int(time.time())
            if srcs is not None:
                j["aiSources"] = srcs
            j.get("link", {}).pop("ai", None)
        self.tv.update_config(upd)
        return 200, {"ok": True}

    def _ai_providers(self, pc, a, body):
        provs = a.get("providers")
        if not isinstance(provs, list) or len(provs) > 16:
            return 400, {"error": "bad_providers"}
        clean = []
        for p in provs:
            if not isinstance(p, dict) or not re.match(r"^[a-z0-9][a-z0-9._-]{0,31}$", str(p.get("id", ""))):
                return 400, {"error": "bad_providers", "message": "bad id"}
            clean.append({"id": p["id"], "name": str(p.get("name") or p["id"])[:32],
                          **{k: p[k] for k in ("kind", "model", "streaming", "provider") if k in p}})
        self.tv.update_config(lambda j: j.setdefault("link", {}).update(
            aiProviders=clean, aiDefault=a.get("default"), aiProvidersFrom=pc))
        return 200, {"ok": True}

    # ---------------------------------------------------------- agents
    def _agents_put(self, pc, a, body):
        if not isinstance(a.get("agents"), list) or len(a["agents"]) > 8:
            return 400, {"error": "bad_agents"}
        self.tv.update_config(lambda j: j.setdefault("link", {}).update(agents=a, agentsAt=int(time.time())))
        return 200, {"ok": True}

    def _state_get(self, pc, a, body):   # v2.21: what is on screen (docs/PROTOCOL.md §6, App API)
        st = self.tv.state
        screen = "off" if not st.get("screenOn", True) else "screensaver" if st.get("screensaver") \
            else "home" if st.get("homeVisible") else "app"
        return 200, {"screen": screen, "app": None if st.get("homeVisible") else st.get("foreground"),
                     "nowPlaying": self.tv.now_playing, "launcherVersion": "mock", "time": int(time.time())}

    def _notify(self, pc, a, body):   # v2.21: shown only with agent alerts on (agentAlert)
        text = " ".join(str(a.get("text", "")).split())[:200]
        if not text:
            return 400, {"error": "bad_notify"}
        if not self.tv.config().get("agentAlert"):
            return 403, {"error": "notify_off", "message": "turn on agent alerts on the TV"}
        rank = {"info": 0, "warn": 1, "alert": 2}   # v2.22 agentAlertMin, picked with the remote
        if rank.get(a.get("level", "info"), 0) < rank.get(self.tv.config().get("agentAlertMin", "info"), 0):
            return 200, {"ok": True, "shown": False, "deferred": False, "filtered": True}
        self.tv.notes = getattr(self.tv, "notes", []) + [(str(a.get("from") or "PC")[:40], text)]
        held = a.get("level", "info") == "info" and getattr(self.tv, "watching", False)
        return 200, {"ok": True, "shown": not held, "deferred": held}

    # v2.21 app API (a small model of the TV's AppApi)
    def _token_add(self, pc, a, body):
        apps = getattr(self.tv, "app_tokens", [])
        tok = {"id": f"{len(apps) + 1:08x}", "name": a.get("name", ""), "scope": a.get("scope", "read"),
               "maxLevel": a.get("maxLevel", "alert"), "minLevel": a.get("minLevel", "info"), "expireDays": a.get("expireDays", 90)}
        if tok["maxLevel"] not in ("info", "warn", "alert"):
            return 400, {"error": "bad_level"}
        self.tv.app_tokens = apps + [tok]
        return 200, dict(tok, token="otva_mock" + tok["id"])

    def _token_list(self, pc, a, body):
        return 200, {"apps": getattr(self.tv, "app_tokens", []), "max": 16}

    def _token_level(self, tid, lvl, low=None):
        rank = {"info": 0, "warn": 1, "alert": 2}
        if lvl is None and low is None or lvl is not None and lvl not in rank or low is not None and low not in rank:
            return 400, {"error": "bad_level"}
        for x in getattr(self.tv, "app_tokens", []):
            if x["id"] == tid:
                hi, lo = lvl or x.get("maxLevel", "alert"), low or x.get("minLevel", "info")
                if rank[lo] > rank[hi]:
                    return 400, {"error": "bad_level"}
                x["maxLevel"], x["minLevel"] = hi, lo
                return 200, {"ok": True, "maxLevel": hi, "minLevel": lo}
        return 404, {"error": "no_such_app"}

    def _token_del(self, tid):
        apps = getattr(self.tv, "app_tokens", [])
        if not any(x["id"] == tid for x in apps):
            return 404, {"error": "no_such_app"}
        self.tv.app_tokens = [x for x in apps if x["id"] != tid]
        return 200, {"ok": True}

    def _ask(self, pc, a, body):
        if not self.tv.config().get("agentAlert"):
            return 403, {"error": "ask_off"}
        self.tv.ask = {"id": "0123456789abcdef", "question": a.get("question"), "choices": a.get("choices") or ["Yes", "No"],
                       "state": "pending", "answer": None}
        return 200, dict(self.tv.ask)

    def _ask_get(self, pc, a, body):
        ask = getattr(self.tv, "ask", None)
        if not ask:
            return 404, {"error": "no_such_ask"}
        if getattr(self.tv, "answer_with", None):
            ask.update(state="answered", answer=self.tv.answer_with)
        return 200, dict(ask)

    def _config_put(self, pc, a, body):
        new = a.get("config")
        if not isinstance(new, dict):
            return 400, {"error": "bad_config"}

        def edit(j):
            link = j.get("link")
            j.clear()
            j.update({k: v for k, v in new.items() if k != "link"})
            if link is not None:
                j["link"] = link
        self.tv.update_config(edit)
        return 200, {"ok": True}

    def _radio(self, pc, a, body):
        act = a.get("action", "now")
        if act == "play":
            self.tv.radio = {"playing": True, "title": "Hyprland Nights", "artist": "omarchy"}
        elif act in ("pause", "stop"):
            self.tv.radio = dict(getattr(self.tv, "radio", {}) or {}, playing=False)
        return 200, getattr(self.tv, "radio", None) or {"playing": False, "title": None, "artist": None}

    def _open(self, pc, a, body):
        if a.get("target") not in ("home", "radiomarchy", "cinemarchy", "arcade", "office",
                                   "skill", "live", "replay", "teletext", "guide"):   # v2.22 targets
            return 400, {"error": "no_such_target"}
        self.tv.opened = a["target"]
        return 200, {"ok": True, "target": a["target"]}

    def _page_tile(self, method, path, a):
        parts = path.split("/")[3:]
        pid, sub = parts[0], (parts[1] if len(parts) > 1 else "")
        pages = getattr(self.tv, "agent_pages", [])
        cur = next((x for x in pages if x["id"] == pid), None)
        if method == "PUT" and not sub:
            if not str(a.get("url", "")).startswith("http://192.168."):
                return 400, {"error": "not_lan_url"}
            new = {"id": pid, "name": a.get("name"), "url": a.get("url"), "icon": a.get("icon", ""), "badge": a.get("badge", 0)}
            self.tv.agent_pages = [x for x in pages if x["id"] != pid] + [new]
            return 200, {"ok": True, "id": pid}
        if cur is None:
            return 404, {"error": "no_such_page"}
        if method == "POST" and sub == "badge":
            cur["badge"] = int(a.get("badge", 0))
            return 200, {"ok": True, "badge": cur["badge"]}
        if method == "POST" and sub == "show":
            self.tv.page = cur["url"]
            return 200, {"ok": True}
        if method == "DELETE" and not sub:
            self.tv.agent_pages = [x for x in pages if x["id"] != pid]
            return 200, {"ok": True}
        return 404, {"error": "not_found"}

    def _diag(self, pc, a, body):
        ka = getattr(self.tv, "keep_alive", "auto")
        return 200, {"launcherVersion": "2.21.0", "log": ["12:00:00 listening", "12:00:01 question from PC"],
                     "device": {"ramMb": 2048, "lowRam": False},
                     "settings": {"keepAlive": ka, "keepAliveActive": ka == "on", "notifySound": True},
                     "home": {"wallpaper": "omarchy", "wallpaperBg": 0, "theme": "last-horizon", "loop": True,
                              "loopStutter": False, "intro": "light", "lightLoop": True}}

    def _keepalive(self, pc, a, body):
        mode = a.get("mode")
        if mode not in ("auto", "on", "off"):
            return 400, {"error": "bad_mode", "message": "auto, on or off"}
        self.tv.keep_alive = mode
        return 200, {"ok": True, "mode": mode}

    def _page(self, pc, a, body):
        urls = a.get("urls") or ([a["url"]] if a.get("url") else [])
        self.tv.page, self.tv.pages = urls[0] if urls else None, urls
        return 200, {"ok": True, "url": self.tv.page, "urls": urls}

    def _page_close(self, pc, a, body):
        was = bool(getattr(self.tv, "page", None))
        self.tv.page = None
        return 200, {"ok": True, "closed": was}

    def _agents_get(self, pc, a, body):
        return 200, self.tv.config().get("link", {}).get("agents") or {"agents": [], "at": None}

    # ---------------------------------------------------------- Grok Bot companion mirror (experimental)
    def _grokbot_put(self, pc, g, body):
        bot = g.get("bot")
        if bot is not None and (not isinstance(bot, dict) or not str(bot.get("name", "")).strip()):
            return 400, {"error": "bad_bot"}
        self.tv.update_config(lambda j: j.setdefault("plugins", {}).update(grokbotBot=bot))
        return 200, {"ok": True}

    # ---------------------------------------------------------- cast
    def _cast_file(self, pc, payload, body):
        if not self.tv.cast_enabled:
            return 409, {"error": "capability_missing"}
        if not body:
            return 400, {"error": "bad_cast", "message": "empty file"}
        sha = hashlib.sha256(body).hexdigest()
        d = self.tv.data_dir / "internal" / "cast"     # = getCacheDir()/cast on Android, never shared storage
        d.mkdir(parents=True, exist_ok=True)
        (d / sha).write_bytes(body)
        return 200, {"file": sha, "size": len(body)}

    def _cast(self, pc, c, body):
        tv = self.tv
        if not tv.cast_enabled:
            return 409, {"error": "capability_missing"}
        kind, rid = c.get("kind"), str(c.get("id", ""))
        if not (1 <= len(rid) <= 64) or kind not in tv.cast_kinds:
            return 400 if kind in ("url", "youtube", "video", "audio", "image", "text") or not rid else 415, \
                {"error": "bad_cast" if not rid else "unsupported_kind", "message": str(kind)}
        url = c.get("url")
        if url is not None and (not isinstance(url, str) or not re.match(r"^https?://", url) or len(url) > 4096):
            return 400, {"error": "bad_cast", "message": "url must be http(s)"}
        if kind == "youtube" and not re.fullmatch(r"[A-Za-z0-9_-]{11}", str(c.get("videoId", ""))):
            return 400, {"error": "bad_cast", "message": "videoId"}
        if kind == "text" and not (isinstance(c.get("text"), str) and 0 < len(c["text"].encode()) <= 32 * 1024):
            return 400, {"error": "bad_cast", "message": "text"}
        if c.get("file") and not (tv.data_dir / "internal" / "cast" / str(c["file"])).is_file():
            return 404, {"error": "no_such_file"}
        if kind in ("video", "audio", "image") and not (url or c.get("file")):
            return 400, {"error": "bad_cast", "message": "url or file"}
        tv.casts.append(c)
        app = {"youtube": "youtube", "video": "player", "audio": "player", "image": "viewer",
               "text": "text", "url": "browser"}[kind]
        if tv.cast_play:
            threading.Thread(target=tv._play, args=(c,), daemon=True).start()
        return 200, {"id": rid, "state": "opening", "app": app}

    def _cast_control(self, pc, c, body):
        if not self.tv.cast_enabled:
            return 409, {"error": "capability_missing"}
        if c.get("action") not in ("play", "pause", "stop", "seek"):
            return 400, {"error": "bad_action"}
        self.tv.cast_controls.append(c)
        if c["action"] == "stop" and self.tv.casts:
            self.tv.cast_state(c.get("id") or self.tv.casts[-1]["id"], "stopped")
        return 200, {"ok": True}

    def _unpair(self, pc, payload, body):
        with self.tv.lock:
            self.tv.pcs.pop(pc, None)
            self.tv._save_secrets()
            self.tv.update_config(self.tv._public_pcs)
        return 200, {"ok": True}

    # ---------------------------------------------------------- websocket
    def _websocket(self):
        who = self._auth(b"")
        if not who:
            return
        pc_id, token, nonce = who
        server_nonce = crypto.b64u(secrets.token_bytes(16))
        self.send_response(101)
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", ws.accept_key(self.headers.get("Sec-WebSocket-Key", "")))
        self.send_header("Sec-WebSocket-Protocol", "omarchytv-link.v1")
        self.send_header("X-OTV-Nonce", server_nonce)
        self.send_header("X-OTV-Sig", crypto.sign_response(token, nonce, 101, server_nonce.encode()))
        enc = self.tv.encryption == "full" and self.headers.get(crypto.ENC_HEADER) == crypto.ENC_ALG
        if enc:
            self.send_header(crypto.ENC_HEADER, crypto.ENC_ALG)
        self.end_headers()
        self.wfile.flush()
        conn = ws.Conn(self.connection, mask=False)
        key = crypto.ws_session_key(token, nonce, server_nonce)
        entry = (conn, key, [0], threading.Lock(), enc)
        seal = (lambda b: crypto.seal_ws(key, "tv", b)) if enc else (lambda b: crypto.seal_message(key, b))
        self.tv.clients.append(entry)
        # hello only to this client
        with entry[3]:
            entry[2][0] += 1
            conn.send_text(seal(json.dumps(
                {"seq": 1, "type": "hello", "data": self.tv.status()}, separators=(",", ":")).encode()))
        recv_seq = 0
        try:
            while True:
                text = conn.recv()
                raw = crypto.open_ws(key, "pc", text) if enc else crypto.open_message(key, text)
                msg = json.loads(raw)
                if msg.get("seq") != recv_seq + 1:
                    break
                recv_seq += 1
                self.tv.seen.append(msg)
                self.tv.received.put(msg)
        except (ws.Closed, OSError, ValueError):
            pass
        finally:
            if entry in self.tv.clients:
                self.tv.clients.remove(entry)
            conn.close()
            self.close_connection = True


def _ask_loop(tv):
    session = None
    for line in sys.stdin:
        provider, _, text = line.strip().rpartition("> ")  # "codex> question" picks a provider
        if not text:
            continue
        r = tv.ask(text, provider=provider or None, session=session, timeout=120)
        if "error" in r:
            print(f"[{r['error'].get('error')}] {r['error'].get('message', '')}", flush=True)
            continue
        session = r["final"].get("session")
        print(r["final"].get("final", ""), f"  ({r['final'].get('provider')})", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="/tmp/omarchytv-mock")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=47800)
    ap.add_argument("--code", default="")
    ap.add_argument("--name", default="Mock BRAVIA KD-55XE9005")
    ap.add_argument("--mdns", action="store_true", help="answer _omarchytv._tcp on 224.0.0.251:5353")
    ap.add_argument("--simulate", action="store_true", help="cycle apps and the screensaver every 20 s")
    ap.add_argument("--now-playing", default="", metavar="TITLE|ARTIST|SOURCE", help="what GET /v1/state reports")
    ap.add_argument("--ask", action="store_true", help="read questions from stdin and send them like '> ask'")
    ap.add_argument("--tv-223", action="store_true", help="report the v2.23 extras: D-pad, settings, lights, listen, channels, inputs")
    a = ap.parse_args()
    tv = MockTV(Path(a.data), a.code, a.name, a.host, a.port).start(mdns_responder=a.mdns)
    if a.tv_223:
        tv.extra_caps = list(TV_223)
    if a.now_playing:
        t, ar, src = (a.now_playing.split("|") + ["", "", ""])[:3]
        tv.now_playing = {"title": t, "artist": ar, "source": src}
    print(f"Mock OmarchyTV on {tv.host}:{tv.port}  code {tv.code[:3]} {tv.code[3:]}  id {tv.tv_id}", flush=True)
    if a.ask:
        threading.Thread(target=_ask_loop, args=(tv,), daemon=True).start()
    try:
        i = 0
        while True:
            time.sleep(20)
            if a.simulate:
                i += 1
                if i % 3 == 0:
                    tv.set_state(screensaver=True, homeVisible=False)
                else:
                    tv.open_app(tv.apps[i % 4]["package"])
    except KeyboardInterrupt:
        tv.close()


if __name__ == "__main__":
    main()
