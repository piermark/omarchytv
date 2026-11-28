"""v2.23 the TV remote as a short list of steps, the same everywhere: macros ("Cinema" in one click), "Tell the TV"
(plain words, or an AI, turned into steps you see before they run), the Hyprland TV keys and agents (MCP).

A step is one of (nothing else is accepted, whoever wrote it):
  {"key": "volume_up"}               a remote key (never power)
  {"repeat": 3, "key": "volume_down"} the same key up to 10 times
  {"launch": "netflix"}              an app on the TV, by its name or package (resolved against the TV's own list)
  {"channel": "+1" | "-1" | "5" | "5-1"}
  {"input": "hdmi1"}                 Android TV with the TV Input Framework
  {"ambilight": "cinema", "brightness": 30}   OmarchyTV's Ambilight (Android TV)
  {"lights": "push"}                 paint the TV's lights hub with the theme (Android TV)
  {"ha": "scene.movie_night"}        a Home Assistant entity the TV is set up for
  {"theme": "tokyo-night"}           switch this PC's Omarchy theme (the TV follows)
  {"text": "breaking bad", "enter": true}   into the TV's focused field (LG / Samsung)
  {"wait": 800}                      milliseconds, up to 3000

Targets: the paired Android TV (signed link) or an LG / Samsung TV paired on the bridge (omarchy-tv native).
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from . import bar, config

MAX_STEPS = 12
KEYS = {"home", "back", "up", "down", "left", "right", "select", "play_pause", "play", "pause", "stop", "next",
        "previous", "rewind", "fast_forward", "volume_up", "volume_down", "mute", "settings", "notifications",
        "sleep_lock", "input", "info", "channel_up", "channel_down", *"0123456789"}
HA_ID = re.compile(r"^(light|scene|script|switch|automation|fan|input_boolean)\.[a-z0-9_]{1,64}$")
MACRO_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]{0,23}$")
MACROS_FILE = config.CONFIG_DIR / "remote-macros.json"


class StepError(ValueError):
    pass


def _clean(s, n: int) -> str:
    return " ".join(str(s or "").split())[:n]


def check(steps) -> list[dict]:
    """The steps, normalised; StepError on anything outside the list above."""
    if not isinstance(steps, list) or not steps:
        raise StepError("no steps")
    if len(steps) > MAX_STEPS:
        raise StepError(f"{MAX_STEPS} steps at most")
    out = []
    for s in steps:
        if not isinstance(s, dict):
            raise StepError("a step is an object")
        if "key" in s:
            k = str(s["key"])
            if k not in KEYS:
                raise StepError(f"unknown key {k[:20]}")
            n = s.get("repeat", 1)
            if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= 10:
                raise StepError("repeat: 1-10")
            out.append({"key": k, **({"repeat": n} if n > 1 else {})})
        elif "launch" in s:
            a = _clean(s["launch"], 120)
            if not a:
                raise StepError("launch: an app name")
            out.append({"launch": a})
        elif "channel" in s:
            c = str(s["channel"]).strip()
            if not re.fullmatch(r"[+-]1|[0-9]{1,5}([.-][0-9]{1,3})?", c):
                raise StepError("channel: +1, -1 or a number like 5 or 5-1")
            out.append({"channel": c})
        elif "input" in s:
            i = _clean(s["input"], 200)
            if not i:
                raise StepError("input: an input id")
            out.append({"input": i})
        elif "ambilight" in s:
            m = str(s["ambilight"])
            if m not in bar.AMBILIGHT_MODES:
                raise StepError("ambilight: " + ", ".join(bar.AMBILIGHT_MODES))
            st = {"ambilight": m}
            if s.get("brightness") is not None:
                b = s["brightness"]
                if isinstance(b, bool) or not isinstance(b, int) or not 0 <= b <= 100:
                    raise StepError("brightness: 0-100")
                st["brightness"] = b
            out.append(st)
        elif "lights" in s:
            if s["lights"] != "push":
                raise StepError("lights: push")
            out.append({"lights": "push"})
        elif "ha" in s:
            e = str(s["ha"])
            if not HA_ID.match(e):
                raise StepError("ha: an entity like scene.movie_night")
            out.append({"ha": e})
        elif "theme" in s:
            from . import theme
            t = theme.theme_slug(str(s["theme"]))
            if t not in theme.installed_themes():
                raise StepError(f"theme {t[:30]} is not installed here")
            out.append({"theme": t})
        elif "text" in s:
            t = _clean(s["text"], 500)
            if not t:
                raise StepError("text: some text")
            out.append({"text": t, **({"enter": True} if s.get("enter") else {})})
        elif "wait" in s:
            w = s["wait"]
            if isinstance(w, bool) or not isinstance(w, int) or not 0 <= w <= 3000:
                raise StepError("wait: 0-3000 ms")
            out.append({"wait": w})
        else:
            raise StepError("unknown step " + ",".join(list(s)[:3])[:40])
    return out


def describe(step: dict) -> str:
    """One line for the plan the user sees before it runs."""
    if "key" in step:
        return f"press {step['key'].replace('_', ' ')}" + (f" ×{step['repeat']}" if step.get("repeat") else "")
    if "launch" in step:
        return f"open {step['launch']}"
    if "channel" in step:
        c = step["channel"]
        return "channel up" if c == "+1" else "channel down" if c == "-1" else f"channel {c}"
    if "input" in step:
        return f"switch to {step['input']}"
    if "ambilight" in step:
        return f"Ambilight {step['ambilight']}" + (f" at {step['brightness']}%" if "brightness" in step else "")
    if "lights" in step:
        return "paint the lights with the theme"
    if "ha" in step:
        return f"Home Assistant {step['ha']}"
    if "theme" in step:
        return f"theme {step['theme']}"
    if "text" in step:
        return f"type “{step['text'][:40]}”" + (" and enter" if step.get("enter") else "")
    return f"wait {step['wait']} ms"


# ---------------------------------------------------------------- targets
class Android:
    """The paired Android TV over the signed link."""
    kind = "android"

    def __init__(self, client):
        self.c = client
        self._apps = None

    def caps(self) -> list:
        return self.c.status().get("capabilities") or []

    def key(self, k: str) -> None:
        self.c.key(k)

    def apps(self) -> list:
        if self._apps is None:
            self._apps = [{"id": a.get("package", ""), "label": a.get("label", "")} for a in self.c.apps()]
        return self._apps

    def launch(self, app_id: str) -> None:
        self.c.launch(app_id)

    def channel(self, c: str) -> None:
        body = {"step": int(c)} if c in ("+1", "-1") else {"number": c}
        self.c.request("POST", "/v1/tv/channel", body, timeout=8)

    def input(self, i: str) -> None:
        self.c.request("POST", "/v1/tv/input", {"id": i}, timeout=8)

    def ambilight(self, mode: str, brightness) -> None:
        cur = self.c.request("GET", "/v1/config", timeout=8).get("config") or {}
        self.c.request("PUT", "/v1/config", {"config": bar.ambilight_patch(cur, mode, brightness)}, timeout=10)

    def lights(self) -> None:
        self.c.request("POST", "/v1/lights/push", {}, timeout=8)

    def ha(self, entity: str) -> None:
        self.c.request("POST", "/v1/ha/run", {"entity_id": entity}, timeout=10)

    def text(self, t: str, enter: bool) -> None:
        raise StepError("an Android TV takes no typing into other apps' fields (yet)")


class Native:
    """An LG / Samsung TV's own remote through the bridge (omarchy-tv native)."""
    kind = "native"

    def __init__(self, call=None):
        self.call = call or bar.bridge_call
        self._apps = None

    def caps(self) -> list:
        return self.call("GET", "/v1/native").get("capabilities") or []

    def key(self, k: str) -> None:
        if k in ("notifications", "sleep_lock"):
            raise StepError(f"an LG / Samsung TV has no {k} key")
        self.call("POST", "/v1/native/key", {"key": k})

    def apps(self) -> list:
        if self._apps is None:
            self._apps = self.call("GET", "/v1/native/apps", timeout=15).get("apps") or []
        return self._apps

    def launch(self, app_id: str) -> None:
        self.call("POST", "/v1/native/launch", {"id": app_id})

    def channel(self, c: str) -> None:
        if c in ("+1", "-1"):
            self.call("POST", "/v1/native/channel", {"step": int(c)})
            return
        for d in c.replace(".", "-").split("-")[0]:   # a number: its digits, then OK
            self.key(d)
        self.key("select")

    def input(self, i: str) -> None:
        raise StepError("on LG / Samsung use the input key")

    def ambilight(self, mode: str, brightness) -> None:
        raise StepError("Ambilight needs OmarchyTV on an Android TV")

    def lights(self) -> None:
        raise StepError("the lights hub needs OmarchyTV on an Android TV")

    def ha(self, entity: str) -> None:
        raise StepError("Home Assistant goes through OmarchyTV on an Android TV")

    def text(self, t: str, enter: bool) -> None:
        self.call("POST", "/v1/native/text", {"text": t, "enter": enter})


def target(cfg: dict | None = None, client=None):
    """The paired Android TV, else an LG / Samsung TV paired on the running bridge. ValueError when neither."""
    if client is not None:
        return Android(client)
    p = config.Pairing.load()
    if p.paired:
        from . import client as link
        return Android(link.Client(p.tv, p.pc_id, not (cfg or {}).get("allowOtherSubnets")))
    if bar.bridge_running():
        n = Native()
        try:
            if n.call("GET", "/v1/native").get("paired"):
                return n
        except ValueError:
            pass
    raise ValueError("no TV: pair an Android TV (omarchy-link pair) or an LG / Samsung one (omarchy-tv native pair)")


def resolve_app(t, name: str) -> str:
    """An app name or package -> the TV's id: exact id first, then a label match ("netflix" -> com.netflix.ninja)."""
    apps = t.apps()
    n = name.lower()
    for a in apps:
        if a.get("id", "").lower() == n:
            return a["id"]
    for test in (lambda lab: lab == n, lambda lab: lab.startswith(n), lambda lab: n in lab):
        for a in apps:
            if test(str(a.get("label", "")).lower()):
                return a["id"]
    if re.fullmatch(r"[A-Za-z0-9._-]{3,120}", name) and "." in name:
        return name   # a package the list did not show (hidden launcher entry): the TV decides
    raise StepError(f"no app called {name[:30]} on the TV")


def run(t, steps, sleep=time.sleep) -> list[dict]:
    """Runs checked steps in order; one failing step is reported and the rest still run."""
    out = []
    for s in check(steps):
        try:
            if "key" in s:
                for i in range(s.get("repeat", 1)):
                    t.key(s["key"])
                    if i + 1 < s.get("repeat", 1):
                        sleep(0.15)
            elif "launch" in s:
                t.launch(resolve_app(t, s["launch"]))
            elif "channel" in s:
                t.channel(s["channel"])
            elif "input" in s:
                t.input(s["input"])
            elif "ambilight" in s:
                t.ambilight(s["ambilight"], s.get("brightness"))
            elif "lights" in s:
                t.lights()
            elif "ha" in s:
                t.ha(s["ha"])
            elif "theme" in s:
                from . import theme
                r = theme.set_theme(s["theme"])
                if r not in ("ok", "same"):
                    raise StepError(f"theme: {r}")
            elif "text" in s:
                t.text(s["text"], bool(s.get("enter")))
            elif "wait" in s:
                sleep(s["wait"] / 1000)
            out.append({"step": describe(s), "ok": True})
        except Exception as e:   # a TV error, a refused permission: say which step, keep going
            out.append({"step": describe(s), "ok": False, "error": str(e)[:120]})
    return out


# ---------------------------------------------------------------- macros (one click)
BUILTIN = {
    "Cinema": [{"ambilight": "cinema", "brightness": 25}, {"key": "volume_down", "repeat": 2}],
    "Night": [{"ambilight": "theme", "brightness": 10}, {"key": "volume_down", "repeat": 4}],
    "Party": [{"ambilight": "video", "brightness": 100}, {"key": "volume_up", "repeat": 3}],
    "Pause all": [{"key": "pause"}, {"ambilight": "theme", "brightness": 60}],
}


def macros(path: Path | None = None) -> dict:
    """Your macros (remote-macros.json, 0600) over the built-in ones; a macro of yours with the same name wins."""
    path = path or MACROS_FILE
    out = dict(BUILTIN)
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        for name, steps in (d.get("macros") or {}).items():
            if MACRO_NAME.match(str(name)):
                try:
                    out[str(name)] = check(steps)
                except StepError:
                    continue
    except (OSError, ValueError, AttributeError):
        pass
    return out


def save_macro(name: str, steps, path: Path | None = None) -> list[dict]:
    path = path or MACROS_FILE
    name = _clean(name, 24)
    if not MACRO_NAME.match(name):
        raise StepError("a name: letters, digits, space . _ -, up to 24")
    steps = check(steps)
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    m = dict(d.get("macros") or {})
    if name not in m and len(m) >= 24:
        raise StepError("24 macros at most")
    m[name] = steps
    path.parent.mkdir(parents=True, exist_ok=True)
    config.write_json_private(path, {"macros": m})
    return steps


def remove_macro(name: str, path: Path | None = None) -> bool:
    path = path or MACROS_FILE
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    m = dict(d.get("macros") or {})
    if m.pop(name, None) is None:
        return False
    config.write_json_private(path, {"macros": m})
    return True


def find_macro(name: str, path: Path | None = None):
    all_ = macros(path)
    n = str(name or "").strip().lower()
    return next(((k, v) for k, v in all_.items() if k.lower() == n), None)


# ---------------------------------------------------------------- "Tell the TV": plain words, no AI needed
_NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "uno": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5}
_WORDS = [  # (pattern, steps builder); Italian and English, the common things
    (r"\b(alza|aumenta|turn up|volume up|louder|più forte)\b", lambda m: [{"key": "volume_up", "repeat": _count(m.string, 2)}]),
    (r"\b(abbassa|diminuisci|turn down|volume down|quieter|più piano)\b(?!.*\b(luci|lights)\b)",
     lambda m: [{"key": "volume_down", "repeat": _count(m.string, 2)}]),
    (r"\b(muto|silenzio|mute|unmute)\b", lambda m: [{"key": "mute"}]),
    (r"\b(pausa|pause|ferma)\b", lambda m: [{"key": "pause"}]),
    (r"\b(riprendi|play|resume|continua)\b", lambda m: [{"key": "play"}]),
    (r"\b(home|schermata iniziale)\b", lambda m: [{"key": "home"}]),
    (r"\b(indietro|back|go back)\b", lambda m: [{"key": "back"}]),
    (r"\b(canale|channel)\s+(su|up|successivo|next)\b", lambda m: [{"channel": "+1"}]),
    (r"\b(canale|channel)\s+(giù|giu|down|precedente|previous)\b", lambda m: [{"channel": "-1"}]),
    (r"\b(canale|channel)\s+(\d{1,5}(?:[.-]\d{1,3})?)\b", lambda m: [{"channel": m.group(2)}]),
    (r"\b(hdmi)\s*(\d)\b", lambda m: [{"input": f"hdmi{m.group(2)}"}]),
    (r"\b(luci cinema|modalità cinema|cinema mode|movie mode)\b", lambda m: [{"ambilight": "cinema", "brightness": 25}]),
    (r"\b(abbassa le luci|luci basse|dim the lights|lights down|lower the lights)\b", lambda m: [{"ambilight": "theme", "brightness": 15}]),
    (r"\b(spegni le luci|luci spente|lights off|turn off the lights)\b", lambda m: [{"ambilight": "off"}]),
    (r"\b(accendi le luci|lights on|turn on the lights)\b", lambda m: [{"ambilight": "theme", "brightness": 70}]),
    (r"\b(?:metti|apri|avvia|lancia|open|launch|start|put on)\s+([a-z0-9+ .&'-]{2,30}?)(?=\s+(?:e|and|poi|then)\b|[,.;!]|$)",
     lambda m: [{"launch": m.group(1).strip()}]),
]


def _count(clause: str, default: int) -> int:
    """"alza il volume di 3", "volume up five": the count in the clause, 1-10."""
    m = re.search(r"\b(\d{1,2}|" + "|".join(_NUM) + r")\b", clause)
    if not m:
        return default
    tok = m.group(1)
    return max(1, min(10, int(tok) if tok.isdigit() else _NUM[tok]))


def plan_from_words(text: str, macro_path: Path | None = None) -> list[dict]:
    """Plain words -> steps, without an AI: "metti Netflix e abbassa le luci", "volume up 3, channel 5", a macro's
    name. Each clause ("e", "and", ",", "poi", "then") gives at most one thing. Empty when nothing matched."""
    t = " ".join(str(text or "").lower().split())[:300]
    hit = find_macro(t, macro_path)
    if hit:
        return list(hit[1])
    steps = []
    for clause in re.split(r"\s*(?:,|;|\be\b|\band\b|\bpoi\b|\bthen\b)\s*", t):
        if not clause:
            continue
        m2 = find_macro(clause, macro_path)
        if m2:
            steps += m2[1]
            continue
        for pat, build in _WORDS:
            m = re.search(pat, clause)
            if m:
                steps += build(m)
                break
    return steps[:MAX_STEPS]


AI_SYSTEM = """You turn what the user says into TV remote steps. Answer with JSON only: {"steps": [...]}.
Allowed steps (nothing else): {"key": K} with K one of %s; {"key": K, "repeat": 1-10};
{"launch": "app name"} (one of the TV's apps: %s); {"channel": "+1" | "-1" | "5"}; {"input": "hdmi1"};
{"ambilight": "off|theme|hybrid|video|cinema", "brightness": 0-100}; {"lights": "push"}; {"text": "...", "enter": true};
{"wait": 0-3000}. At most 12 steps. Never power the TV off. If the request is not about the TV, answer {"steps": []}."""


def plan_with_ai(ask, text: str, apps: list) -> list[dict]:
    """`ask(system, user) -> str` (the PC's assistant). Only the checked steps come back."""
    names = ", ".join(sorted({str(a.get("label", ""))[:24] for a in apps if a.get("label")})[:60]) or "unknown"
    raw = ask(AI_SYSTEM % (" ".join(sorted(KEYS)), names), _clean(text, 300))
    m = re.search(r"\{.*\}", str(raw or ""), re.S)
    if not m:
        raise StepError("the AI gave no plan")
    try:
        steps = json.loads(m.group(0)).get("steps")
    except (ValueError, AttributeError) as e:
        raise StepError("the AI gave no plan") from e
    return check(steps) if steps else []
