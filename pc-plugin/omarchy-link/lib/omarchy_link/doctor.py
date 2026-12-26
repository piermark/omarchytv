"""Read-only diagnostics for omarchy-link: `omarchy-link doctor`.

Prints what is set up on this PC (pairing, Hyprland config style, TV mode keys) and changes nothing: files are only
read, never created, chmod'ed or rewritten, and no token, address or secret is printed.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from . import hyprkeys


def _state_dir() -> Path:
    home = Path(os.environ.get("HOME") or Path.home())
    return Path(os.environ.get("XDG_STATE_HOME") or home / ".local/state") / "omarchy-link"


def _read_json(p: Path) -> dict | None:
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def checks() -> list[tuple[str, str, str]]:
    """[(level, name, detail)] with level ok | info | warn."""
    out: list[tuple[str, str, str]] = []
    pairing = _state_dir() / "pairing.json"
    if not pairing.exists():
        out.append(("info", "pairing", "not paired yet (run: omarchy-link pair)"))
    else:
        data = _read_json(pairing)
        if data is None:
            out.append(("warn", "pairing", "pairing.json exists but cannot be read as JSON"))
        else:
            tv = data.get("tv")
            paired = bool(isinstance(tv, dict) and tv.get("token"))
            out.append(("ok" if paired else "info", "pairing", "paired with a TV" if paired else "not paired yet (run: omarchy-link pair)"))
        try:
            mode = pairing.stat().st_mode & 0o777
            if mode & 0o077:
                out.append(("warn", "pairing file", f"permissions {mode:o}, expected 600"))
            else:
                out.append(("ok", "pairing file", "permissions 600"))
        except OSError:
            pass

    lua_main, conf_main = hyprkeys.LUA_MAIN, hyprkeys.MAIN
    lua_file = getattr(hyprkeys, "LUA_FILE", hyprkeys.HYPR / "omarchy-tv-keys.lua")
    if lua_main.exists() and not conf_main.exists():
        style, main, keys, marker = "lua", lua_main, lua_file, "omarchy-tv-keys"
    elif conf_main.exists():
        style, main, keys, marker = "conf", conf_main, hyprkeys.FILE, "omarchy-tv-keys.conf"
    else:
        style, main, keys, marker = "none", None, None, ""
    out.append(("ok" if style != "none" else "info", "hyprland",
                {"lua": "Lua config (hyprland.lua)", "conf": "classic config (hyprland.conf)",
                 "none": "no hyprland.lua or hyprland.conf found"}[style]))
    if main is not None:
        try:
            text = main.read_text(encoding="utf-8")
        except OSError:
            text = ""
        written = keys.exists()
        loaded = marker in text
        if written and loaded:
            out.append(("ok", "tv-keys", f"TV mode installed and loaded from {main.name}"))
        elif written:
            out.append(("warn", "tv-keys", f"{keys.name} exists but {main.name} does not load it (run: omarchy-link tv-keys install --apply)"))
        elif loaded:
            out.append(("warn", "tv-keys", f"{main.name} loads omarchy-tv-keys but {keys.name} is missing"))
        else:
            out.append(("info", "tv-keys", "TV mode not installed (optional: omarchy-link tv-keys install --apply)"))
        other = hyprkeys.FILE if style == "lua" else lua_file
        if other.exists():
            out.append(("info", "tv-keys", f"{other.name} is left over from the other config style and is not used"))
    return out


def report() -> tuple[list[str], bool]:
    rows = checks()
    mark = {"ok": "✓", "info": "·", "warn": "!"}
    lines = ["omarchy-link doctor (read-only)"]
    lines += [f" {mark[lvl]} {name}: {detail}" for lvl, name, detail in rows]
    return lines, not any(lvl == "warn" for lvl, _, _ in rows)
