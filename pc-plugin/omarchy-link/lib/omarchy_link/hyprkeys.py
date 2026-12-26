"""v2.23 the PC keyboard as the TV remote: a Hyprland submap. SUPER+ALT+T enters "TV mode" (a notification says
so), then the arrows, Enter, Backspace, Space, + and -, M, H, PgUp / PgDn and the digits drive the TV until Escape.
Outside TV mode nothing changes, so it cannot clash with Omarchy's own bindings.

`omarchy-link tv-keys install` writes ~/.config/hypr/omarchy-tv-keys.conf (or omarchy-tv-keys.lua on Omarchy 4.6+
where hyprland.lua is the entrypoint); with --apply it also adds one load line once and reloads Hyprland.
`tv-keys remove` takes both variants away.
"""
from __future__ import annotations

import os
import shlex
import subprocess
from pathlib import Path

HYPR = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "hypr"
FILE = HYPR / "omarchy-tv-keys.conf"
MAIN = HYPR / "hyprland.conf"
SOURCE = "source = ~/.config/hypr/omarchy-tv-keys.conf   # OmarchyTV: SUPER+ALT+T = TV mode"
LUA_FILE = HYPR / "omarchy-tv-keys.lua"
LUA_MAIN = HYPR / "hyprland.lua"
LUA_REQUIRE = 'require("hypr.omarchy-tv-keys")   -- OmarchyTV: SUPER+ALT+T = TV mode'
# (Hyprland key, remote key, repeat while held)
KEYS = [("up", "up", True), ("down", "down", True), ("left", "left", True), ("right", "right", True),
        ("Return", "select", False), ("KP_Enter", "select", False), ("BackSpace", "back", False), ("h", "home", False),
        ("space", "play_pause", False), ("plus", "volume_up", True), ("equal", "volume_up", True),
        ("minus", "volume_down", True), ("m", "mute", False), ("Prior", "channel_up", False),
        ("Next", "channel_down", False), ("s", "settings", False), ("i", "input", False)] + \
       [(str(d), str(d), False) for d in range(10)]


def _lua_paths() -> tuple[Path, Path]:
    lua_file = LUA_FILE if LUA_FILE.parent == HYPR else HYPR / "omarchy-tv-keys.lua"
    lua_main = LUA_MAIN if LUA_MAIN.parent == HYPR else HYPR / "hyprland.lua"
    return lua_file, lua_main


def _use_lua() -> bool:
    _, lua_main = _lua_paths()
    return lua_main.exists() and not MAIN.exists()


def _lua_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def conf(exe: str) -> str:
    q = shlex.quote(exe)
    lines = ["# OmarchyTV: the keyboard as the TV remote (omarchy-link tv-keys). Written by omarchy-link; edit freely.",
             "bind = SUPER ALT, T, exec, notify-send -t 2500 'TV mode' 'Arrows, Enter, Backspace, + -, M, digits. Esc to leave.'",
             "bind = SUPER ALT, T, submap, omarchytv", "submap = omarchytv"]
    for hk, rk, rep in KEYS:
        lines.append(f"{'binde' if rep else 'bind'} = , {hk}, exec, {q} key {rk} --quiet")
    lines += ["bind = , escape, submap, reset", "bind = SUPER ALT, T, submap, reset", "submap = reset", ""]
    return "\n".join(lines)


def lua_conf(exe: str) -> str:
    q = shlex.quote(exe)
    lines = [
        "-- OmarchyTV: the keyboard as the TV remote (omarchy-link tv-keys). Written by omarchy-link; edit freely.",
        'hl.bind("SUPER + ALT + T", function()',
        '  hl.exec_cmd("notify-send -t 2500 \'TV mode\' \'Arrows, Enter, Backspace, + -, M, digits. Esc to leave.\'")',
        '  hl.dispatch(hl.dsp.submap("omarchytv"))',
        'end, { description = "TV mode (OmarchyTV)" })',
        "",
        'hl.define_submap("omarchytv", "ESCAPE", function()',
    ]
    for hk, rk, rep in KEYS:
        cmd = _lua_str(f"{q} key {rk} --quiet")
        opts = ", { repeating = true }" if rep else ""
        lines.append(f"  hl.bind({_lua_str(hk)}, hl.dsp.exec_cmd({cmd}){opts})")
    lines += [
        '  hl.bind("SUPER + ALT + T", hl.dsp.submap("reset"))',
        "end)",
        "",
    ]
    return "\n".join(lines)


def render(exe: str) -> str:
    return lua_conf(exe) if _use_lua() else conf(exe)


def install(exe: str, apply: bool = False) -> list[str]:
    HYPR.mkdir(parents=True, exist_ok=True)
    if _use_lua():
        target, main_path, load_line, marker = (*_lua_paths(), LUA_REQUIRE, "omarchy-tv-keys")
        target.write_text(lua_conf(exe), encoding="utf-8")
    else:
        target, main_path, load_line, marker = FILE, MAIN, SOURCE, "omarchy-tv-keys.conf"
        target.write_text(conf(exe), encoding="utf-8")
    done = [f"wrote {target}"]
    if apply:
        try:
            main = main_path.read_text(encoding="utf-8")
        except OSError:
            main = ""
        if marker not in main:
            with open(main_path, "a", encoding="utf-8") as f:
                f.write(("" if main.endswith("\n") or not main else "\n") + load_line + "\n")
            done.append(f"added one load line to {main_path}")
        _reload()
    else:
        done.append(f"add this line to {main_path}: {load_line}")
    return done


def remove() -> list[str]:
    done = []
    lua_file, lua_main = _lua_paths()
    for main_path, target, marker in (
        (MAIN, FILE, "omarchy-tv-keys.conf"),
        (lua_main, lua_file, "omarchy-tv-keys"),
    ):
        try:
            lines = main_path.read_text(encoding="utf-8").splitlines(keepends=True)
            keep = [x for x in lines if marker not in x]
            if len(keep) != len(lines):
                main_path.write_text("".join(keep), encoding="utf-8")
                done.append(f"removed the load line from {main_path}")
        except OSError:
            pass
        if target.exists():
            target.unlink()
            done.append(f"removed {target}")
    _reload()
    return done or ["nothing to remove"]


def _reload() -> None:
    try:
        subprocess.run(["hyprctl", "reload"], stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        pass
