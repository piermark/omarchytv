"""Long-lived session for the bar widget: JSON lines in (stdin), JSON lines out (stdout).

Out: {"event":"state","state":{...}} after every change, {"event":"log","message":..}.
In:  {"op":"key","key":"home"} | {"op":"launch","package":..} | {"op":"apps"} |
     {"op":"discover"} | {"op":"pair","address":..,"port":..,"code":..} |
     {"op":"unpair"} | {"op":"sync"} | {"op":"refresh"} |
     bar popup (ui/Widget.qml): {"op":"watch"} | {"op":"cast","text"|"target":..} | {"op":"cast_control","action":..} |
     {"op":"notify","text":..} | {"op":"agents_monitor","on":..} | {"op":"agents_preview"} |
     {"op":"agent_approve","token":..} | {"op":"ai_refresh"} |
     {"op":"bridge","action":"status"|"start"|"stop"|"copy_code"}   (LG / Samsung: omarchy-tv webos-serve) |
     {"op":"assistant_ask","text":..}   (the same AIs the TV's "> ask" uses, answered in the popup) |
     {"op":"slides","action":"start"|"next"|"prev"|"stop"|"auto","folder"?,"seconds"?} |
     {"op":"music","action":"start"|"next"|"prev"|"stop","folder"?} |
     {"op":"extend","action":"start"|"stop"|"side"|"move","mode"?,"side"?}   (TV as a second Hyprland output) |
     {"op":"run","action":<bar.ACTIONS id>}   (radio, open, screen extend, handoff, themes push...) |
     v2.23: {"op":"native","action":"status"|"pair"|"forget","kind":"lg"|"samsung","host":..} (the LG / Samsung
     remote via the bridge; key, launch, apps, channel go there with no Android TV) | {"op":"type","mode":"field"} |
     {"op":"camera"} | {"op":"camera_stop"} (the PC's camera in an OmarchyTV screen) | {"op":"listen"} (the TV's own microphone) | {"op":"channels"} | {"op":"channel","id"|"number"|"step":..} |
     {"op":"inputs"} | {"op":"input","id":..} | {"op":"lights","action":"push"}
Out also: {"event":"toast","message":..} after an op the user started from the popup.
One session per shell process (the QML singleton starts it once).
"""

from __future__ import annotations

import collections
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time

from . import diagnostics, on_air, ai, assistant, bar, client as link, config, grokbot, mdns, netcheck, panes, stats, sync, theme
from . import liftoff, living, media, omastorm, power

KEYS = {"home", "back", "up", "down", "left", "right", "select", "play_pause", "play", "pause",
        "stop", "next", "previous", "rewind", "fast_forward", "volume_up", "volume_down", "mute",
        "settings", "notifications", "sleep_lock"}   # v2.23: the TV's settings, quick settings, blank the screen
NATIVE_KEYS = KEYS - {"notifications", "sleep_lock"} | {"input", "info", "channel_up", "channel_down"} | set("0123456789")
# v2.23 an LG / Samsung TV's own remote through the bridge (omarchy-tv native): no notifications or blanking there
# power / sleep / wakeup: not in the protocol (PROTOCOL.md §4 "never"), so the bar never sends them

MAX_PLAY_WORKERS = 4   # files the TV may have in flight at once (each worker waits for its playback to end)
_PLAY_WORKERS = threading.BoundedSemaphore(MAX_PLAY_WORKERS)


class Session:
    def __init__(self, out=sys.stdout):
        self.out = out
        self.assistant = assistant.Assistant()
        self.last_providers = None
        self.out_lock = threading.Lock()
        self.cfg = config.load_config()
        self.pairing = config.Pairing.load()
        self.client: link.Client | None = None
        self.stream: link.EventStream | None = None
        self.stop = threading.Event()
        self.wake = threading.Event()
        self.state = {
            "paired": self.pairing.paired, "connected": False, "tv": self._tv_public(),
            "foreground": None, "screensaver": False, "homeVisible": False, "screenOn": True,
            "capabilities": [], "apps": [], "devices": [], "discovering": False, "pairing": False,
            "error": "", "lastSync": config.read_json(config.SYNC_FILE, {}).get("theme"),
            # bar popup only (ui/Widget.qml); filled while the popup is open ("watch"), never sent to the TV
            "nowPlaying": None, "screen": None, "devicesAt": None,
            "agents": {"enabled": False, "preview": False, "agents": [], "at": None}, "approvals": [],
            "aiSettings": None, "credits": None, "assistant": None, "themePreview": None, "bridge": None, "native": None,
            "macros": None, "tell": None,
            "tools": None, "radio": None, "askReply": None, "cast": None, "grokbot": None, "extend": None, "slides": None, "music": None, "listing": None,
            "studio": None, "teletextPage": None, "debate": None, "lights": None, "extras": None, "grokReply": None, "grokInfo": None,
        }
        self.slides: dict | None = None    # {"folder", "files", "index", "auto"}: the photo slideshow
        self.slide_timer: threading.Timer | None = None
        self.music: dict | None = None     # {"folder", "files", "index", "gen"}: local music played on the TV
        self.bridge_proc: subprocess.Popen | None = None   # an `omarchy-tv webos-serve` started from the popup
        self.widget_seen = 0.0          # last "watch" from an open popup
        self.widget_agent_sig = None
        self.widget_appr_sig = None
        self.widget_fp = None
        self.state_api = True           # GET /v1/state (launcher 2.21+); False after a 404
        self.state_at = 0.0
        self.credits_at = 0.0
        self.ask_history: collections.deque = collections.deque(maxlen=6)
        self.last_pane = 0.0
        self.last_ai = 0.0
        self.last_fp = None
        self.agent_snap: dict | None = None    # internal (has session ids / cwd), never sent as is
        self.agent_sig = None
        self.agent_snap_at = 0.0
        self.agent_sent = 0.0
        self.agent_put = 0.0
        self.agent_was_on = False
        self.cfg_mtime = 0.0
        self.grokbot_sig = None

    # ---------------------------------------------------------------- io
    def emit(self, event: str, **data) -> None:
        line = json.dumps({"event": event, **data}, separators=(",", ":"))
        with self.out_lock:
            try:
                self.out.write(line + "\n")
                self.out.flush()
            except (BrokenPipeError, ValueError):
                self.stop.set()

    def publish(self, **changes) -> None:
        self.state.update(changes)
        self.emit("state", state=self.state)

    def log(self, message: str) -> None:
        self.emit("log", message=message)

    def _tv_public(self) -> dict | None:
        tv = self.pairing.tv
        return {k: tv.get(k) for k in ("id", "name", "address", "port")} if tv else None

    # -------------------------------------------------------- connection
    def _client(self) -> link.Client | None:
        if not self.pairing.paired:
            return None
        if self.client is None or self.client.tv is not self.pairing.tv:
            self.client = link.Client(self.pairing.tv, self.pairing.pc_id,
                                      not self.cfg.get("allowOtherSubnets"))
        return self.client

    def _relocate(self) -> bool:
        """The TV's DHCP lease changed: find it again by id over mDNS."""
        tv = self.pairing.tv
        for dev in mdns.browse(2.0):
            if dev.get("id") == tv["id"] and dev.get("address") and \
                    (dev["address"], dev["port"]) != (tv["address"], tv.get("port")):
                if not netcheck.is_lan_address(dev["address"]):
                    continue
                tv.update(address=dev["address"], port=dev["port"])
                self.pairing.set_tv(tv)
                self.client = None
                self.log(f"TV moved to {dev['address']}:{dev['port']}")
                return True
        return False

    def connection_loop(self) -> None:
        backoff = 1.0
        while not self.stop.is_set():
            c = None
            try:
                c = self._client()
            except ValueError as e:
                self.publish(error=str(e))
            if not c:
                self.wake.wait(5)
                self.wake.clear()
                continue
            try:
                st = c.status()
                self.publish(connected=True, error="", tv=self._tv_public(), **self._status_fields(st))
                self.stream = c.events()
                backoff = 1.0
                self.after_connect(c)
                while not self.stop.is_set():
                    self.handle_event(self.stream.recv())
            except (link.LinkError, OSError, ValueError) as e:
                if isinstance(e, link.LinkError) and e.status == 401 and e.code == "unauthorized":
                    self.log("the TV no longer knows this PC; pair again")
                    self.pairing.forget()
                    self.client = None
                    self.publish(paired=False, connected=False, tv=None, error="TV forgot this PC")
                    continue
                self.publish(connected=False, error=str(e)[:160])
            except Exception as e:  # noqa: BLE001 - never let the reconnect thread die (TV restart, network drop)
                self.log(f"connection error: {e!r}")
                self.publish(connected=False, error=str(e)[:160])
            finally:
                if self.stream:
                    self.stream.close()
                    self.stream = None
            if self.pairing.paired:
                try:
                    if self._relocate():
                        continue
                except OSError:
                    pass
            self.wake.wait(backoff)
            self.wake.clear()
            backoff = min(backoff * 2, 60)

    def _status_fields(self, st: dict) -> dict:
        return {
            "foreground": st.get("foreground"), "screensaver": bool(st.get("screensaver")),
            "homeVisible": bool(st.get("homeVisible")), "screenOn": st.get("screenOn", True),
            "capabilities": st.get("capabilities", []),
        }

    def after_connect(self, c: link.Client) -> None:
        threading.Thread(target=self._initial_push, args=(c,), daemon=True).start()

    def _initial_push(self, c: link.Client) -> None:
        try:
            self.publish(apps=c.apps())
            self.do_sync(force=False)
            widgets = panes.load_widgets()
            pane_list = list(widgets.get("panes", []))
            if self.cfg.get("pcPane", True):
                pane_list.insert(0, panes.pc_pane())
            c.put_widgets(panes.validate({**widgets, "panes": pane_list}, self.cfg.get("actions", {})))
            self.last_pane = time.time()
            self.push_ai(c)
            self.push_providers(c, force=True)
            self.push_office(c)
            self.saver_mtime = None
            self.push_home(c)
            self.grokbot_sig = None
            self.push_grokbot(c)
            self.liftoff_sig = None
            self.living_sig = None
            self.on_air_sig = None
            self.send_wol_info()
        except (link.LinkError, OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
            self.log(f"initial push: {e}")

    def handle_event(self, msg: dict) -> None:
        kind, data = msg.get("type"), msg.get("data") or {}
        if kind in ("hello", "status"):
            self.publish(**self._status_fields(data))
            if self._watching():
                threading.Thread(target=self._now_playing, daemon=True).start()
        elif kind == "apps":
            self.publish(apps=data.get("apps", []))
        elif kind == "shortcut":
            self.run_action(str(data.get("command", "")), confirmed=False)
        elif kind == "pc_remote_key":   # v2.26 TV remote -> PC (opt-in, allowlisted)
            from . import pc_remote
            res = pc_remote.handle_key(str(data.get("key", "")), self.cfg)
            if not res.get("ok") and res.get("skipped") not in ("disabled",):
                self.log(f"pc remote key {str(data.get('key', ''))[:20]!r}: {res.get('skipped') or 'failed'}")
        elif kind == "theme_set":
            self.handle_theme_set(data)
        elif kind == "tv_diagnostics":
            self.handle_tv_diagnostics(data)
        elif kind == "omastorm":   # v2.14 Omastorm radar window from this PC to the TV
            self.handle_omastorm(data)
        elif kind == "media_list":   # Cinemarchy browses this PC's media folders (read-only)
            self.handle_media_list(data)
        elif kind == "media_play":   # ...and plays one of their files on the TV
            self.handle_media_play(data)
        elif kind == "living_prefs":
            self._living().set_prefs(data)
            self.living_sig = None
        elif kind == "tv_power":
            power.tv_power(data.get("state"), self.cfg, self.log)
        elif kind == "screen_mirror":
            self.handle_screen_mirror(str(data.get("action", "")))
        elif kind == "unpaired":
            self.pairing.forget()
            self.client = None
            self.publish(paired=False, connected=False, tv=None, error="unpaired on the TV")
        elif kind == "ping" and self.stream:
            self.stream.send("pong", {})
        elif kind == "ai_sources" and self.stream:
            threading.Thread(target=self.handle_ai_sources, args=(self.stream, data), daemon=True).start()
        elif kind == "agent_snapshot" and self.stream:
            self.agent_sig = None  # next tick sends the full list
        elif kind == "agent_ask" and self.stream:
            threading.Thread(target=self.handle_agent_ask, args=(self.stream, data), daemon=True).start()
        elif kind == "ask" and self.stream:
            threading.Thread(target=self.handle_ask, args=(self.stream, data), daemon=True).start()
        elif kind == "grokbot_ask" and self.stream:
            threading.Thread(target=self.handle_grokbot_ask, args=(self.stream, data), daemon=True).start()
        elif kind == "office_hire" and self.stream:   # 2.20 GrokBot Office: hire a Claude/ChatGPT bot on this PC
            threading.Thread(target=self.handle_office_hire, args=(self.stream, data), daemon=True).start()

    # ------------------------------------------------------------ assistant (TV -> PC "ask")
    def handle_ask(self, stream, data: dict) -> None:
        """Voice question from the TV on the sealed event socket (the PC keeps every port closed).
        Replies: "answer" chunks {id,text,done:false}, then {id,text,done:true,final,...}, or
        "answer_error" {id,error,message}."""
        rid = str(data.get("id", ""))[:64]
        if not rid:
            return
        sent = [0]
        lock = threading.Lock()
        buf, last = [], [time.time()]

        def send(kind: str, payload: dict) -> None:
            try:
                stream.send(kind, {"id": rid, **payload})
            except OSError:
                pass

        def flush(force: bool = False) -> None:
            with lock:  # held while sending so chunks leave in order
                text = "".join(buf)
                if not text or (not force and len(text) < 48 and time.time() - last[0] < 0.15):
                    return
                buf.clear()
                last[0] = time.time()
                text = text[:max(0, assistant.MAX_ANSWER - sent[0])]
                if text:
                    sent[0] += len(text.encode())
                    send("answer", {"text": text, "done": False})

        def on_delta(chunk: str) -> None:
            with lock:
                buf.append(assistant.clean_chunk(chunk))
            flush()

        if not self.cfg.get("assistant", True):
            return send("answer_error", {"error": "disabled", "message": "the assistant is off on the PC"})
        if self.cfg.get("maker") is True:   # v2.24 "build the TV by talking" (off by default)
            text, sess, lang = str(data.get("text", ""))[:2000], data.get("session") or None, data.get("lang")
            kind = self._maker().intent(text, sess)
            if kind:
                mk = self._maker()
                if kind == "undo":
                    msg = mk._run(text, sess or "cli", lang, kind, None)
                else:
                    msg = mk.start(text, sess, lang, kind, done=self._maker_done)
                send("answer", {"text": "", "done": True, "final": msg, "session": sess or "", "provider": "maker",
                                "model": None})
                self._ask_record(" ".join(text.split())[:80], "maker", None)
                return
        asked = " ".join(str(data.get("text", "")).split())[:80]
        try:
            res = self.assistant.ask(data.get("text", ""), provider=data.get("provider") or None,
                                     conversation=data.get("session") or None, lang=data.get("lang"),
                                     on_delta=None if data.get("stream") is False else on_delta)
            flush(force=True)
            final = res["text"][:assistant.MAX_ANSWER // 4]
            send("answer", {"text": "" if sent[0] else final, "done": True, "final": final,
                            "session": res["conversationId"], "provider": res["provider"],
                            "model": res.get("model")})
            self._ask_record(asked, res.get("provider"), None)
        except ValueError as e:
            send("answer_error", {"error": "bad_request", "message": str(e)[:160]})
            self._ask_record(asked, None, "bad request")
        except assistant.NoProvider as e:
            send("answer_error", {"error": "no_provider", "message": str(e)[:160]})
            self._ask_record(asked, None, "no AI signed in")
        except assistant.RateLimited as e:
            send("answer_error", {"error": "busy", "message": str(e)[:160]})
            self._ask_record(asked, None, "busy")
        except ai.ProviderError as e:
            self.log(f"assistant: {e}")
            send("answer_error", {"error": assistant.error_code(str(e)), "message": str(e)[:200]})
            self._ask_record(asked, None, assistant.error_code(str(e)))

    # ------------------------------------------------------------ v2.24 New Year countdown
    def push_new_year(self, c, now: float | None = None) -> None:
        """With "newYear": true, the bar shows the countdown from 26 December, and at 23:59:00 the TV opens its
        countdown on this PC's clock (POST /v1/newyear), once."""
        from . import newyear
        t = time.time() if now is None else now
        st = newyear.bar_state(t) if self.cfg.get("newYear") is True else None
        if st != self.state.get("newYear"):
            self.publish(newYear=st)
        if not st or not c:
            return
        left = st["target"] - t
        if 0 < left <= 61 and getattr(self, "_ny_sent", None) != st["year"]:
            self._ny_sent = st["year"]
            try:
                c.request("POST", "/v1/newyear", {"inMs": int(left * 1000), "midnight": True})   # the TV checks its zone
            except (link.LinkError, OSError, ValueError) as e:   # an older TV: its own 23:59 setting still works
                self.log(f"new year: {e}")

    # ------------------------------------------------------------ v2.24 AI maker (widgets and themes)
    def _maker(self):
        if getattr(self, "_maker_obj", None) is None:
            from . import maker
            self._maker_obj = maker.Maker(
                self._client,
                lambda system, text, conversation: self.assistant.ask(text, system=system, conversation=conversation,
                                                                       raw=True)["text"],
                log=self.log)
        return self._maker_obj

    def _maker_done(self, message: str) -> None:
        c = self._client()
        if c is None:
            return
        try:
            c.request("POST", "/v1/notify", {"text": message[:300], "from": "OmarchyTV AI", "level": "info", "speak": True})
        except (link.LinkError, OSError, ValueError) as e:   # agent messages off on the TV: the widget is still there
            self.log(f"maker: {e}")

    # ------------------------------------------------------------ live agent monitor (PC -> TV)
    def _reload_cfg(self) -> None:
        try:
            m = config.CONFIG_FILE.stat().st_mtime
        except OSError:
            m = 0.0
        if m != self.cfg_mtime:
            self.cfg_mtime = m
            self.cfg = config.load_config()

    def agent_loop(self) -> None:
        """Every second: rebuild the feed; on change send "agent_activity" (at most 2 per second),
        and keep PUT /v1/agents fresh (every 60 s) for TVs that render from the stored snapshot."""
        from . import agents
        while not self.stop.wait(1.0):
            self._reload_cfg()
            stream = self.stream
            watching = self._watching()
            self._publish_approvals()   # a dot on the bar icon when an agent waits for the PC's OK
            linked = bool(stream) and self.state["connected"]
            if not linked and not watching:
                continue
            on = agents.settings(self.cfg)["enabled"]
            if not on and not (linked and self.agent_was_on):
                if watching and not self.state["agents"].get("preview") and self.state["agents"].get("enabled"):
                    self.widget_agent_sig = None
                    self.publish(agents={"enabled": False, "preview": False, "agents": [], "at": None})
                continue
            quiet = (not watching and self.agent_sig is not None and self.agent_snap is not None
                     and not any(a["status"] in ("waiting", "running", "thinking") for a in self.agent_snap["agents"]))
            if quiet and time.monotonic() - self.agent_snap_at < 3:
                continue   # nothing active and nobody watching: look every 3 s, not every second
            try:
                snap = agents.snapshot(self.cfg)
            except Exception as e:  # noqa: BLE001
                self.log(f"agent monitor: {e}")
                continue
            self.agent_snap, self.agent_snap_at = snap, time.monotonic()
            pub = agents.public(snap)
            sig = json.dumps([{k: v for k, v in a.items() if k != "elapsed"} for a in pub["agents"]] + [on],
                             sort_keys=True)
            if watching and sig != self.widget_agent_sig:
                self.widget_agent_sig = sig
                self.publish(agents={**pub, "preview": False})
            if not linked:
                continue
            now = time.time()
            if sig != self.agent_sig and now - self.agent_sent >= 0.5:
                try:
                    stream.send("agent_activity", pub)
                    self.agent_sig, self.agent_sent = sig, now
                except OSError:
                    continue
            if "agents" in self.state.get("capabilities", []) and (now - self.agent_put > 60 or not on):
                c = self._client()
                try:
                    if c:
                        c.request("PUT", "/v1/agents", pub)
                        self.agent_put = now
                except (link.LinkError, OSError) as e:
                    self.log(f"agents push: {e}")
            self.agent_was_on = on

    def handle_agent_ask(self, stream, data: dict) -> None:
        """TV -> PC "agent_ask" {id, agentId, text}: checks, PC approval, then a headless resume."""
        from . import agents
        from .agents import ask as agent_ask
        rid = str(data.get("id", ""))[:64]

        def send(kind, payload):
            try:
                stream.send(kind, {"id": rid, **payload})
            except OSError:
                pass
        if not rid:
            return
        self._reload_cfg()
        cfg = self.cfg
        try:
            if not agents.settings(cfg)["enabled"]:
                raise agent_ask.AskError("disabled", "the agent monitor is off on the PC")
            snap = agents.snapshot(cfg)
            target = next((a for a in snap["agents"] if a["id"] == str(data.get("agentId", ""))), None)
            text = agent_ask.check(cfg, target, data.get("text"))
            if cfg.get("agentConfirm", True):
                token = agent_ask.request_approval(target, text, os.environ.get("OMARCHY_LINK_BIN", sys.argv[0]))
                send("agent_ask_state", {"agentId": target["id"], "state": "awaiting_approval",
                                         "message": "Confirm on the PC"})
                if not agent_ask.wait_approval(token, stop=self.stop):
                    raise agent_ask.AskError("not_approved", "not confirmed on the PC")
            send("agent_ask_state", {"agentId": target["id"], "state": "running"})
            self.log(f"TV instruction for {target['agentName']} ({target.get('project')})")
            answer = agent_ask.run(cfg, target, text)
            send("agent_answer", {"agentId": target["id"], "text": answer})
            self.agent_sig = None
        except agent_ask.AskError as e:
            send("agent_ask_error", {"agentId": str(data.get("agentId", ""))[:64], "error": e.code,
                                     "message": str(e)[:200]})

    # ------------------------------------------------------------ AI pane sources (TV -> PC "ai_sources")
    def handle_ai_sources(self, stream, data: dict) -> None:
        """TV switched mirror sources. Only known, installed presets can be enabled; reply
        "ai_sources_ok" {id, enabled, sources} then push the refreshed pane, or "ai_sources_error"."""
        from .ai import sources
        rid = str(data.get("id", ""))[:64]
        def send(kind, payload):
            try:
                stream.send(kind, {"id": rid, **payload})
            except OSError:
                pass
        if not self.cfg.get("aiSourcesFromTv", True) or not self.cfg.get("aiCredits", True):
            return send("ai_sources_error", {"error": "disabled", "message": "source switching from the TV is off on the PC"})
        try:
            on = sources.set_enabled(data.get("enabled"), require_available=True)
        except sources.SourceError as e:
            return send("ai_sources_error", {"error": e.code, "message": str(e)[:160]})
        except OSError as e:
            return send("ai_sources_error", {"error": "io", "message": str(e)[:160]})
        self.log(f"TV set AI sources: {', '.join(on) or '(none)'}")
        send("ai_sources_ok", {"enabled": on, "sources": sources.listing()})
        c = self._client()
        if c:
            try:
                self.push_ai(c)
            except (link.LinkError, OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
                self.log(f"AI push after source change: {e}")

    # ------------------------------------------------------------ Agent Desktop companion (experimental)
    def handle_grokbot_ask(self, stream, data: dict) -> None:
        """TV -> PC "grokbot_ask" {id, text, bot?}: forwarded to @tcballard's companion (grokbot.py).
        Replies "grokbot_answer" {id, bot, text, mode} or "grokbot_error" {id, error, message}."""
        rid = str(data.get("id", ""))[:64]

        def send(kind, payload):
            try:
                stream.send(kind, {"id": rid, **payload})
            except OSError:
                pass
        if not rid:
            return
        self._reload_cfg()
        if not self.cfg.get("grokbotBridge", True):
            return send("grokbot_error", {"error": "disabled", "message": "the Grok Bot bridge is off on the PC"})
        try:
            res = grokbot.ask(self.cfg, data.get("text"), data.get("bot") or None)
        except grokbot.GrokbotError as e:
            return send("grokbot_error", {"error": e.code, "message": str(e)[:200]})
        self.log(f"TV question for Grok Bot {res['bot']} ({res['mode']})")
        send("grokbot_answer", res)

    def handle_office_hire(self, stream, data: dict) -> None:
        """TV -> PC "office_hire" {id, name, provider: claude|chatgpt|gemini|hermes|ollama, role?, description?}. The key is checked with the
        provider, then the bot is saved in assistant.json. Replies "office_hire_result" {id, ok, bot} or {id, ok: false,
        error, message}; on success the provider list and the office (PUT /v1/office) go to the TV again."""
        from . import office
        rid = str(data.get("id", ""))[:64]

        def send(payload):
            try:
                stream.send("office_hire_result", {"id": rid, **payload})
            except OSError:
                pass
        if not rid:
            return
        self._reload_cfg()
        if not self.cfg.get("assistant", True):
            return send({"ok": False, "error": "disabled", "message": "the assistant is off on the PC"})
        try:
            bot = office.hire(data.get("name"), data.get("provider"), data.get("role"), data.get("description"),
                              path=self.assistant.settings_path)
        except office.HireError as e:
            return send({"ok": False, "error": e.code, "message": str(e)[:200]})
        except (OSError, ValueError) as e:
            return send({"ok": False, "error": "pc_error", "message": str(e)[:200]})
        self.log(f"GrokBot Office: hired {bot['name']} ({bot['provider']})")
        send({"ok": True, "bot": bot})
        try:
            c = self.client
            if c is not None:
                self.push_providers(c, force=True)
                c.request("PUT", "/v1/office", office.tv_payload(self.assistant.settings_path))
        except (link.LinkError, OSError, ValueError) as e:
            self.log(f"office push after hire: {e}")

    def push_grokbot(self, c: link.Client) -> None:
        """Mirror the companion's current bot (name, shape, colour) on the TV tile when its files change.
        An older launcher answers 404/400: ignored."""
        if not self.cfg.get("grokbotBridge", True):
            return
        sig = grokbot.state_signature(self.cfg)
        if sig == self.grokbot_sig:
            return
        self.grokbot_sig = sig
        try:
            c.put_grokbot(grokbot.current(self.cfg))
        except link.LinkError as e:
            if e.status not in (400, 404, 429):
                raise

    def push_office(self, c: link.Client) -> None:
        """2.20 GrokBot Office: hired Claude/ChatGPT bots and the per-provider spend (Admin API keys only).
        Nothing to say (no hired bot, no admin key): nothing is sent, the office keeps what omarchy-tv pushed."""
        from . import office
        if not self.cfg.get("assistant", True):
            return
        try:
            data = office.tv_payload(self.assistant.settings_path)
        except (OSError, ValueError) as e:
            self.log(f"office: {e}")
            return
        if not any(b.get("assistant") for b in data["bots"]) and not data.get("providers_usage"):
            return
        try:
            c.request("PUT", "/v1/office", data)
        except link.LinkError as e:
            if e.status not in (400, 404, 429):
                raise

    def push_providers(self, c: link.Client, force: bool = False) -> None:
        if not self.cfg.get("assistant", True):
            return
        provs = self.assistant.listing()
        if force or provs != self.last_providers:
            c.put_ai_providers(provs)
            self.last_providers = provs

    # ------------------------------------------------------------ actions
    # ------------------------------------------------------------ "Schermo PC" (TV asks to mirror this screen)
    def handle_screen_mirror(self, action: str) -> None:
        """TV top bar monitor icon. start: the PC asks first (desktop notification, click to confirm) unless
        config "screenMirrorFromTv" is "allow"; "off" refuses. Then it runs the existing experimental
        `omarchy-link cast --screen`. stop: ends that process and stops playback on the TV."""
        exe = os.environ.get("OMARCHY_LINK_BIN", sys.argv[0])
        mode = self.cfg.get("screenMirrorFromTv", "confirm")
        proc = getattr(self, "_mirror", None)
        if action == "stop":
            if proc and proc.poll() is None:
                proc.terminate()
            self._mirror = None
            subprocess.Popen([exe, "cast", "--stop", "--via", "link"], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return
        if action != "start" or mode == "off":
            self.log(f"TV screen mirror request {action!r} ignored (screenMirrorFromTv={mode})")
            return
        if proc and proc.poll() is None:
            return
        from . import cast   # noqa: PLC0415
        if not cast.plaintext_allowed(self.cfg):   # the mirror is an unencrypted MPEG-TS stream: only if the PC user allowed it
            self.log("TV screen mirror request ignored: the stream is unencrypted and \"castServe\" is off")
            self._tell_tv("Screen mirror is off: it is an unencrypted stream. Allow it on the PC (castServe) to use it.")
            return
        argv = [exe, "cast", "--screen", "--via", "link", "--notify"]
        if mode != "allow":
            if shutil.which("omarchy-notification-send"):
                argv = ["omarchy-notification-send", "-g", "󰍹", "OmarchyTV",
                        "The TV asks to mirror this screen. Click to start", "--exec", *argv]
            elif shutil.which("notify-send"):  # libnotify >= 0.7.9: action button, prints the action id
                argv = ["sh", "-c", 'test "$(notify-send -a OmarchyTV -A start=Avvia --wait OmarchyTV '
                        '"La TV chiede di mostrare questo schermo")" = start && exec "$@"', "sh", *argv]
            else:
                self.log("screen mirror from TV needs a notification daemon to confirm; set screenMirrorFromTv")
                return
        try:
            self._mirror = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                            stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError:
            self.log("cannot start screen mirroring (omarchy-notification-send or omarchy-link missing)")

    def send_wol_info(self) -> None:
        """Tell the TV this PC's MAC, so "TV and PC power together" can wake it (Wake-on-LAN from the TV)."""
        tv = self.pairing.tv or {}
        info = power.wol_info(tv.get("address"))
        if info and self.stream and self.cfg.get("powerFromTv", True) is not False:
            if info.get("wifi"):
                self.log("Wake-on-LAN: this PC reaches the TV over Wi-Fi; most PCs only wake over Ethernet")
            self.stream.send("pc_wol", {"mac": info["mac"], "broadcast": info.get("broadcast")})

    def handle_omastorm(self, data: dict) -> None:
        st = getattr(self, "omastorm", None)
        if st is None:
            st = self.omastorm = omastorm.Session(self.log)
        action = data.get("action")
        if action == "start":
            res = st.start(self.cfg)
            if res not in ("ok", "running"):
                self.log(f"Omastorm on the TV: {res}")
                if self.stream:
                    self.stream.send("omastorm_state", {"state": res})
        elif action == "key":
            st.key(str(data.get("key", "")))
        elif action == "stop":
            st.stop()

    def handle_media_list(self, data: dict) -> None:
        if not self.stream:
            return
        if self.cfg.get("mediaFromTv", True) is False:
            self.stream.send("media_list", {"path": "", "dirs": [], "files": [], "error": "disabled"})
            return
        try:
            res = media.listing(str(data.get("path", ""))[:1024])
        except Exception as e:  # noqa: BLE001 - a broken folder must not stop the session
            self.log(f"media list: {e}")
            res = {"path": str(data.get("path", "")), "dirs": [], "files": [], "error": "unreadable"}
        self.stream.send("media_list", res)

    def handle_media_play(self, data: dict) -> None:
        if self.cfg.get("mediaFromTv", True) is False or not self.client:
            return
        p = media.resolve(str(data.get("path", ""))[:1024])
        if p is None or not p.is_file() or not media.kind_of(p.name):
            if self.stream:
                self.stream.send("media_list", {"path": str(data.get("path", "")), "dirs": [], "files": [], "error": "not_found"})
            return
        from . import cast   # noqa: PLC0415 - only when the TV asks for a file
        client = self.client
        # A worker waits for its playback to end, so the TV cannot pile them up: past MAX_PLAY_WORKERS it is declined.
        if not _PLAY_WORKERS.acquire(blocking=False):
            self.log(f"media play {p.name}: too many files in flight, declined")
            self._decline_media(str(data.get("path", "")), "Not played: busy", "Too many files at once; try again soon")
            return

        def run():
            try:
                item = cast.classify(str(p), title=p.stem)
                pos = data.get("position")
                if isinstance(pos, (int, float)) and pos > 0:
                    item["position"] = float(pos)
                # What the TV asks for is delivered encrypted (an upload the TV plays from its own disk), or declined.
                # Serving it as plain HTTP is only for a PC user who turned on "castServe"; the TV cannot turn it on.
                cast.via_link(client, item, serve_ok=cast.plaintext_allowed(self.cfg), wait=True, out=self.log)
            except Exception as e:  # noqa: BLE001
                self.log(f"media play {p.name}: {e}")
                # The TV's list row clips the title at about 24 characters and the detail at about 45.
                short = {"too_large": ("Not played: too big", "Over the encrypted-link limit; see castServe"),
                         "no_encrypted_upload": ("Not played: old TV app", "Update the TV app to 2.23.1 or newer"),
                         "serve_needed": ("Not played: HTTP is off", "Plain HTTP is off: castServe on the PC"),
                         "busy": ("Not played: busy", "Another file is still being sent; try again soon"),
                         "bad_upload": ("Not played: send failed", "The file changed or the TV refused it")}
                if isinstance(e, cast.CastError) and e.code in short:   # the full reason is in the log line above
                    self._decline_media(str(data.get("path", "")), *short[e.code])
            finally:
                _PLAY_WORKERS.release()
        try:
            threading.Thread(target=run, daemon=True).start()
        except BaseException:
            _PLAY_WORKERS.release()
            raise

    def _decline_media(self, path: str, text: str, detail: str = "") -> None:
        """Say why a file was not played, in Cinemarchy's own list (a media_list with `error`, and optionally
        `errorDetail`, shown as a row above the folder), because the TV's notifications may be off. Best effort."""
        if not self.stream:
            return
        parent = path.rsplit("/", 1)[0][:1024] if "/" in path else ""
        try:
            res = media.listing(parent)
        except Exception:  # noqa: BLE001 - the message matters more than the folder
            res = {"path": parent, "dirs": [], "files": []}
        res["error"] = text[:200]
        if detail:
            res["errorDetail"] = detail[:200]
        self.stream.send("media_list", res)

    def _tell_tv(self, text: str) -> None:
        """A short message on the TV (why a file was not played). Best effort."""
        try:
            self.client.request("POST", "/v1/notify", {"text": text[:200], "from": "Omarchy PC"}, timeout=4)
        except Exception as e:  # noqa: BLE001 - the log line above already says why
            self.log(f"tell the TV: {e}")

    def _living(self) -> living.Living:
        lv = getattr(self, "living", None)
        if lv is None:
            lv = self.living = living.Living(lambda: self.cfg, self.log)
        return lv

    def push_living(self) -> None:
        """Living screensaver feed (notifications, GitHub, X) for the TV, on every change, only once it asked."""
        lv = getattr(self, "living", None)
        if lv is None or not self.stream or not lv.wanted():
            return
        lv.set_active(bool(self.state.get("screensaver")))
        pub = lv.payload()
        sig = json.dumps(pub, sort_keys=True)
        if sig != getattr(self, "living_sig", None):
            self.living_sig = sig
            self.stream.send("living", pub)

    def push_on_air(self) -> None:
        """Opt-in On air status (onAirToTv, default off): notify TV when PC mic/webcam is active."""
        if not self.stream or not self.cfg.get("onAirToTv", False):
            return
        st = on_air.detect()
        sig = json.dumps(st, sort_keys=True)
        if sig != getattr(self, "on_air_sig", None):
            self.on_air_sig = sig
            self.stream.send("on_air", st)

    def push_pulse(self) -> None:
        """2.15 Pulse on the TV: while the TV's screensaver is on, this PC's Pulse state (private parts removed), every 2 s."""
        if not self.stream or self.cfg.get("pulseToTv", True) is False or not self.state.get("screensaver"):
            return
        now = time.time()
        if now - getattr(self, "pulse_at", 0) < 2:
            return
        self.pulse_at = now
        from . import pulse_state   # noqa: PLC0415
        st = pulse_state.read()
        if st:
            self.stream.send("pulse", st)

    def push_agents(self) -> None:
        """2.15: an AI agent that starts waiting for you (Pulse's agents, state "waiting"), told to the TV once.

        The TV shows it only when it opted in (Settings › Grok Bot e AI). Every 3 s, from the local Pulse hub; nothing
        when Pulse isn't running. While the screensaver is on, the TV's Pulse shows the agents anyway: no alert then.
        """
        if not self.stream or self.cfg.get("agentAlertToTv", True) is False:
            return
        now = time.time()
        if now - getattr(self, "agents_at", 0) < 3:
            return
        self.agents_at = now
        from . import pulse_state   # noqa: PLC0415
        st = pulse_state.read()
        waiting = pulse_state.waiting(st)
        told = getattr(self, "agents_told", None)
        self.agents_told = set(waiting)
        if told is None or self.state.get("screensaver"):   # the first look only learns who already waits
            return
        for key, a in waiting.items():
            if key not in told:
                self.stream.send("agent", {"name": a["name"], "text": a["text"]})

    def push_liftoff(self) -> None:
        """A build/update countdown for the TV: on every change, and every 5 s while it runs."""
        if not self.stream or self.cfg.get("liftoffToTv", True) is False:
            return
        pub = liftoff.public(liftoff.read_state())
        sig = None if pub is None else (pub["id"], pub["state"], pub["stage"], pub["pct"], pub["elapsedS"] // 5)
        if sig == getattr(self, "liftoff_sig", None):
            return
        self.liftoff_sig = sig
        if pub is not None:
            self.stream.send("liftoff", pub)

    def handle_tv_diagnostics(self, data: dict) -> None:
        try:
            path = diagnostics.save_diagnostics(data)
            self.log(f"saved TV diagnostics to {path}")
        except Exception as e:
            self.log(f"TV diagnostics ignored: {e}")

    def handle_theme_set(self, data: dict) -> None:
        """Reverse theme sync: the TV changed theme; follow it on the PC (themeFromTv, default on)."""
        if self.cfg.get("themeFromTv", True) is False:
            self.log("TV asked to change the PC theme; themeFromTv is off")
            return
        name = data.get("name")
        res = theme.set_theme(name)
        if res != "ok":
            self.log(f"TV asked for theme {str(name)[:64]!r}: {res}")

    def run_action(self, action_id: str, confirmed: bool) -> None:
        actions = self.cfg.get("actions", {})
        act = actions.get(action_id)
        if not isinstance(act, dict) or not isinstance(act.get("exec"), list):
            self.log(f"TV asked for unknown PC action {action_id!r}; ignored")
            return
        if act.get("confirm", True) and not confirmed:
            label = act.get("label", action_id)
            argv = ["omarchy-notification-send", "-g", "󰔂", "OmarchyTV", f"Run \"{label}\"? Click to confirm",
                    "--exec", os.environ.get("OMARCHY_LINK_BIN", sys.argv[0]), "action", action_id, "--confirmed"]
            try:
                subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                self.log("cannot ask for confirmation (omarchy-notification-send missing); action refused")
            return
        subprocess.Popen(act["exec"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)

    def do_sync(self, force: bool) -> None:
        c = self._client()
        if not c or not self.state["connected"]:
            return
        try:
            p = sync.sync_theme(c, self.cfg, force, self.log)
            if p:
                self.publish(lastSync=p["name"])
                if self.state.get("themePreview"):
                    self.publish(themePreview=bar.theme_preview(self.cfg, p["name"]))
        except (link.LinkError, OSError, RuntimeError, subprocess.SubprocessError, ValueError) as e:
            self.log(f"theme sync failed: {e}")

    def push_ai(self, c: link.Client) -> None:
        self.last_ai = time.time()
        if not self.cfg.get("aiCredits", True):
            return
        data = ai.payload()
        self.credits_at = time.time()
        self.publish(credits={"entries": data.get("ai", []), "at": time.strftime("%H:%M")})
        if data["ai"] or data["aiSources"] or config.AI_FILE.exists():
            c.put_ai(data)

    def push_home(self, c: link.Client) -> None:
        """Home: stats every statsIntervalS (default 5 s) only while the TV reports homeVisible (CPU, RAM,
        now playing, deploys), screensaver.txt when it changes. Errors from an older launcher (404) are ignored."""
        every = max(2, int(self.cfg.get("statsIntervalS", 5)))
        if self.cfg.get("homeStats", True) and self.state["homeVisible"] and time.time() - getattr(self, "last_stats", 0) >= every:
            self.last_stats = time.time()
            try:
                c.put_stats(stats.payload(self.cfg))
            except link.LinkError as e:
                if e.status not in (404, 429):
                    raise
        if self.cfg.get("screensaverSync", True):
            text, mtime = stats.screensaver_text()
            if mtime != getattr(self, "saver_mtime", None):
                try:
                    c.put_screensaver(text)
                    self.saver_mtime = mtime
                except link.LinkError as e:
                    if e.status not in (404, 429):
                        raise

    def ticker(self) -> None:
        """Every 1 s (stats gate: statsIntervalS); every 3 s: notice theme/background changes (bg-next has no hook)."""
        tick = 0
        while not self.stop.wait(1):
            tick += 1
            if not self.state["connected"]:
                if tick % 3 == 0:
                    self.push_new_year(None)   # v2.24 the bar's countdown runs without the TV too
                continue
            try:
                self.push_liftoff()
                self.push_living()
                self.push_on_air()
                self.push_pulse()
                self.push_agents()
            except (OSError, ValueError) as e:
                self.log(f"liftoff/living push failed: {e}")
            if tick % 3:
                c = self._client()
                try:
                    if c:
                        self.push_home(c)
                except (link.LinkError, OSError, ValueError) as e:
                    self.log(f"push failed: {e}")
                continue
            fp = theme.fingerprint()
            if fp != self.widget_fp and self._watching():
                self.widget_fp = fp
                self.publish(themePreview=bar.theme_preview(self.cfg, self.state.get("lastSync")))
            if fp != self.last_fp:
                if self.last_fp is not None:
                    self.do_sync(force=False)
                self.last_fp = fp
            c = self._client()
            try:
                if c and self.cfg.get("pcPane", True) and self.state["homeVisible"] and time.time() - self.last_pane > 60:
                    c.put_widgets(panes.validate({**panes.load_widgets(), "panes": [panes.pc_pane()] +
                                                  list(panes.load_widgets().get("panes", []))},
                                                 self.cfg.get("actions", {})))
                    self.last_pane = time.time()
                if c:
                    self.push_home(c)
                    self.push_grokbot(c)
                self.push_new_year(c)   # v2.24 (off by default)
                if c and self.cfg.get("maker") is True and tick % 30 == 0:   # v2.24 AI widgets' data
                    threading.Thread(target=self._maker().refresh_due, daemon=True).start()
                minutes = max(5, int(self.cfg.get("aiRefreshMinutes", 15)))
                if c and time.time() - self.last_ai > minutes * 60:
                    self.push_ai(c)
                    self.push_providers(c)
                    self.push_office(c)
            except (link.LinkError, OSError, ValueError) as e:
                self.log(f"push failed: {e}")

    # ------------------------------------------------------------- input
    def handle_op(self, req: dict) -> None:
        op = req.get("op")
        c = self._client()
        try:
            if not c and op in ("key", "launch", "apps", "channel", "native") and self._native_on(op):
                self._native(op, req)   # v2.23 the LG / Samsung TV's own remote, through the bridge
            elif op == "key":
                key = str(req.get("key", ""))
                if key not in KEYS:
                    raise ValueError(f"unknown key {key}")
                if not c:
                    raise ValueError("not paired")
                c.key(key)
            elif op == "launch":
                if not c:
                    raise ValueError("not paired")
                c.launch(str(req.get("package", "")))
            elif op == "apps" and c:
                self.publish(apps=c.apps())
            elif op == "refresh" and c:
                self.publish(**self._status_fields(c.status()))
                self._now_playing(force=True)
            elif op in ("macros", "macro", "macro_save", "macro_remove", "tell", "tell_run", "tell_cancel"):
                self._remote_steps(op, req)   # v2.23 macros and "Tell the TV" (actions.py: a closed list of steps)
            elif op in ("camera", "camera_stop"):   # v2.23 the PC's camera in an OmarchyTV screen (asked on the TV)
                if not c:
                    raise ValueError("not paired")
                exe = os.environ.get("OMARCHY_LINK_BIN", sys.argv[0])
                if op == "camera" and "media:camera-in" not in (self.state.get("capabilities") or []):
                    raise ValueError("this TV has no camera screen (OmarchyTV 2.23)")
                subprocess.Popen([exe, "camera"] + (["--stop"] if op == "camera_stop" else []), stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                self.emit("toast", message="Allow the camera in the browser, then on the TV" if op == "camera" else "Hanging up")
            elif op in ("cast", "cast_stop", "cast_control"):
                # Share to TV runs as its own process: it may serve a file or follow playback for a while
                exe = os.environ.get("OMARCHY_LINK_BIN", sys.argv[0])
                argv = [exe, "cast", "--notify"]
                if op == "cast_stop":
                    argv.append("--stop")
                elif op == "cast_control":
                    action = str(req.get("action", ""))
                    if action not in ("play", "pause"):
                        raise ValueError(f"unknown cast control {action[:16]}")
                    argv += ["--control", action]
                elif req.get("text"):
                    argv += ["--text", " ".join(str(req["text"]).split())[:2000]]
                elif req.get("target"):
                    target = str(req["target"]).strip()
                    if target.startswith("file://"):   # a file dropped on the popup
                        from urllib.parse import unquote, urlparse
                        target = unquote(urlparse(target).path)
                    argv.append(target[:4096])
                else:
                    argv.append("--clipboard")
                if op == "cast" and req.get("clipboardImage"):
                    img = bar.clipboard_image()   # a copied picture goes as a file; otherwise --clipboard (text, link)
                    if img:
                        argv = [exe, "cast", "--notify", str(img)]
                if op != "cast":
                    label = {"cast_stop": "Stop", "cast_control": "Player"}[op]
                elif req.get("text"):
                    label = "Text card"
                elif argv[-1] == "--clipboard":
                    label = "Clipboard"
                elif req.get("clipboardImage"):
                    label = "Clipboard image"
                else:
                    label = os.path.basename(argv[-1].rstrip("/")) or argv[-1]
                self._cast_run(argv, label[:60])
            elif op == "sync":
                self.do_sync(force=True)
                self.emit("toast", message="Theme and wallpaper sent")
            elif op == "discover":
                self.publish(discovering=True, error="", devices=[])
                try:
                    devs = mdns.browse(2.5)
                except OSError as e:
                    self.publish(discovering=False, devicesAt=time.strftime("%H:%M:%S"))
                    raise ValueError(f"scan failed: {e}") from e
                self.publish(discovering=False, devices=devs, devicesAt=time.strftime("%H:%M:%S"),
                             error="" if devs else "No OmarchyTV found. Open “Connect Omarchy Linux” on the TV, "
                                                   "or pair by IP.")
                return
            elif op == "watch":
                self.widget_seen = time.time()
                self.widget_agent_sig = self.widget_appr_sig = None
                self.widget_fp = theme.fingerprint()
                self._reload_cfg()
                self.publish(aiSettings=bar.ai_settings(self.cfg), tools=bar.tools(), grokbot=bar.grokbot_view(self.cfg), extend=bar.extend_view(),
                             themePreview=bar.theme_preview(self.cfg, self.state.get("lastSync")),
                             assistant=self._assistant_view(), extras=bar.extras_view(self.cfg))
                if c and self.state["connected"]:
                    self._now_playing()
                return
            elif op == "notify":
                text = " ".join(str(req.get("text", "")).split())[:200]
                if not text:
                    return
                if not c:
                    raise ValueError("not paired")
                r = c.request("POST", "/v1/notify", {"text": text, "from": "Omarchy bar"}, timeout=4)
                self.emit("toast", message="Held until the TV is back on Home" if r.get("deferred")
                          else "Filtered by the TV's message level" if r.get("filtered") else "Shown on the TV")
            elif op == "agents_monitor":
                bar.set_monitor(self.cfg, bool(req.get("on")))
                self.cfg, self.cfg_mtime = config.load_config(), 0.0
                self.widget_agent_sig = None
                self.publish(aiSettings=bar.ai_settings(self.cfg))
                self.emit("toast", message="Agent monitor " + ("on" if req.get("on") else "off"))
            elif op == "agents_preview":
                from . import agents
                cfg = {**self.cfg, "agentMonitor": {**agents.settings(self.cfg), "enabled": True}}
                self.publish(agents={**agents.public(agents.snapshot(cfg)), "preview": True})
                return
            elif op == "agent_approve":
                from .agents import ask as agent_ask
                token = str(req.get("token", ""))
                if token not in {a["token"] for a in self.state.get("approvals", [])}:
                    raise ValueError("nothing to approve (expired?)")
                ok = agent_ask.approve(token)
                self.widget_appr_sig = None
                self._publish_approvals()
                self.emit("toast", message="Approved: the agent runs now" if ok else "Expired")
            elif op == "assistant_ask":
                text = " ".join(str(req.get("text", "")).split())[:500]
                if not text:
                    return
                if not self.cfg.get("assistant", True):
                    raise ValueError("the assistant is off on the PC")
                self.publish(askReply={"question": text[:120], "text": "", "busy": True})
                buf = []

                def on_delta(chunk: str) -> None:
                    buf.append(assistant.clean_chunk(chunk))
                    if len(buf) % 8 == 0:
                        self.publish(askReply={"question": text[:120], "text": "".join(buf)[-1200:], "busy": True})
                try:
                    res = self.assistant.ask(text, on_delta=on_delta)
                except (assistant.NoProvider, assistant.RateLimited, ai.ProviderError, ValueError) as e:
                    self.publish(askReply={"question": text[:120], "text": "", "busy": False, "error": str(e)[:160]})
                    self._ask_record(text[:80], None, str(e)[:40], "pc")
                    return
                self.publish(askReply={"question": text[:120], "text": assistant.clean_reply(res["text"], 1200),
                                       "busy": False, "provider": res.get("provider"), "model": res.get("model")})
                self._ask_record(text[:80], res.get("provider"), None, "pc")
                return
            elif op == "extend":
                self._extend(str(req.get("action", "")), req)
                return
            elif op == "music":
                self._music(str(req.get("action", "")), req)
                return
            elif op == "slides":
                self._slides(str(req.get("action", "")), req)
                return
            elif op == "run":
                self._run_action(str(req.get("action", "")))
                return
            elif op == "bridge":
                self._bridge(str(req.get("action", "status")))
                return
            elif op == "ai_refresh":
                self._credits(force=bool(req.get("force")))
                return
            elif op == "tv":
                self._tv_op(str(req.get("call", "")), req.get("args") or {})
            elif op == "studio":
                self._studio(req.get("reads"))
            elif op == "lights":
                self._lights(str(req.get("action", "refresh")), req)
            elif op == "tool":
                self._tool(str(req.get("tool", "")), req.get("args") or {})
            elif op in ("listen", "channels", "channel", "inputs", "input"):   # v2.23 the TV's own
                if not c:
                    raise ValueError("not paired")
                self._tv_own(c, op, req)
            elif op == "grokbot":
                self._grokbot(str(req.get("action", "refresh")), req)
            elif op == "type" and req.get("mode") == "field":   # v2.23 into the TV's text field (LG / Samsung)
                text = " ".join(str(req.get("text", "")).split())[:500]
                if not text:
                    return
                self._bridge_call("POST", "/v1/native/text", {"text": text, "enter": bool(req.get("enter"))})
                self.emit("toast", message="Typed on the TV")
            elif op == "type":
                self._type(str(req.get("mode", "text")), req.get("text", ""))
            elif op == "pair":
                self.pair(str(req.get("address", "")), int(req.get("port") or 47800), str(req.get("code", "")))
            elif op == "unpair":
                if c:
                    try:
                        c.unpair()
                    except link.LinkError:
                        pass
                self.pairing.forget()
                self.client = None
                if self.stream:
                    self.stream.close()
                self.publish(paired=False, connected=False, tv=None, apps=[], foreground=None, nowPlaying=None)
            else:
                return
            self.publish(error="")
        except (link.LinkError, ValueError, OSError) as e:
            self.publish(error=str(e)[:160], discovering=False, pairing=False)

    # ------------------------------------------------------------- bar popup (read-only views)
    def _watching(self) -> bool:
        return time.time() - self.widget_seen < 45   # the popup sends "watch" every 15 s while open

    def _publish_approvals(self) -> None:
        try:
            lst = bar.pending_approvals(self.agent_snap)
        except (OSError, ValueError):
            lst = []
        sig = json.dumps([[a["token"], a["text"]] for a in lst])
        if sig != self.widget_appr_sig:
            self.widget_appr_sig = sig
            self.publish(approvals=lst)

    def _now_playing(self, force: bool = False) -> None:
        """GET /v1/state (launcher 2.21+): the song playing and the screen. Older launchers answer 404: asked no more."""
        c = self._client()
        if not c or not self.state_api or (not force and time.time() - self.state_at < 2):
            return
        self.state_at = time.time()
        try:
            st = c.request("GET", "/v1/state", timeout=3)
        except link.LinkError as e:
            if e.status in (403, 404):
                self.state_api = False
            return
        except (OSError, ValueError):
            return
        np = st.get("nowPlaying") if isinstance(st.get("nowPlaying"), dict) else None
        self.publish(nowPlaying=np and {k: str(np.get(k) or "")[:80] for k in ("title", "artist", "source")},
                     screen=str(st.get("screen") or "") or None)

    def _credits(self, force: bool = False) -> None:
        """AI credits as `omarchy-link push-ai` collects them, for the popup (at most once a minute)."""
        if not self.cfg.get("aiCredits", True):
            self.publish(credits={"entries": [], "at": None, "off": True})
            return
        if not force and self.state.get("credits") and time.time() - self.credits_at < 60:
            return
        self.credits_at = time.time()
        try:
            data = ai.collect()
        except (OSError, ValueError, ai.ProviderError) as e:
            self.publish(credits={"entries": [], "at": time.strftime("%H:%M"), "error": str(e)[:120]})
            return
        self.publish(credits={"entries": data.get("ai", []), "at": time.strftime("%H:%M")})

    def _assistant_view(self) -> dict:
        """The voice assistant relay (TV asks, this PC answers): signed-in AIs and the last questions."""
        on = self.cfg.get("assistant", True) is not False
        provs, default = [], None
        if on:
            try:
                provs = [{**{k: p.get(k) for k in ("id", "name", "kind", "model")}, "type": (p.get("_cfg") or {}).get("type")}
                         for p in self.assistant.providers()]
                d = self.assistant.settings().get("default", "auto")
                default = d if d in [p["id"] for p in provs] else (provs[0]["id"] if provs else None)
            except (OSError, ValueError) as e:
                self.log(f"assistant providers: {e}")
        return {"enabled": on, "providers": provs, "default": default, "history": list(self.ask_history)}

    def _cast_run(self, argv: list, label: str, on_done=None) -> None:
        """`omarchy-link cast …` as its own process; what it prints is the popup's progress line."""
        self.publish(cast={"state": "sending", "label": label, "text": "Sending…", "at": time.strftime("%H:%M")})
        p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, start_new_session=True)

        def follow():
            last = ""
            for line in p.stdout:
                line = line.strip()
                if line:
                    last = line[:160]
                    self.publish(cast={"state": "sending", "label": label, "text": last, "at": time.strftime("%H:%M")})
            rc = p.wait()
            self.publish(cast={"state": "done" if rc == 0 else "error", "label": label,
                               "text": last or ("Sent" if rc == 0 else f"Failed ({rc})"), "at": time.strftime("%H:%M")})
            if on_done:
                on_done(rc)
        threading.Thread(target=follow, daemon=True).start()

    def _extend(self, action: str, req: dict) -> None:
        """`omarchy-tv screen extend MODE`: a headless Hyprland output streamed to the TV. Windows move to it like to
        any monitor; where it sits (left/right...) and moving the focused window are plain hyprctl calls."""
        view = bar.extend_view()
        if action == "start":
            mode = str(req.get("mode") or "1920x1080@30")
            if mode not in bar.EXTEND_MODES:
                raise ValueError(f"mode must be one of {', '.join(bar.EXTEND_MODES)}")
            exe = shutil.which("omarchy-tv")
            if not exe:
                raise ValueError("omarchy-tv is not installed (it ships with the OmarchyTV PC tools)")
            subprocess.Popen([exe, "screen", "extend", mode] + (["--audio"] if req.get("audio") else []), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
            for _ in range(30):            # the output's name appears once Hyprland made it
                view = bar.extend_view()
                if view["active"]:
                    break
                time.sleep(0.2)
            side = bar.EXTEND_SIDES.get(str(req.get("side") or "right"))
            if view["active"] and side:
                bar.hyprctl("keyword", "monitor", f"{view['output']},{mode},{side},1")
            self.extend_mode = mode
            self.emit("toast", message=f"TV is now {view['output']}" if view["active"] else "Hyprland made no output")
        elif action == "stop":
            exe = shutil.which("omarchy-tv")
            if exe:
                subprocess.run([exe, "screen", "stop"], stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
            view = bar.extend_view()
            self.emit("toast", message="Extended display off")
        elif action == "side" and view["active"]:
            side = bar.EXTEND_SIDES.get(str(req.get("side", "")))
            if not side:
                raise ValueError("side must be left, right, above or below")
            bar.hyprctl("keyword", "monitor", f"{view['output']},{getattr(self, 'extend_mode', '1920x1080@30')},{side},1")
        elif action == "move" and view["active"]:
            ok = bar.hyprctl("dispatch", "movewindow", f"mon:{view['output']}")
            self.emit("toast", message="Window moved to the TV" if ok else "hyprctl refused")
        self.publish(extend=dict(view, modes=list(bar.EXTEND_MODES), mode=getattr(self, "extend_mode", None)))

    def _music(self, action: str, req: dict) -> None:
        """Local music on the TV, one track at a time through `omarchy-link cast <file> --wait`: the cast ends when the
        track ends, and the next one starts. Volume and pause are the remote's own keys."""
        if action == "start":
            folder = bar.music_folder(req.get("folder"))
            files = bar.tracks(folder)
            if not files:
                self.publish(music=None)
                raise ValueError(f"no music in {folder.name or folder}")
            self.music = {"folder": folder, "files": files, "index": 0, "gen": 0}
        elif action == "stop" or not self.music:
            if self.music:
                self.music["gen"] += 1
                exe = os.environ.get("OMARCHY_LINK_BIN", sys.argv[0])
                subprocess.run([exe, "cast", "--stop"], stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
            self.music = None
            self.publish(music=None)
            return
        elif action in ("next", "prev"):
            n = len(self.music["files"])
            self.music["index"] = (self.music["index"] + (1 if action == "next" else -1)) % n
        m = self.music
        m["gen"] += 1
        gen, f = m["gen"], m["files"][m["index"]]

        def ended(rc: int) -> None:   # this track's cast ended: the next one, unless the user moved on meanwhile
            if rc != 0 or self.music is not m or m["gen"] != gen:
                return
            if m["index"] + 1 < len(m["files"]):
                self._music("next", {})
            else:                     # the folder is over
                self.music = None
                self.publish(music=None)
        exe = os.environ.get("OMARCHY_LINK_BIN", sys.argv[0])
        self._cast_run([exe, "cast", str(f), "--via", "link", "--wait"], f.stem[:60], ended)   # --wait: link only
        self.publish(music={"folder": m["folder"].name, "index": m["index"], "count": len(m["files"]),
                            "title": f.stem[:60], "album": f.parent.name[:40] if f.parent != m["folder"] else None})

    def _slides(self, action: str, req: dict) -> None:
        """A photo slideshow on the TV: each photo goes through `omarchy-link cast <file>` (upload, Omarchy viewer)."""
        if self.slide_timer:
            self.slide_timer.cancel()
            self.slide_timer = None
        if action == "start":
            folder = bar.photo_folder(req.get("folder"))
            files = bar.photos(folder)
            if not files:
                self.publish(slides=None)
                raise ValueError(f"no photos in {folder.name or folder}")
            self.slides = {"folder": folder, "files": files, "index": 0, "auto": bool(req.get("auto")),
                           "seconds": max(3, min(int(req.get("seconds") or 8), 120))}
        elif action == "stop" or not self.slides:
            self.slides = None
            self.publish(slides=None)
            return
        elif action in ("next", "prev"):
            n = len(self.slides["files"])
            self.slides["index"] = (self.slides["index"] + (1 if action == "next" else -1)) % n
        elif action == "auto":
            self.slides["auto"] = bool(req.get("on"))
        sl = self.slides
        f = sl["files"][sl["index"]]
        if action != "auto":
            exe = os.environ.get("OMARCHY_LINK_BIN", sys.argv[0])
            self._cast_run([exe, "cast", str(f)], f.name[:60])
        self.publish(slides={"folder": sl["folder"].name, "index": sl["index"], "count": len(sl["files"]),
                             "name": f.name[:60], "auto": sl["auto"], "seconds": sl["seconds"]})
        if sl["auto"]:
            def tick():
                try:
                    self._slides("next", {})
                except (ValueError, OSError) as e:
                    self.publish(error=str(e)[:160])
            self.slide_timer = threading.Timer(sl["seconds"], tick)
            self.slide_timer.daemon = True
            self.slide_timer.start()

    def _run_action(self, action_id: str) -> None:
        """One of bar.ACTIONS, as the CLI would run it; the last line it prints comes back as a toast."""
        argv, long_running = bar.action_argv(action_id, os.environ.get("OMARCHY_LINK_BIN", sys.argv[0]))
        if long_running:
            subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
            self.emit("toast", message={"screen:extend": "Extending the desktop to the TV…",
                                        "screen:mirror": "Mirroring this screen to the TV…"}.get(action_id, "Started"))
            return
        try:
            r = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            self.emit("toast", message="Still running…")
            return
        lines = [x.strip() for x in (r.stdout + "\n" + r.stderr).splitlines() if x.strip()]
        msg = (lines[-1] if lines else ("Done" if r.returncode == 0 else f"Failed ({r.returncode})"))[:140]
        if action_id in bar.LISTING:
            self.publish(listing={"action": action_id, "lines": lines[:60], "ok": r.returncode == 0})
        if action_id.startswith("screen:"):
            self.publish(extend=bar.extend_view())
        if action_id.startswith("radio:"):
            self.publish(radio={"text": msg, "at": time.strftime("%H:%M")})
        if r.returncode != 0:
            self.publish(error=msg)
        else:
            self.emit("toast", message=msg)

    def _bridge(self, action: str) -> None:
        """LG / Samsung pair the other way round: this PC runs `omarchy-tv webos-serve` and the TV types its address.
        The bar keeps the pid of the bridge it started (bar.BRIDGE_PID_FILE), so it can stop it after a restart too."""
        mine = self.bridge_proc is not None and self.bridge_proc.poll() is None
        pid = self.bridge_proc.pid if mine else bar.bridge_pid()
        if action == "start" and pid is None and not bar.bridge_running():
            exe = shutil.which("omarchy-tv")
            if not exe:
                raise ValueError("omarchy-tv is not installed (it ships with the OmarchyTV PC tools)")
            self.bridge_proc = subprocess.Popen([exe, "webos-serve", "--port", str(bar.BRIDGE_PORT)],
                                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                                stderr=subprocess.DEVNULL, start_new_session=True)
            bar.bridge_pid_save(self.bridge_proc.pid)
            for _ in range(20):
                if bar.bridge_running():
                    break
                time.sleep(0.25)
            pid = self.bridge_proc.pid if self.bridge_proc.poll() is None else None
            if pid is None:
                bar.bridge_pid_clear()
            self.emit("toast", message="LG / Samsung bridge on" if pid else "The bridge did not start")
        elif action == "stop" and pid is not None:   # only a bridge the bar started (pid file checked against /proc)
            if mine:
                self.bridge_proc.terminate()
                try:
                    self.bridge_proc.wait(5)
                except subprocess.TimeoutExpired:
                    self.bridge_proc.kill()
            else:
                try:
                    os.kill(pid, signal.SIGTERM)
                except OSError:
                    pass
                for _ in range(20):
                    if not bar._is_bridge(pid):
                        break
                    time.sleep(0.25)
            self.bridge_proc, pid = None, None
            bar.bridge_pid_clear()
            self.emit("toast", message="LG / Samsung bridge off")
        elif action == "copy_code":
            self.emit("toast", message="Ask code copied" if bar.copy_ask_code() else "No ask code yet: start the bridge")
        self.publish(bridge=bar.bridge_view(pid is not None))
        if not self._client() and bar.bridge_running() and action in ("status", "start"):
            try:   # v2.23 is an LG / Samsung TV's own remote paired on the bridge?
                self._native("native", {"action": "status"})
            except ValueError as e:
                self.log(f"native: {e}")

    # ------------------------------------------------------------- the TV's AI features, lights, tools
    def _tv_request(self, call: str, args: dict | None = None):
        """One bar.tv_call: signed to the paired TV, or to the LG / Samsung bridge (the agents' key) when no
        Android TV is paired and the bridge runs here. Returns the answer; raises ValueError with the TV's reason."""
        method, path, body, where = bar.tv_call(call, args or {})
        c = self._client()
        if c:
            try:
                return c.request(method, path, body, timeout=8)
            except link.LinkError as e:
                if e.status == 404:
                    raise ValueError("this TV's OmarchyTV has no such feature (update it to 2.22)") from e
                raise ValueError(str(e)[:160]) from e
        if where == "android":
            raise ValueError("Android TV only (pair one with Omarchy Link)")
        return self._bridge_call(method, path, body)

    def _bridge_call(self, method: str, path: str, body: dict | None = None, timeout: float = 8):
        return bar.bridge_call(method, path, body, timeout)

    def _studio(self, reads=None) -> None:
        """The TV's AI features for the popup (AI, Televideo, Grok tabs): each read on its own, a missing one is
        reported, not fatal. Published as state.studio {via, <call>: answer, errors: {<call>: why}}."""
        via = "link" if self._client() else ("bridge" if bar.bridge_running() and bar.bridge_agent_token() else None)
        st = dict(self.state.get("studio") or {}, via=via)
        errors = dict(st.get("errors") or {})
        for call in reads or bar.STUDIO_READS:
            if call not in bar.STUDIO_READS:
                continue
            try:
                st[call] = self._tv_request(call)
                errors.pop(call, None)
            except ValueError as e:
                st[call] = None
                errors[call] = str(e)
        st["errors"] = errors
        st["at"] = time.strftime("%H:%M:%S")
        self.publish(studio=st)

    # what a write changes, read again after it
    _AFTER = {"teletext.publish": ["teletext"], "teletext.remove": ["teletext"], "guide.add": ["guide"],
              "guide.update": ["guide"], "guide.remove": ["guide"], "shift.end": ["shift"],
              "briefing.show": ["briefing"], "skills.install": ["skills"], "skills.remove": ["skills"],
              "pages.show": [], "pages.remove": ["pages"], "scene.run": ["scenes"], "open": []}
    _DONE = {"teletext.publish": "Page {page} is on Televideo", "teletext.remove": "Page {page} removed",
             "guide.add": "On the Guide", "guide.update": "Guide updated", "guide.remove": "Removed from the Guide",
             "shift.end": "Night shift ended", "briefing.show": "The briefing is on AI LIVE",
             "skills.install": "Look at the TV: it asks you to install it", "skills.remove": "Skill removed",
             "pages.show": "Page open on the TV", "pages.remove": "Tile removed", "scene.run": "Scene ran",
             "open": "Open on the TV"}

    def _tv_op(self, call: str, args: dict) -> None:
        if call == "teletext.get":
            res = self._tv_request(call, args)
            self.publish(teletextPage=res)
            return
        if call in ("debate.start", "debate.get"):
            res = self._tv_request(call, args)
            d = res.get("debate") or res
            if call == "debate.start":
                d = dict(d, topic=" ".join(str(args.get("topic", "")).split())[:160])
                self.emit("toast", message="The debate is on AI LIVE: agents answer it, the TV picks")
            self.publish(debate=d)
            return
        if call in bar.STUDIO_READS:
            self._studio([call])
            return
        if call not in self._AFTER:
            raise ValueError(f"unknown call {call[:40]}")
        res = self._tv_request(call, args)
        if call == "scene.run":
            bad = [r for r in (res.get("results") or []) if not r.get("ok")]
            self.emit("toast", message=f"Scene ran, {len(bad)} step(s) failed" if bad else "Scene ran")
        else:
            self.emit("toast", message=self._DONE[call].format(**{k: v for k, v in (args or {}).items() if isinstance(v, (str, int))}))
        if call == "teletext.publish":
            try:
                self.publish(teletextPage=self._tv_request("teletext.get", {"page": args.get("page")}))
            except ValueError:
                pass
        if self._AFTER[call]:
            self._studio(self._AFTER[call])

    def _lights(self, action: str, req: dict) -> None:
        """Ambilight (omarchytv.json: mode, brightness) and Home Assistant through the TV (/v1/ha/*: the TV keeps the
        URL and token). Philips Hue pairing and the lights hub choice live in the TV's private store: TV only."""
        c = self._client()
        if not c:
            raise ValueError("Ambilight and lights need a paired Android TV")
        if action == "set":
            cur = c.request("GET", "/v1/config", timeout=8).get("config") or {}
            new = bar.ambilight_patch(cur, req.get("mode"), req.get("brightness"))
            c.request("PUT", "/v1/config", {"config": new}, timeout=10)
            # the TV rebuilds its Home when omarchytv.json changes, and that repaints the LEDs and the lights hub
            self.emit("toast", message="Ambilight set: the TV repaints it with its Home")
        elif action == "run":
            self._tv_request("ha.run", {"entity_id": req.get("entity_id")})
            self.emit("toast", message="Done")
        elif action == "push":   # v2.23 the TV's "Push" row: paint the lights with the theme now
            c.request("POST", "/v1/lights/push", {}, timeout=8)
            self.emit("toast", message="Lights painted with the theme")
        view = {"ambilight": None, "ha": None, "lights": [], "scenes": [], "errors": {}, "hub": None}
        if "lights" in ((self.state.get("capabilities") if isinstance(self.state, dict) else None) or []):
            try:
                view["hub"] = c.request("GET", "/v1/lights", timeout=8)   # the TV's lights hub: kind and a status line
            except (link.LinkError, ValueError) as e:
                view["errors"]["hub"] = str(e)[:120]
        try:
            view["ambilight"] = bar.ambilight_view(c.request("GET", "/v1/config", timeout=8).get("config") or {})
        except (link.LinkError, ValueError) as e:
            view["errors"]["ambilight"] = str(e)[:120]
        try:
            view["ha"] = self._tv_request("ha.status")
            if view["ha"].get("configured"):
                for dom, key in (("light", "lights"), ("scene", "scenes")):
                    view[key] = (self._tv_request("ha.states", {"domain": dom}).get("entities") or [])[:24]
        except ValueError as e:
            view["errors"]["ha"] = str(e)[:120]
        self.publish(lights=view)

    def _target(self):
        from . import actions
        c = self._client()
        if c:
            return actions.Android(c)
        if (self.state.get("native") or {}).get("paired"):
            return actions.Native(self._bridge_call)
        raise ValueError("no TV: pair an Android TV, or an LG / Samsung TV on the bridge")

    def _macros_view(self) -> list:
        from . import actions
        return [{"name": k, "plan": [actions.describe(s) for s in v], "builtin": k in actions.BUILTIN}
                for k, v in actions.macros().items()]

    def _remote_steps(self, op: str, req: dict) -> None:
        """v2.23 macros (one click) and "Tell the TV": plain words, else the PC's AI, become steps the user sees
        (state.tell) and runs with Do it. Steps run on a thread: waits and repeats take a few seconds."""
        from . import actions

        def run_bg(steps, label):
            t = self._target()

            def go():
                res = actions.run(t, steps)
                bad = [r for r in res if not r["ok"]]
                self.emit("toast", message=(f"{label}: done" if not bad else f"{label}: {bad[0]['step']}: {bad[0]['error']}")[:160])
            threading.Thread(target=go, daemon=True).start()

        if op == "macros":
            self.publish(macros=self._macros_view())
        elif op == "macro":
            hit = actions.find_macro(str(req.get("name", "")))
            if not hit:
                raise ValueError("no such macro")
            run_bg(hit[1], hit[0])
        elif op == "macro_save":
            steps = (self.state.get("tell") or {}).get("steps")
            if not steps:
                raise ValueError("plan something first, then save it")
            actions.save_macro(str(req.get("name", "")), steps)
            self.publish(macros=self._macros_view())
            self.emit("toast", message="Macro saved")
        elif op == "macro_remove":
            actions.remove_macro(str(req.get("name", "")))
            self.publish(macros=self._macros_view())
        elif op == "tell":
            text = " ".join(str(req.get("text", "")).split())[:300]
            if not text:
                return
            steps = [] if req.get("ai") else actions.plan_from_words(text)
            if steps:
                self.publish(tell={"text": text, "via": "words", "steps": steps, "plan": [actions.describe(s) for s in steps]})
                return
            self.publish(tell={"text": text, "via": "ai", "busy": True, "steps": [], "plan": []})

            def think():
                try:
                    t = self._target()
                    plan = actions.plan_with_ai(lambda system, user: self.assistant.ask(user, system=system)["text"], text, t.apps())
                    tell = {"text": text, "via": "ai", "steps": plan, "plan": [actions.describe(s) for s in plan]}
                    if not plan:
                        tell["error"] = "nothing to do on the TV for that"
                except Exception as e:   # no AI signed in, a plan outside the list: say so, run nothing
                    tell = {"text": text, "via": "ai", "steps": [], "plan": [], "error": str(e)[:160]}
                self.publish(tell=tell)
            threading.Thread(target=think, daemon=True).start()
        elif op == "tell_run":
            steps = (self.state.get("tell") or {}).get("steps")
            if not steps:
                raise ValueError("nothing planned")
            run_bg(actions.check(steps), "Done on the TV")
            self.publish(tell=None)
        elif op == "tell_cancel":
            self.publish(tell=None)

    def _native_on(self, op: str) -> bool:
        return op == "native" or bool((self.state.get("native") or {}).get("paired"))

    def _native(self, op: str, req: dict) -> None:
        """v2.23 the LG / Samsung TV's own remote (omarchy-tv native, through the bridge): keys, apps, channel
        up/down, pairing with the TV's own prompt. Publishes state.native and, with no Android TV, its capabilities."""
        if op == "native":
            action = str(req.get("action", "status"))
            if action == "pair":
                kind, host = str(req.get("kind", "")), str(req.get("host", "")).strip()
                if kind not in ("lg", "samsung") or not host:
                    raise ValueError("LG or Samsung, and the TV's name or address")
                self.emit("toast", message="Answer the prompt on the TV…")
                self._bridge_call("POST", "/v1/native/pair", {"kind": kind, "host": host}, timeout=75)
            elif action == "forget":
                self._bridge_call("POST", "/v1/native/forget", {})
            elif action != "status":
                raise ValueError("status, pair or forget")
            nat = self._bridge_call("GET", "/v1/native")
            nat = {k: nat.get(k) for k in ("paired", "kind", "host", "capabilities")}
            self.publish(native=nat, **({} if self._client() else {"capabilities": nat.get("capabilities") or []}))
        elif op == "key":
            key = str(req.get("key", ""))
            if key not in NATIVE_KEYS:
                raise ValueError(f"unknown key {key}")
            self._bridge_call("POST", "/v1/native/key", {"key": key})
        elif op == "launch":
            self._bridge_call("POST", "/v1/native/launch", {"id": str(req.get("package", ""))[:120]})
        elif op == "apps":
            got = self._bridge_call("GET", "/v1/native/apps", timeout=15).get("apps") or []
            self.publish(apps=[{"package": a.get("id", ""), "label": a.get("label", "")} for a in got][:200])
        elif op == "channel":
            if req.get("step") not in (1, -1):
                raise ValueError("this TV takes channel up / down from the PC")
            self._bridge_call("POST", "/v1/native/channel", {"step": req["step"]})

    def _tv_own(self, c, op: str, req: dict) -> None:
        """v2.23 the TV's microphone, channels and inputs. The TV answers 409 when it cannot (no recognizer, no
        listings or permission, no TV Input Framework); the widget shows those controls only with the capability."""
        if op == "listen":
            c.request("POST", "/v1/assistant/listen", {}, timeout=8)
            self.emit("toast", message="Listening on the TV: speak to it")
        elif op == "channels":
            self.publish(channels=(c.request("GET", "/v1/tv/channels", timeout=10).get("channels") or [])[:500])
        elif op == "channel":
            body = bar.channel_body(req)
            c.request("POST", "/v1/tv/channel", body, timeout=8)
        elif op == "inputs":
            self.publish(inputs=(c.request("GET", "/v1/tv/inputs", timeout=10).get("inputs") or [])[:32])
        elif op == "input":
            iid = str(req.get("id", ""))
            if not iid or len(iid) > 200:
                raise ValueError("an input id")
            c.request("POST", "/v1/tv/input", {"id": iid}, timeout=8)

    def _tool(self, tool: str, args: dict) -> None:
        """A PC-side omarchy-link command (bar.tool_argv): its last line comes back as a toast."""
        argv = [os.environ.get("OMARCHY_LINK_BIN", sys.argv[0])] + bar.tool_argv(tool, args)
        r = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        lines = [x.strip() for x in (r.stdout + "\n" + r.stderr).splitlines() if x.strip()]
        msg = (lines[-1] if lines else ("Done" if r.returncode == 0 else f"Failed ({r.returncode})"))[:160]
        self._reload_cfg()
        self.publish(extras=bar.extras_view(self.cfg), aiSettings=bar.ai_settings(self.cfg))
        if r.returncode != 0:
            raise ValueError(msg)
        self.emit("toast", message=msg)

    def _grokbot(self, action: str, req: dict) -> None:
        """@tcballard's Agent Desktop (the Grok Bot companion): what it shows, its roster, asking it from here (the
        same helper the TV's Grok Bot tile uses) and its roster sync."""
        if action == "ask":
            text = " ".join(str(req.get("text", "")).split())[:500]
            if not text:
                return
            self.publish(grokReply={"question": text[:120], "busy": True})
            try:
                res = grokbot.ask(self.cfg, text, req.get("bot") or None)
            except grokbot.GrokbotError as e:
                self.publish(grokReply={"question": text[:120], "busy": False, "error": str(e)[:160]})
                return
            self.publish(grokReply={"question": text[:120], "busy": False, "bot": res.get("bot"), "mode": res.get("mode"),
                                    "text": res.get("text") or res.get("note") or ({"sent": "Sent: the bot answers in its own window",
                                                                 "ipc": "Asked: the answer shows in the companion's bubble"}
                                                                .get(res.get("mode"), ""))})
        elif action == "sync":
            try:
                r = grokbot.sync_roster(self.cfg)
                self.emit("toast", message=f"Roster synced: {r['bots']} bots")
            except grokbot.GrokbotError as e:
                raise ValueError(str(e)[:160]) from e
            self.grokbot_sig = None
            c = self._client()
            if c:
                self.push_grokbot(c)
        info = grokbot.detect(self.cfg)
        self.publish(grokbot=bar.grokbot_view(self.cfg),
                     grokInfo={"installed": info["installed"], "mode": "relay" if info["relay"] else ("ipc" if info["ipc"] else "offline"),
                               "version": info["version"], "compat": info["compat"], "dispatch": info["dispatch"],
                               "roster": [{k: b.get(k) for k in ("id", "name", "shortName", "avatarColor")} for b in grokbot.roster(self.cfg)][:12]
                               if info["installed"] else []})

    def _type(self, mode: str, text: str) -> None:
        """"Type on TV": the PC keyboard's text reaches the TV the ways the TV takes text today (no key events for
        letters exist in the protocol): on screen (cast --text), as a notification, or as a YouTube search."""
        text = " ".join(str(text or "").split())[:500]
        if not text:
            return
        exe = os.environ.get("OMARCHY_LINK_BIN", sys.argv[0])
        if mode == "notify":
            self.handle_op({"op": "notify", "text": text[:200]})
        elif mode == "search":
            from urllib.parse import quote_plus
            self._cast_run([exe, "cast", "https://www.youtube.com/results?search_query=" + quote_plus(text)], "YouTube: " + text[:40])
        elif mode == "text":
            self._cast_run([exe, "cast", "--text", text], text[:40])
        else:
            raise ValueError("text, notify or search")

    def _ask_record(self, question: str, provider: str | None, error: str | None, source: str = "tv") -> None:
        self.ask_history.appendleft({"at": time.strftime("%H:%M"), "question": question, "provider": provider,
                                     "ok": error is None, "error": error, "from": source})
        if self._watching():
            self.publish(assistant=self._assistant_view())

    def pair(self, address: str, port: int, code: str) -> None:
        netcheck.check_host(address, not self.cfg.get("allowOtherSubnets"))
        self.publish(pairing=True, error="")
        info = link.probe(address, port)
        tv = link.pair(address, port, code, self.pairing.pc_id, self.pairing.pc_name)
        tv["name"] = tv.get("name") or info.get("name")
        self.pairing.set_tv(tv)
        self.client = None
        self.publish(paired=True, pairing=False, tv=self._tv_public())
        self.wake.set()

    def stdin_loop(self, wait_for_eof: bool = True) -> None:
        """Handle JSON lines from stdin until it is closed.

        A closed stdin normally means the widget that spawned us is gone, so the session ends. With ``--daemon``
        (systemd, /dev/null) EOF is ignored and the session keeps running, which is what #79 asked for.
        """
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
            except ValueError:
                req = {"op": "key", "key": line}  # plain "home", "back"... like the TV remote plugins
            threading.Thread(target=self.handle_op, args=(req,), daemon=True).start()
        if wait_for_eof:
            self.stop.set()
            self.wake.set()
            return
        # #79 --daemon: stdin belongs to a service, not to a widget, so its EOF says nothing: stay up.
        self.log("stdin chiuso: la sessione resta attiva (SIGTERM o Ctrl-C per fermarla)")
        while not self.stop.wait(3600):
            pass   # the other loops do the work; this thread just keeps the process alive

    def run(self, daemon: bool = False) -> int:
        self.publish()
        threading.Thread(target=self.connection_loop, daemon=True).start()
        threading.Thread(target=self.ticker, daemon=True).start()
        threading.Thread(target=self.agent_loop, daemon=True).start()
        self.stdin_loop(wait_for_eof=not daemon)
        return 0
