"""v2.26 the TV remote controls the PC (opt-in, OFF by default).

The TV sends "pc_remote_key" {"key": "play_pause"} while its PC control mode is on (omarchytv.json "pcRemote": true,
toggle Up Up Down). The PC acts only when "pc_remote": {"enabled": true} and only on keys in its allowlist.
Each allowed key maps to one fixed action, never a shell command:

  {"mpv": "play_pause"}            mpv IPC socket (JSON IPC), e.g. cycle pause
  {"hypr": "workspace_next"}       hyprctl dispatch, from a fixed table only

config.json:
  "pc_remote": {"enabled": false,
                "allow": ["play_pause", "next", "previous", "left", "right", "up", "down", "select", "back"],
                "mpv_socket": "/run/user/1000/mpv.sock",
                "map": {"play_pause": {"mpv": "play_pause"}, "right": {"hypr": "focus_right"}}}
"""
from __future__ import annotations

import json
import os
import socket
import subprocess

MPV_ACTIONS = {
    "play_pause": ["cycle", "pause"],
    "play": ["set", "pause", "no"],
    "pause": ["set", "pause", "yes"],
    "stop": ["stop"],
    "next": ["playlist-next"],
    "previous": ["playlist-prev"],
    "seek_forward": ["seek", 10],
    "seek_back": ["seek", -10],
    "volume_up": ["add", "volume", 5],
    "volume_down": ["add", "volume", -5],
    "fullscreen": ["cycle", "fullscreen"],
}
HYPR_ACTIONS = {
    "workspace_next": ["workspace", "e+1"],
    "workspace_prev": ["workspace", "e-1"],
    "focus_left": ["movefocus", "l"],
    "focus_right": ["movefocus", "r"],
    "focus_up": ["movefocus", "u"],
    "focus_down": ["movefocus", "d"],
    "fullscreen": ["fullscreen", "0"],
}
DEFAULT_ALLOW = ["play_pause", "next", "previous", "left", "right", "up", "down", "select", "back"]
DEFAULT_MAP = {
    "play_pause": {"mpv": "play_pause"},
    "play": {"mpv": "play"},
    "pause": {"mpv": "pause"},
    "stop": {"mpv": "stop"},
    "next": {"mpv": "next"},
    "previous": {"mpv": "previous"},
    "fast_forward": {"mpv": "seek_forward"},
    "rewind": {"mpv": "seek_back"},
    "select": {"mpv": "play_pause"},
    "left": {"hypr": "focus_left"},
    "right": {"hypr": "focus_right"},
    "up": {"hypr": "focus_up"},
    "down": {"hypr": "focus_down"},
    "back": {"hypr": "fullscreen"},
}
KEYS = {"up", "down", "left", "right", "select", "back", "play_pause", "play", "pause", "stop", "next", "previous",
        "rewind", "fast_forward"}


def _conf(cfg: dict) -> dict:
    c = cfg.get("pc_remote")
    return c if isinstance(c, dict) else {}


def is_enabled(cfg: dict) -> bool:
    return bool(_conf(cfg).get("enabled", False))


def set_enabled(cfg: dict, enabled: bool) -> dict:
    cfg = dict(cfg)
    c = dict(_conf(cfg))
    c["enabled"] = bool(enabled)
    cfg["pc_remote"] = c
    return cfg


def allowlist(cfg: dict) -> set[str]:
    a = _conf(cfg).get("allow", DEFAULT_ALLOW)
    return {str(k) for k in a if str(k) in KEYS} if isinstance(a, list) else set(DEFAULT_ALLOW)


def mapping(cfg: dict) -> dict:
    m = dict(DEFAULT_MAP)
    user = _conf(cfg).get("map")
    if isinstance(user, dict):
        for k, v in user.items():
            if k in KEYS and isinstance(v, dict):
                m[k] = v
    return m


def mpv_socket(cfg: dict) -> str:
    s = str(_conf(cfg).get("mpv_socket") or "")
    if s:
        return os.path.expanduser(s)
    rt = os.environ.get("XDG_RUNTIME_DIR") or ""
    return os.path.join(rt, "mpv.sock") if rt else ""


def mpv_command(path: str, command: list, timeout: float = 2.0) -> bool:
    if not path or not os.path.exists(path):
        return False
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            s.connect(path)
            s.sendall((json.dumps({"command": command}) + "\n").encode())
            try:
                s.recv(4096)
            except OSError:
                pass
        return True
    except OSError:
        return False


def hypr_dispatch(args: list, run=subprocess.run) -> bool:
    try:
        r = run(["hyprctl", "dispatch", *args], capture_output=True, text=True, timeout=3)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def handle_key(key: str, cfg: dict, mpv=mpv_command, hypr=hypr_dispatch) -> dict:
    key = str(key or "")
    if not is_enabled(cfg):
        return {"ok": False, "skipped": "disabled"}
    if key not in KEYS:
        return {"ok": False, "skipped": "unknown_key"}
    if key not in allowlist(cfg):
        return {"ok": False, "skipped": "not_allowed", "key": key}
    act = mapping(cfg).get(key)
    if not isinstance(act, dict):
        return {"ok": False, "skipped": "unmapped", "key": key}
    if "mpv" in act:
        cmd = MPV_ACTIONS.get(str(act["mpv"]))
        if cmd is None:
            return {"ok": False, "skipped": "unknown_action", "key": key}
        ok = mpv(mpv_socket(cfg), cmd)
        return {"ok": bool(ok), "key": key, "target": "mpv", "action": act["mpv"]}
    if "hypr" in act:
        args = HYPR_ACTIONS.get(str(act["hypr"]))
        if args is None:
            return {"ok": False, "skipped": "unknown_action", "key": key}
        ok = hypr(list(args))
        return {"ok": bool(ok), "key": key, "target": "hyprland", "action": act["hypr"]}
    return {"ok": False, "skipped": "unknown_action", "key": key}
