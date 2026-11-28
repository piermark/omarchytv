"""v2.23 the PC keyboard as the TV remote: a Hyprland submap. SUPER+ALT+T enters "TV mode" (a notification says
so), then the arrows, Enter, Backspace, Space, + and -, M, H, PgUp / PgDn and the digits drive the TV until Escape.
Outside TV mode nothing changes, so it cannot clash with Omarchy's own bindings.

`omarchy-link tv-keys install` writes ~/.config/hypr/omarchy-tv-keys.conf; with --apply it also adds one
`source = …` line to hyprland.conf (once) and reloads Hyprland. `tv-keys remove` takes both away.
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
# (Hyprland key, remote key, repeat while held)
KEYS = [("up", "up", True), ("down", "down", True), ("left", "left", True), ("right", "right", True),
        ("Return", "select", False), ("KP_Enter", "select", False), ("BackSpace", "back", False), ("h", "home", False),
        ("space", "play_pause", False), ("plus", "volume_up", True), ("equal", "volume_up", True),
        ("minus", "volume_down", True), ("m", "mute", False), ("Prior", "channel_up", False),
        ("Next", "channel_down", False), ("s", "settings", False), ("i", "input", False)] + \
       [(str(d), str(d), False) for d in range(10)]


def conf(exe: str) -> str:
    q = shlex.quote(exe)
    lines = ["# OmarchyTV: the keyboard as the TV remote (omarchy-link tv-keys). Written by omarchy-link; edit freely.",
             "bind = SUPER ALT, T, exec, notify-send -t 2500 'TV mode' 'Arrows, Enter, Backspace, + -, M, digits. Esc to leave.'",
             "bind = SUPER ALT, T, submap, omarchytv", "submap = omarchytv"]
    for hk, rk, rep in KEYS:
        lines.append(f"{'binde' if rep else 'bind'} = , {hk}, exec, {q} key {rk} --quiet")
    lines += ["bind = , escape, submap, reset", "bind = SUPER ALT, T, submap, reset", "submap = reset", ""]
    return "\n".join(lines)


def install(exe: str, apply: bool = False) -> list[str]:
    HYPR.mkdir(parents=True, exist_ok=True)
    FILE.write_text(conf(exe), encoding="utf-8")
    done = [f"wrote {FILE}"]
    if apply:
        try:
            main = MAIN.read_text(encoding="utf-8")
        except OSError:
            main = ""
        if "omarchy-tv-keys.conf" not in main:
            with open(MAIN, "a", encoding="utf-8") as f:
                f.write(("" if main.endswith("\n") or not main else "\n") + SOURCE + "\n")
            done.append(f"added one source line to {MAIN}")
        _reload()
    else:
        done.append(f"add this line to {MAIN}: {SOURCE}")
    return done


def remove() -> list[str]:
    done = []
    try:
        lines = MAIN.read_text(encoding="utf-8").splitlines(keepends=True)
        keep = [x for x in lines if "omarchy-tv-keys.conf" not in x]
        if len(keep) != len(lines):
            MAIN.write_text("".join(keep), encoding="utf-8")
            done.append(f"removed the source line from {MAIN}")
    except OSError:
        pass
    if FILE.exists():
        FILE.unlink()
        done.append(f"removed {FILE}")
    _reload()
    return done or ["nothing to remove"]


def _reload() -> None:
    try:
        subprocess.run(["hyprctl", "reload"], stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        pass
