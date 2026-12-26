"""v2.26 scenes as text files (opt-in, OFF by default).

A scene is a small TOML or JSON file in ~/.config/omarchy-tv/scenes/<name>.toml (or .json):

    # movie-night.toml
    [tv]
    open = "home"                 # home, radiomarchy, cinemarchy, arcade, office, live, guide, teletext
    launch = "org.example.player" # an app package on the TV
    key = "home"                  # one remote key
    scene = "cinema"              # a scene saved on the TV (v2.22 Studio)

    [hue]                         # optional: Philips Hue lights through the bridge's local API
    lights = [1, 2]               # light ids (or group = 1)
    on = true
    bri = 120                     # 1-254
    xy = [0.4, 0.38]              # or ct = 350 (mirek)

The Hue bridge address and application key live in the separate owner-only secrets store
~/.config/omarchy-link/secrets.json ({"hue": {"bridge": "192.0.2.10", "username": "<key>"}}), never in a scene
file and never logged. Only LAN addresses are contacted. Enable with: omarchy-link scenes on
"""
from __future__ import annotations

import ipaddress
import json
import os
import re
import stat
import urllib.error
import urllib.request
from pathlib import Path

from . import config

NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
PKG = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+$")
OPEN_TARGETS = {"home", "radiomarchy", "cinemarchy", "arcade", "office", "skill", "live", "replay", "teletext", "guide"}
KEYS = {"home", "back", "up", "down", "left", "right", "select", "play_pause", "play", "pause", "stop", "next",
        "previous", "rewind", "fast_forward", "volume_up", "volume_down", "mute"}
TV_FIELDS = {"open", "launch", "key", "scene"}
HUE_FIELDS = {"lights", "group", "on", "bri", "xy", "ct", "transition"}
MAX_BYTES = 16 * 1024


class SceneError(ValueError):
    pass


def config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def scenes_dir() -> Path:
    return config_home() / "omarchy-tv" / "scenes"


def secrets_file() -> Path:
    return config.CONFIG_DIR / "secrets.json"


def is_enabled(cfg: dict) -> bool:
    s = cfg.get("scenes")
    return bool(s.get("enabled", False)) if isinstance(s, dict) else False


def set_enabled(cfg: dict, enabled: bool) -> dict:
    cfg = dict(cfg)
    s = dict(cfg.get("scenes") or {}) if isinstance(cfg.get("scenes"), dict) else {}
    s["enabled"] = bool(enabled)
    cfg["scenes"] = s
    return cfg


def read_secrets(path: Path | None = None) -> dict:
    """The owner-only secrets store; {} when missing or readable by group/others."""
    p = path or secrets_file()
    try:
        st = p.stat()
        if not stat.S_ISREG(st.st_mode) or st.st_mode & (stat.S_IRWXG | stat.S_IRWXO):
            return {}
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _load(path: Path) -> dict:
    raw = path.read_bytes()
    if len(raw) > MAX_BYTES:
        raise SceneError(f"{path.name}: scene file too large")
    try:
        if path.suffix == ".json":
            data = json.loads(raw.decode("utf-8"))
        else:
            import tomllib
            data = tomllib.loads(raw.decode("utf-8"))
    except Exception as e:  # noqa: BLE001 - report the file, never its content
        raise SceneError(f"{path.name}: cannot parse ({type(e).__name__})") from None
    if not isinstance(data, dict):
        raise SceneError(f"{path.name}: a scene is a table")
    return data


def validate(name: str, data: dict) -> dict:
    unknown = set(data) - {"tv", "hue", "description"}
    if unknown:
        raise SceneError(f"{name}: unknown section {sorted(unknown)[0]!r}")
    out: dict = {"name": name}
    tv = data.get("tv") or {}
    if not isinstance(tv, dict):
        raise SceneError(f"{name}: [tv] must be a table")
    bad = set(tv) - TV_FIELDS
    if bad:
        raise SceneError(f"{name}: unknown tv key {sorted(bad)[0]!r}")
    clean_tv = {}
    if "open" in tv:
        if tv["open"] not in OPEN_TARGETS:
            raise SceneError(f"{name}: tv.open must be one of {', '.join(sorted(OPEN_TARGETS))}")
        clean_tv["open"] = tv["open"]
    if "launch" in tv:
        if not isinstance(tv["launch"], str) or not PKG.match(tv["launch"]):
            raise SceneError(f"{name}: tv.launch must be an app package")
        clean_tv["launch"] = tv["launch"]
    if "key" in tv:
        if tv["key"] not in KEYS:
            raise SceneError(f"{name}: tv.key is not a remote key")
        clean_tv["key"] = tv["key"]
    if "scene" in tv:
        if not isinstance(tv["scene"], str) or not tv["scene"].strip() or len(tv["scene"]) > 40:
            raise SceneError(f"{name}: tv.scene must be a saved scene name")
        clean_tv["scene"] = tv["scene"].strip()
    if clean_tv:
        out["tv"] = clean_tv
    hue = data.get("hue")
    if hue is not None:
        if not isinstance(hue, dict):
            raise SceneError(f"{name}: [hue] must be a table")
        bad = set(hue) - HUE_FIELDS
        if bad:
            raise SceneError(f"{name}: unknown hue key {sorted(bad)[0]!r} (bridge keys belong in the secrets store)")
        h: dict = {}
        if "lights" in hue:
            ls = hue["lights"]
            if not isinstance(ls, list) or not ls or len(ls) > 50 or not all(
                    (isinstance(x, int) and not isinstance(x, bool) and 1 <= x <= 999) or
                    (isinstance(x, str) and x.isdigit()) for x in ls):
                raise SceneError(f"{name}: hue.lights must be a list of light ids")
            h["lights"] = [str(x) for x in ls]
        if "group" in hue:
            g = hue["group"]
            if isinstance(g, bool) or not (isinstance(g, int) or (isinstance(g, str) and g.isdigit())):
                raise SceneError(f"{name}: hue.group must be a group id")
            h["group"] = str(g)
        if "lights" not in h and "group" not in h:
            raise SceneError(f"{name}: [hue] needs lights or group")
        if "on" in hue:
            if not isinstance(hue["on"], bool):
                raise SceneError(f"{name}: hue.on must be true or false")
            h["on"] = hue["on"]
        if "bri" in hue:
            b = hue["bri"]
            if isinstance(b, bool) or not isinstance(b, int) or not 1 <= b <= 254:
                raise SceneError(f"{name}: hue.bri must be 1-254")
            h["bri"] = b
        if "xy" in hue:
            xy = hue["xy"]
            if not (isinstance(xy, list) and len(xy) == 2 and all(
                    isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1 for v in xy)):
                raise SceneError(f"{name}: hue.xy must be [x, y] between 0 and 1")
            h["xy"] = [float(xy[0]), float(xy[1])]
        if "ct" in hue:
            ct = hue["ct"]
            if isinstance(ct, bool) or not isinstance(ct, int) or not 153 <= ct <= 500:
                raise SceneError(f"{name}: hue.ct must be 153-500")
            h["ct"] = ct
        if "transition" in hue:
            tr = hue["transition"]
            if isinstance(tr, bool) or not isinstance(tr, int) or not 0 <= tr <= 600:
                raise SceneError(f"{name}: hue.transition must be 0-600 (tenths of a second)")
            h["transitiontime"] = tr
        out["hue"] = h
    if "tv" not in out and "hue" not in out:
        raise SceneError(f"{name}: nothing to do (add [tv] or [hue])")
    return out


def list_scenes(directory: Path | None = None) -> list[str]:
    d = directory or scenes_dir()
    if not d.is_dir():
        return []
    return sorted({p.stem for p in d.iterdir() if p.suffix in (".toml", ".json") and NAME.match(p.stem)})


def load_scene(name: str, directory: Path | None = None) -> dict:
    if not NAME.match(name or ""):
        raise SceneError("scene name: lowercase letters, digits, - and _")
    d = directory or scenes_dir()
    for suffix in (".toml", ".json"):
        p = d / (name + suffix)
        if p.is_file():
            return validate(name, _load(p))
    raise SceneError(f"no scene {name!r} in {d}")


def lan_bridge(host: str) -> str:
    """The bridge host, only if it is a literal private/loopback address or a *.local name."""
    h = (host or "").strip()
    if not h or "/" in h or "@" in h:
        raise SceneError("hue bridge must be a LAN address")
    bare = h.rsplit(":", 1)[0] if h.count(":") == 1 else h
    if bare.endswith(".local"):
        return h
    try:
        ip = ipaddress.ip_address(bare.strip("[]"))
    except ValueError:
        raise SceneError("hue bridge must be a LAN IP address") from None
    if not (ip.is_private or ip.is_loopback or ip.is_link_local):
        raise SceneError("hue bridge must be a LAN address")
    return h


def hue_requests(hue: dict, secrets: dict) -> list[tuple[str, dict]]:
    hs = secrets.get("hue") if isinstance(secrets.get("hue"), dict) else {}
    bridge, user = str(hs.get("bridge") or ""), str(hs.get("username") or "")
    if not bridge or not user:
        raise SceneError("hue: bridge and key not set in the secrets store")
    bridge = lan_bridge(bridge)
    state = {k: v for k, v in hue.items() if k not in ("lights", "group")}
    base = f"http://{bridge}/api/{user}"
    reqs = []
    if "group" in hue:
        reqs.append((f"{base}/groups/{hue['group']}/action", state))
    for lid in hue.get("lights", []):
        reqs.append((f"{base}/lights/{lid}/state", state))
    return reqs


def _put(url: str, body: dict, timeout: float = 5.0) -> bool:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="PUT",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return 200 <= r.status < 300


def run_scene(name: str, cfg: dict, client=None, directory: Path | None = None, secrets: dict | None = None,
              put=_put, dry_run: bool = False) -> dict:
    if not is_enabled(cfg):
        return {"ok": False, "skipped": "disabled"}
    scene = load_scene(name, directory)
    done: list[str] = []
    failed: list[str] = []
    tv = scene.get("tv") or {}
    steps = []
    if "open" in tv:
        steps.append(("open " + tv["open"], lambda: client.request("POST", "/v1/open", {"target": tv["open"]})))
    if "scene" in tv:
        steps.append(("scene " + tv["scene"], lambda: client.request("POST", "/v1/scene/run", {"name": tv["scene"]})))
    if "launch" in tv:
        steps.append(("launch " + tv["launch"], lambda: client.launch(tv["launch"])))
    if "key" in tv:
        steps.append(("key " + tv["key"], lambda: client.key(tv["key"])))
    for label, fn in steps:
        if dry_run:
            done.append(label)
            continue
        if client is None:
            failed.append(label + ": TV not paired")
            continue
        try:
            fn()
            done.append(label)
        except Exception as e:  # noqa: BLE001
            failed.append(f"{label}: {type(e).__name__}")
    if "hue" in scene:
        try:
            reqs = hue_requests(scene["hue"], secrets if secrets is not None else read_secrets())
        except SceneError as e:
            reqs = []
            failed.append(str(e))
        for url, body in reqs:
            label = "hue " + url.rsplit("/api/", 1)[-1].split("/", 1)[-1]
            if dry_run:
                done.append(label)
                continue
            try:
                if put(url, body):
                    done.append(label)
                else:
                    failed.append(label)
            except (urllib.error.URLError, OSError, ValueError):
                failed.append(label + ": unreachable")
    return {"ok": not failed, "scene": name, "done": done, "failed": failed, "dryRun": dry_run}
