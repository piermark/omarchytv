"""The LG or Samsung TV's own remote, from the PC: keys, apps, channels and text, when the OmarchyTV app is not
enough (it cannot press keys in other apps). One TV at a time, paired once with the TV's own on-screen prompt.

LG webOS: SSAP on wss :3001 (ws :3000 on older TVs). Pairing asks for these permissions with an unsigned
manifest; a TV that refuses one of them answers that call with an error, and the rest keep working. Keys go
through the pointer input socket the TV hands out.
Samsung Tizen: the remote control channel on wss :8002; the TV shows "Allow" and hands out a token.

The pairing (the LG client key or the Samsung token, and the TV certificate's SHA-256) is kept in
~/.config/omarchy-tv/native-remote.json, mode 0600. Nothing is logged or printed.
"""
from __future__ import annotations

import base64
import json
import os
import re
from pathlib import Path

from . import wsclient

STORE = Path.home() / ".config/omarchy-tv/native-remote.json"
NAME = "OmarchyTV"

KEYS = ("home", "back", "up", "down", "left", "right", "select", "play_pause", "play", "pause", "stop", "next",
        "previous", "rewind", "fast_forward", "volume_up", "volume_down", "mute", "settings", "input", "info",
        "channel_up", "channel_down", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9")
LG_BUTTONS = {"home": "HOME", "back": "BACK", "up": "UP", "down": "DOWN", "left": "LEFT", "right": "RIGHT",
              "select": "ENTER", "play_pause": "PLAY", "play": "PLAY", "pause": "PAUSE", "stop": "STOP",
              "rewind": "REWIND", "fast_forward": "FASTFORWARD", "volume_up": "VOLUMEUP", "volume_down": "VOLUMEDOWN",
              "mute": "MUTE", "settings": "MENU", "input": "INPUT_HUB", "info": "INFO", "channel_up": "CHANNELUP",
              "channel_down": "CHANNELDOWN", **{str(d): str(d) for d in range(10)}}
LG_URIS = {"next": "ssap://media.controls/fastForward", "previous": "ssap://media.controls/rewind"}
SAMSUNG_KEYS = {"home": "KEY_HOME", "back": "KEY_RETURN", "up": "KEY_UP", "down": "KEY_DOWN", "left": "KEY_LEFT",
                "right": "KEY_RIGHT", "select": "KEY_ENTER", "play_pause": "KEY_PLAY", "play": "KEY_PLAY",
                "pause": "KEY_PAUSE", "stop": "KEY_STOP", "next": "KEY_FF", "previous": "KEY_REWIND",
                "rewind": "KEY_REWIND", "fast_forward": "KEY_FF", "volume_up": "KEY_VOLUP", "volume_down": "KEY_VOLDOWN",
                "mute": "KEY_MUTE", "settings": "KEY_MENU", "input": "KEY_SOURCE", "info": "KEY_INFO",
                "channel_up": "KEY_CHUP", "channel_down": "KEY_CHDOWN", **{str(d): f"KEY_{d}" for d in range(10)}}
LG_PERMISSIONS = ["LAUNCH", "READ_INSTALLED_APPS", "CONTROL_AUDIO", "CONTROL_INPUT_MEDIA_PLAYBACK", "CONTROL_INPUT_TV",
                  "CONTROL_MOUSE_AND_KEYBOARD", "CONTROL_INPUT_TEXT", "READ_TV_CHANNEL_LIST", "READ_CURRENT_CHANNEL"]
HOST = re.compile(r"^[A-Za-z0-9.-]{1,253}$|^\[?[0-9A-Fa-f:]{2,39}\]?$")
APP_ID = re.compile(r"^[A-Za-z0-9._-]{1,120}$")


class NativeError(ValueError):
    pass


# ---------------------------------------------------------------- the pairing on disk (0600)
def load() -> dict:
    try:
        d = json.loads(STORE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) and d.get("kind") in ("lg", "samsung") else {}
    except (OSError, ValueError):
        return {}


def save(d: dict) -> None:
    STORE.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(STORE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(d, f)
    os.chmod(STORE, 0o600)


def forget() -> bool:
    try:
        STORE.unlink()
        return True
    except FileNotFoundError:
        return False


def public(d: dict | None = None) -> dict:
    """What the PC tools may show: kind, host and what works. Never the key or the token."""
    d = load() if d is None else d
    if not d:
        return {"paired": False}
    caps = ["launch", "apps", "key:text"] + ["key:" + k for k in KEYS] + ["tv:channels"]
    return {"paired": True, "kind": d["kind"], "host": d["host"], "name": d.get("name", ""), "capabilities": caps}


def check_host(host: str) -> str:
    h = str(host or "").strip()
    if not HOST.match(h):
        raise NativeError("host: a TV name or address, like tv.local")
    return h.strip("[]")


# ---------------------------------------------------------------- LG webOS (SSAP)
class Lg:
    def __init__(self, host: str, store: dict | None = None, dial=wsclient.connect):
        self.host, self.store, self.dial = check_host(host), store or {}, dial
        self.c = None
        self.seq = 0

    def _open(self):
        last = None
        for url in (f"wss://{self.host}:3001", f"ws://{self.host}:3000"):
            try:
                return self.dial(url, timeout=8, origin=None, pin=self.store.get("pin", "") if url.startswith("wss") else ""), url
            except OSError as e:
                last = e
        raise NativeError(f"no LG TV answers on {self.host} (3001 / 3000): {last}")

    def register(self, timeout_s: int = 60) -> dict:
        """Pairs (the TV shows its own allow prompt the first time) and returns the store to keep."""
        self.c, url = self._open()
        payload = {"forcePairing": False, "pairingType": "PROMPT",
                   "manifest": {"manifestVersion": 1, "appVersion": "1.0", "appId": "com.omarchytv.pc", "vendorId": "omarchytv",
                                "localizedAppNames": {"": NAME}, "permissions": LG_PERMISSIONS}}
        if self.store.get("key"):
            payload["client-key"] = self.store["key"]
        self.c.send_text(json.dumps({"type": "register", "id": "reg0", "payload": payload}))
        self.c.sock.settimeout(timeout_s)
        while True:
            m = json.loads(self.c.recv())
            if m.get("type") == "registered":
                key = (m.get("payload") or {}).get("client-key") or self.store.get("key")
                if not key:
                    raise NativeError("the TV did not hand out a client key")
                self.store = {"kind": "lg", "host": self.host, "key": key, "pin": self.c.fingerprint, "url": url}
                self.c.sock.settimeout(10)
                return self.store
            if m.get("type") == "error":
                raise NativeError("the TV said no: " + str(m.get("error", ""))[:120])
            # "response" with pairingType PROMPT: the prompt is on screen, keep waiting for "registered"

    def request(self, uri: str, payload: dict | None = None) -> dict:
        if self.c is None:
            self.register()
        self.seq += 1
        rid = f"r{self.seq}"
        self.c.send_text(json.dumps({"type": "request", "id": rid, "uri": uri, "payload": payload or {}}))
        while True:
            m = json.loads(self.c.recv())
            if m.get("id") != rid:
                continue
            if m.get("type") == "error":
                raise NativeError(f"{uri.rsplit('/', 1)[-1]}: " + str(m.get("error", ""))[:120])
            p = m.get("payload") or {}
            if p.get("returnValue") is False:
                raise NativeError(f"{uri.rsplit('/', 1)[-1]}: " + str(p.get("errorText", "refused"))[:120])
            return p

    def key(self, key: str) -> None:
        if key in LG_URIS:
            self.request(LG_URIS[key])
            return
        sock = self.request("ssap://com.webos.service.networkinput/getPointerInputSocket").get("socketPath", "")
        if not re.match(r"^wss?://", sock):
            raise NativeError("the TV gave no input socket")
        p = self.dial(sock, timeout=8, pin=self.store.get("pin", "") if sock.startswith("wss") else "")
        try:
            p.send_text(f"type:button\nname:{LG_BUTTONS[key]}\n\n")
        finally:
            p.close()

    def launch(self, app_id: str) -> None:
        self.request("ssap://system.launcher/launch", {"id": app_id})

    def apps(self) -> list:
        lp = self.request("ssap://com.webos.applicationManager/listLaunchPoints").get("launchPoints") or []
        return [{"id": a.get("id", ""), "label": str(a.get("title", ""))[:60]} for a in lp if a.get("id")][:200]

    def channel(self, step: int) -> None:
        self.request("ssap://tv/channelUp" if step > 0 else "ssap://tv/channelDown")

    def text(self, text: str, enter: bool) -> None:
        self.request("ssap://com.webos.service.ime/insertText", {"text": text, "replace": 0})
        if enter:
            self.request("ssap://com.webos.service.ime/sendEnterKey")

    def close(self):
        if self.c:
            self.c.close()


# ---------------------------------------------------------------- Samsung Tizen (remote control channel)
class Samsung:
    def __init__(self, host: str, store: dict | None = None, dial=wsclient.connect):
        self.host, self.store, self.dial = check_host(host), store or {}, dial
        self.c = None

    def register(self, timeout_s: int = 60) -> dict:
        name = base64.b64encode(NAME.encode()).decode()
        tok = self.store.get("token", "")
        url = f"wss://{self.host}:8002/api/v2/channels/samsung.remote.control?name={name}" + (f"&token={tok}" if tok else "")
        try:
            self.c = self.dial(url, timeout=8, pin=self.store.get("pin", ""))
        except OSError as e:
            raise NativeError(f"no Samsung TV answers on {self.host}:8002: {e}") from e
        self.c.sock.settimeout(timeout_s)
        while True:
            m = json.loads(self.c.recv())
            ev = m.get("event", "")
            if ev == "ms.channel.connect":
                tok = (m.get("data") or {}).get("token") or tok
                self.store = {"kind": "samsung", "host": self.host, "token": tok, "pin": self.c.fingerprint}
                self.c.sock.settimeout(10)
                return self.store
            if ev in ("ms.channel.unauthorized", "ms.channel.timeOut"):
                raise NativeError("the TV did not allow OmarchyTV (answer Allow on the TV)")

    def _send(self, msg: dict) -> None:
        if self.c is None:
            self.register()
        self.c.send_text(json.dumps(msg))

    def key(self, key: str) -> None:
        self._send({"method": "ms.remote.control", "params": {"Cmd": "Click", "DataOfCmd": SAMSUNG_KEYS[key],
                                                               "Option": "false", "TypeOfRemote": "SendRemoteKey"}})

    def launch(self, app_id: str) -> None:
        self._send({"method": "ms.channel.emit", "params": {"event": "ed.apps.launch", "to": "host",
                                                            "data": {"appId": app_id, "action_type": "NATIVE_LAUNCH"}}})

    def apps(self) -> list:
        self._send({"method": "ms.channel.emit", "params": {"event": "ed.installedApp.get", "to": "host"}})
        while True:
            m = json.loads(self.c.recv())
            if m.get("event") == "ed.installedApp.get":
                items = ((m.get("data") or {}).get("data")) or []
                return [{"id": a.get("appId", ""), "label": str(a.get("name", ""))[:60]} for a in items if a.get("appId")][:200]

    def channel(self, step: int) -> None:
        self.key("channel_up" if step > 0 else "channel_down")

    def text(self, text: str, enter: bool) -> None:
        self._send({"method": "ms.remote.control", "params": {"Cmd": base64.b64encode(text.encode()).decode(),
                                                               "DataOfCmd": "base64", "TypeOfRemote": "SendInputString"}})
        if enter:
            self.key("select")

    def close(self):
        if self.c:
            self.c.close()


# ---------------------------------------------------------------- one call, on the paired TV
def client(store: dict | None = None, dial=wsclient.connect):
    d = load() if store is None else store
    if not d:
        raise NativeError("no LG or Samsung TV paired: omarchy-tv native pair --lg tv.local (or --samsung)")
    return (Lg if d["kind"] == "lg" else Samsung)(d["host"], d, dial)


def pair(kind: str, host: str, dial=wsclient.connect) -> dict:
    t = (Lg if kind == "lg" else Samsung)(host, {}, dial)
    try:
        st = t.register()
    finally:
        t.close()
    save(st)
    return public(st)


def call(action: str, arg=None, enter: bool = False, store: dict | None = None, dial=wsclient.connect):
    """key <name> | launch <app id> | apps | channel <1|-1> | text <≤500>. Returns the apps list or None."""
    t = client(store, dial)
    try:
        if action == "key":
            if arg not in KEYS:
                raise NativeError(f"unknown key {arg}")
            t.key(arg)
        elif action == "launch":
            if not APP_ID.match(str(arg or "")):
                raise NativeError("an app id")
            t.launch(arg)
        elif action == "apps":
            return t.apps()
        elif action == "channel":
            if arg not in (1, -1):
                raise NativeError("step: 1 or -1")
            t.channel(arg)
        elif action == "text":
            s = " ".join(str(arg or "").split())[:500]
            if not s:
                raise NativeError("some text")
            t.text(s, enter)
        else:
            raise NativeError("key, launch, apps, channel or text")
    finally:
        t.close()
    return None


USAGE = """omarchy-tv native pair --lg HOST | --samsung HOST   pair once (answer the prompt on the TV)
omarchy-tv native status | forget
omarchy-tv native key KEY            home back up down left right select volume_up … channel_up 0-9 input settings
omarchy-tv native launch APP_ID      omarchy-tv native apps
omarchy-tv native channel up|down    omarchy-tv native text "…" [--enter]"""


def run(args, say=print, dial=wsclient.connect) -> int:
    if not args:
        say(USAGE)
        return 2
    cmd, rest = args[0], args[1:]
    try:
        if cmd == "pair":
            kind = "lg" if "--lg" in rest else "samsung" if "--samsung" in rest else ""
            flag = "--" + kind
            if not kind or rest.index(flag) + 1 >= len(rest):
                say(USAGE)
                return 2
            say("Answer the prompt on the TV…")
            p = pair(kind, rest[rest.index(flag) + 1], dial)
            say(f"✓ paired with the {'LG' if kind == 'lg' else 'Samsung'} TV at {p['host']}")
        elif cmd == "status":
            p = public()
            say(f"{p['kind']} TV at {p['host']}" if p["paired"] else "no LG or Samsung TV paired")
        elif cmd == "forget":
            say("forgotten" if forget() else "nothing to forget")
        elif cmd == "key" and rest:
            call("key", rest[0], dial=dial)
        elif cmd == "launch" and rest:
            call("launch", rest[0], dial=dial)
        elif cmd == "apps":
            for a in call("apps", dial=dial) or []:
                say(f"{a['id']}\t{a['label']}")
        elif cmd == "channel" and rest and rest[0] in ("up", "down"):
            call("channel", 1 if rest[0] == "up" else -1, dial=dial)
        elif cmd == "text" and rest:
            call("text", " ".join(a for a in rest if a != "--enter"), enter="--enter" in rest, dial=dial)
        else:
            say(USAGE)
            return 2
    except (NativeError, OSError) as e:
        say(f"✗ {e}")
        return 1
    return 0
