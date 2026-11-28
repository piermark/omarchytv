"""omarchy-tv adb-key: press one key on an Android TV over ADB, then let go of the connection. Advanced and opt-in.

It works only while the TV has Wireless debugging (or Network debugging) on and this PC is already authorised
(`omarchy-tv adb-pair`). It connects, sends one `input keyevent`, and disconnects; with --lock it also closes
network ADB afterwards (`omarchy-tv adb-lock`), which is the safe default for a TV on a shared network.
The remote in the bar does not need this: it uses the signed link and the TV's accessibility service.
"""
import re
import subprocess

USAGE = "omarchy-tv adb-key KEY --tv HOST:5555 [--lock]   (KEY: home, back, up, …, KEYCODE_TV_INPUT or a number)"

NAMES = {
    "home": "KEYCODE_HOME", "back": "KEYCODE_BACK", "up": "KEYCODE_DPAD_UP", "down": "KEYCODE_DPAD_DOWN",
    "left": "KEYCODE_DPAD_LEFT", "right": "KEYCODE_DPAD_RIGHT", "select": "KEYCODE_DPAD_CENTER", "menu": "KEYCODE_MENU",
    "settings": "KEYCODE_SETTINGS", "input": "KEYCODE_TV_INPUT", "guide": "KEYCODE_GUIDE", "info": "KEYCODE_INFO",
    "channel_up": "KEYCODE_CHANNEL_UP", "channel_down": "KEYCODE_CHANNEL_DOWN", "power": "KEYCODE_POWER",
    "sleep": "KEYCODE_SLEEP", "wakeup": "KEYCODE_WAKEUP", "volume_up": "KEYCODE_VOLUME_UP",
    "volume_down": "KEYCODE_VOLUME_DOWN", "mute": "KEYCODE_VOLUME_MUTE", "play_pause": "KEYCODE_MEDIA_PLAY_PAUSE",
}
NAMES.update({str(d): f"KEYCODE_{d}" for d in range(10)})


def keycode(key: str) -> str:
    k = str(key or "").strip()
    if k.lower() in NAMES:
        return NAMES[k.lower()]
    if re.fullmatch(r"KEYCODE_[A-Z0-9_]{1,40}", k):
        return k
    if re.fullmatch(r"[0-9]{1,3}", k) and int(k) <= 300:
        return k
    raise ValueError(f"unknown key {k!r}: a name (home, up, input…), KEYCODE_… or a number")


def serial_of(args) -> str | None:
    if "--tv" not in args or args.index("--tv") + 1 >= len(args):
        return None
    s = args[args.index("--tv") + 1]
    return s if re.fullmatch(r"[A-Za-z0-9._:\[\]-]{1,100}", s) else None


def run(args, runner=subprocess.run, say=print) -> int:
    serial = serial_of(args)
    keys = [a for a in args if not a.startswith("--") and a != serial]
    if not serial or len(keys) != 1:
        say(USAGE); return 2
    try:
        code = keycode(keys[0])
    except ValueError as e:
        say(str(e)); return 2
    if ":" in serial:
        runner(["adb", "connect", serial], capture_output=True, text=True, timeout=15)
    try:
        st = runner(["adb", "-s", serial, "get-state"], capture_output=True, text=True, timeout=10)
        if st.returncode != 0 or (st.stdout or "").strip() != "device":
            say(f"{serial} is not reachable over ADB: turn on Wireless debugging on the TV and run omarchy-tv adb-pair first")
            return 1
        r = runner(["adb", "-s", serial, "shell", "input", "keyevent", code], capture_output=True, text=True, timeout=15)
        if r.returncode != 0:
            say(f"the TV refused {code}"); return r.returncode
        say(f"✓ {code} on {serial}")
    finally:
        if "--lock" in args:
            from omarchy_tv import adb_lock
            adb_lock.run(["--tv", serial, "--yes"], runner=runner, say=say)
        elif ":" in serial:
            runner(["adb", "disconnect", serial], capture_output=True, text=True, timeout=10)
    return 0
