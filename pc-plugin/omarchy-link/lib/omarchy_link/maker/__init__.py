"""v2.24 "build the TV by talking": AI widgets and AI themes, from the TV's voice assistant or the command line.

Off by default ("maker": true in config.json, `omarchy-link maker on`). The person says, on the TV's remote:
  "make me a widget with the weather in Fubine and a countdown to New Year, Tokyo Night style"
  "bigger" / "add the Juventus news" / "undo"
  "a cyberpunk theme in the rain" / "a theme from this photo" / "undo"
The PC's own AI (the one the TV assistant already uses) writes a small JSON recipe or palette; the PC checks it,
fetches the data itself, and uses the TV's ordinary APIs (/v1/widgets, the theme sync). Nothing the AI writes runs
as code or HTML. A widget reads only from hosts the person approved on the TV (agent questions must be on).
"""

from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path

from .. import config
from . import recipe as rc
from . import themegen as tg

STORE = config.CONFIG_DIR / "maker.json"
EDIT_WINDOW_S = 15 * 60
MAX_HISTORY = 10

UNDO = re.compile(r"^\s*(annulla|undo|torna(\s+com['’]?era)?(\s+a)?\s+prima|rimetti\s+com['’]?era|deshacer|deshaz|"
                  r"r[üu]ckg[äa]ngig|annuler|desfazer|cofnij|ongedaan)\b", re.I)
THEME = re.compile(r"\b(tema|theme|th[èe]me|thema|motyw|tem[aă])\b", re.I)
WIDGET = re.compile(r"\b(widget|riquadro|pannello|panel|kachel|tuile)\b", re.I)
MAKE = re.compile(r"\b(fammi|fai|crea|creami|costruisci|aggiungi|metti|mostrami|make|create|build|add|put|show|"
                  r"haz|crea|erstelle|mach|fais|cr[ée]e|faz|zr[óo]b)\b", re.I)
EDIT = re.compile(r"\b(pi[uù]|meno|grande|piccol\w*|aggiungi|togli|rimuovi|cambia|sposta|chiama|rinomina|"
                  r"bigger|smaller|larger|add|remove|drop|change|move|rename|call it|instead|also|anche)\b", re.I)
PHOTO = re.compile(r"\b(foto|photo|immagine|picture|image|bild|zdj[eę]cie)\b", re.I)
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".heic")

SYSTEM_WIDGET = """You design one widget for a TV home screen. Reply with ONE JSON object and nothing else.
Schema:
{"title": "<= 40 chars", "icon": "one emoji or symbol", "size": [w, h] (grid of 12x6 cells; small 3x2, medium 4x2, big 6x3),
 "refreshMin": 5-1440,
 "sources": {"<name>": {"type": "weather", "place": "City"} |
                       {"type": "json", "url": "https://...", "pick": {"<field>": "path like a.b[0].c"}} |
                       {"type": "rss", "url": "https://.../feed", "items": 1-8} |
                       {"type": "time", "tz": "Europe/Rome"} |
                       {"type": "countdown", "date": "2027-01-01T00:00"} |
                       {"type": "pc"} | {"type": "text", "text": "..."}},
 "view": {"type": "lines", "rows": [{"label": "<= 16 chars", "value": "template"}] (1-8 rows)} |
         {"type": "stat", "value": "template", "unit": "", "label": "template", "delta": ""} |
         {"type": "text", "text": "template, up to 30 lines"}}
Templates use {source.field}. Fields: weather: temp, text, min, max, rain, wind, humidity, tomorrow_min, tomorrow_max,
tomorrow_text, place. rss: item1..item8, items, count. time: time, date, weekday. countdown: days, hours, done.
pc: load, ram, uptime. text: text. json: the names in its pick.
Rules: use only public JSON or RSS URLs that you are sure exist and need no key or login; prefer the weather, time,
countdown and text types; if the data the person wants has no reliable free source, say so in a text row instead of
inventing a URL. Write labels in the person's language. Styling words (colours, "Tokyo Night") are handled by the
TV's theme, so ignore them. When you get the current recipe and a change, return the whole new recipe."""

SYSTEM_THEME = """You design a colour theme for Omarchy Linux and an OmarchyTV TV. Reply with ONE JSON object and nothing else:
{"name": "2-3 words", "mode": "dark" | "light",
 "colors": {"background": "#rrggbb", "foreground": "#rrggbb", "accent": "#rrggbb",
            "color1": red, "color2": green, "color3": yellow, "color4": blue, "color5": magenta, "color6": cyan},
 "wallpaper": "gradient" | "rain" | "stars" | "grid" | "aurora" | "snow" | "bokeh" | "waves",
 "pulse": "sphere" | "skyline" | "orbit" | "calm" | "hacker" | "noir" | "mars" | "monolith",
 "say": "one short sentence for the person, in their language"}
The text must read well on the background (strong contrast). Match the mood the person describes."""

WORDS = {
    "it": {"working": "Ci lavoro: tra poco lo vedi sulla TV.", "widget_done": "Fatto: «%s» è sulla Home.",
           "theme_done": "Fatto: tema «%s» su TV e PC.", "undo_done": "Annullato: è tornato com'era.",
           "nothing": "Non c'è niente da annullare.", "failed": "Non ci sono riuscito: %s",
           "approve": "Il widget «%s» vuole leggere da: %s. Consenti?", "allow": "Consenti", "deny": "No",
           "denied": "Va bene, il widget non legge da quei siti.", "no_photo": "Nessuna foto recente in Scaricati o Immagini (mandala con LocalSend e riprova)."},
    "en": {"working": "On it: you'll see it on the TV in a moment.", "widget_done": "Done: \"%s\" is on the Home screen.",
           "theme_done": "Done: theme \"%s\" on the TV and the PC.", "undo_done": "Undone: back as it was.",
           "nothing": "There is nothing to undo.", "failed": "I couldn't do it: %s",
           "approve": "The widget \"%s\" wants to read from: %s. Allow?", "allow": "Allow", "deny": "No",
           "denied": "OK, the widget won't read from those sites.", "no_photo": "No recent photo in Downloads or Pictures (send one with LocalSend and try again)."},
}


def words(lang: str | None) -> dict:
    return WORDS.get((lang or "en")[:2].lower(), WORDS["en"])


class Maker:
    """One per PC session. client() -> link.Client | None; ask_ai(system, text, conversation) -> str."""

    def __init__(self, client, ask_ai, log=print, store: Path | None = None, set_theme=None, now=time.time):
        self.client, self.ask_ai, self.log, self.now = client, ask_ai, log, now
        self.store_path = store or STORE
        self.set_theme = set_theme
        self.lock = threading.RLock()
        self.recent: dict[str, dict] = {}      # session -> {"widget": id, "at": t, "undo": [actions]}
        self.refreshing = False

    # ---------------------------------------------------------------- state
    def load(self) -> dict:
        s = config.read_json(self.store_path, {})
        s = s if isinstance(s, dict) else {}
        s.setdefault("widgets", {})
        s.setdefault("hosts", [])
        s.setdefault("undo", [])
        return s

    def save(self, s: dict) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        config.write_json_private(self.store_path, s)

    # ---------------------------------------------------------------- what was asked
    def intent(self, text: str, session: str | None = None) -> str | None:
        t = " ".join(str(text or "").split())
        if not t:
            return None
        if UNDO.match(t):
            return "undo"
        if THEME.search(t):
            return "photo_theme" if PHOTO.search(t) else "theme"
        if WIDGET.search(t) and MAKE.search(t):
            return "widget"
        r = self.recent.get(session or "")
        if r and r.get("widget") and self.now() - r.get("at", 0) < EDIT_WINDOW_S and EDIT.search(t):
            return "edit"
        return None

    def start(self, text: str, session: str | None, lang: str | None, kind: str, done=None) -> str:
        """Runs the job in the background; returns what the TV says right away. done(message) when finished."""
        w = words(lang)
        threading.Thread(target=self._run, args=(text, session or "cli", lang, kind, done), daemon=True).start()
        return w["working"] if kind != "undo" else ""

    def _run(self, text, session, lang, kind, done):
        w = words(lang)
        try:
            with self.lock:
                if kind == "undo":
                    msg = self.undo(session, lang)
                elif kind == "theme":
                    msg = w["theme_done"] % self.make_theme(text, session, lang)
                elif kind == "photo_theme":
                    photo = latest_photo()
                    msg = w["theme_done"] % self.photo_theme(photo, session) if photo else w["no_photo"]
                elif kind == "edit":
                    msg = w["widget_done"] % self.make_widget(text, session, lang, edit=True)
                else:
                    msg = w["widget_done"] % self.make_widget(text, session, lang)
        except Exception as e:   # noqa: BLE001 - every failure is said on the TV
            self.log(f"maker: {e}")
            msg = w["failed"] % str(e)[:120]
        if done:
            done(msg)
        return msg

    # ---------------------------------------------------------------- widgets
    def make_widget(self, text: str, session: str, lang: str | None, edit: bool = False) -> str:
        s = self.load()
        r = self.recent.get(session) or {}
        wid = r.get("widget") if edit else None
        prev = s["widgets"].get(wid) if wid else None
        prompt = f"(The person speaks {lang}.)\n" if lang else ""
        if prev:
            prompt += "Current recipe:\n" + json.dumps(prev["recipe"]) + "\nChange asked: " + text
        else:
            prompt += "Request: " + text
        from . import packs
        system = SYSTEM_WIDGET
        avail = packs.for_ai()
        if avail:   # community widget packs installed on this PC: the AI may use them by name
            system += ('\nInstalled widget packs (source {"type": "pack", "name": "<name>", "args": {...}}; '
                       "their fields go in templates like any source). Prefer them when they fit:\n" + avail)
        raw = self.ask_ai(system, prompt, conv("maker-", session))
        rec = rc.check(rc.extract_json(raw))
        if not self.approve(rec, lang):
            raise rc.RecipeError(words(lang)["denied"])
        s = self.load()   # approve() may have added hosts
        got = rc.fetch(rec, lang or "en")
        wtype, data = rc.render(rec, got)
        c = self.client()
        if c is None:
            raise RuntimeError("the TV is not connected")
        if prev:
            if prev.get("type") != wtype:
                c.request("DELETE", f"/v1/widgets/item/{wid}")
                self._create(c, wid, wtype, rec, data, page=prev.get("page", 1))
            else:
                _patch(c, wid, {"title": rec["title"], "icon": rec["icon"], "data": data,
                                "w": rec["size"][0], "h": rec["size"][1]})
            self._push_undo(s, session, {"op": "widget_edit", "id": wid, "prev": prev})
        else:
            wid = self._new_id(rec["title"], s)
            page = self._create(c, wid, wtype, rec, data)
            self._push_undo(s, session, {"op": "widget_create", "id": wid})
            prev = {"page": page}
        s["widgets"][wid] = {"recipe": rec, "type": wtype, "page": prev.get("page", 1), "at": self.now(),
                             "lang": (lang or "en")[:5]}
        self.save(s)
        self.recent[session] = {**self.recent.get(session, {}), "widget": wid, "at": self.now()}
        try:
            c.request("POST", f"/v1/widget-pages/{s['widgets'][wid]['page']}/show")   # show it now: the "wow"
        except Exception:   # noqa: BLE001 - an older TV without pages still has the widget
            pass
        return rec["title"]

    def _create(self, c, wid, wtype, rec, data, page=1) -> int:
        body = {"id": wid, "type": wtype, "page": page, "w": rec["size"][0], "h": rec["size"][1],
                "title": rec["title"], "icon": rec["icon"], "data": data, "push": True,
                "ttl": rec["refreshMin"] * 60 * 3}
        got = c.request("POST", "/v1/widgets/item", body)
        return int((got or {}).get("page", page)) if isinstance(got, dict) else page

    def _new_id(self, title: str, s: dict) -> str:
        base = "ai-" + (re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:30] or "widget")
        wid, n = base, 2
        while wid in s["widgets"]:
            wid, n = f"{base}-{n}", n + 1
        return wid

    def approve(self, rec: dict, lang: str | None) -> bool:
        """New internet hosts are asked on the TV once (Allow / No); approved hosts are kept in maker.json."""
        s = self.load()
        new = [h for h in rc.hosts(rec) if h not in s["hosts"]]
        if not new:
            return True
        w = words(lang)
        c = self.client()
        if c is None:
            return False
        q = c.request("POST", "/v1/ask", {"question": (w["approve"] % (rec["title"], ", ".join(new)))[:300],
                                          "choices": [w["allow"], w["deny"]], "timeout": 120, "from": "OmarchyTV AI"})
        qid = (q or {}).get("id")
        deadline = self.now() + 125
        while qid and self.now() < deadline:
            a = c.request("GET", f"/v1/ask/{qid}?wait=25", timeout=30) or {}
            if a.get("state") == "answered":
                if a.get("answer") == w["allow"]:
                    s = self.load()
                    s["hosts"] = sorted(set(s["hosts"]) | set(new))[:200]
                    self.save(s)
                    return True
                return False
            if a.get("state") == "expired":
                return False
        return False

    def refresh_due(self) -> int:
        """Refreshes the widgets whose time has come (called by the session every few seconds). Returns how many."""
        if self.refreshing:
            return 0
        self.refreshing = True
        n = 0
        try:
            s = self.load()
            c = self.client()
            if c is None:
                return 0
            changed = False
            for wid, w in list(s["widgets"].items()):
                rec = w["recipe"]
                if self.now() - w.get("at", 0) < rec["refreshMin"] * 60:
                    continue
                got = rc.fetch(rec, w.get("lang", "en"))
                wtype, data = rc.render(rec, got)
                try:
                    c.request("PATCH", f"/v1/widgets/item/{wid}", {"data": data})
                except Exception as e:   # noqa: BLE001
                    if getattr(e, "status", 0) == 404:   # removed on the TV: forget it here too
                        s["widgets"].pop(wid, None)
                        changed = True
                        continue
                    raise
                w["at"] = self.now()
                changed = True
                n += 1
            if changed:
                self.save(s)
        except Exception as e:   # noqa: BLE001
            self.log(f"maker refresh: {e}")
        finally:
            self.refreshing = False
        return n

    def place(self, rec_in: dict, session: str = "cli", lang: str | None = None) -> str:
        """A recipe without the AI: a pack's widget.json or an imported file. Hosts are approved as usual."""
        rec = rc.check(rec_in)
        if not self.approve(rec, lang):
            raise rc.RecipeError(words(lang)["denied"])
        s = self.load()
        got = rc.fetch(rec, lang or "en")
        wtype, data = rc.render(rec, got)
        c = self.client()
        if c is None:
            raise RuntimeError("the TV is not connected")
        wid = self._new_id(rec["title"], s)
        page = self._create(c, wid, wtype, rec, data)
        self._push_undo(s, session, {"op": "widget_create", "id": wid})
        s["widgets"][wid] = {"recipe": rec, "type": wtype, "page": page, "at": self.now(), "lang": (lang or "en")[:5]}
        self.save(s)
        return wid

    def export(self, wid: str) -> dict:
        """A widget as a shareable file: its recipe, with the cached weather position dropped."""
        w = self.load()["widgets"].get(wid)
        if not w:
            raise KeyError(wid)
        rec = json.loads(json.dumps(w["recipe"]))
        for src in rec["sources"].values():
            if src["type"] == "weather" and src.get("place"):
                src.pop("lat", None)
                src.pop("lon", None)
        return {"omarchytvWidget": 1, **rec}

    def remove(self, wid: str) -> bool:
        s = self.load()
        if wid not in s["widgets"]:
            return False
        c = self.client()
        if c is not None:
            try:
                c.request("DELETE", f"/v1/widgets/item/{wid}")
            except Exception:   # noqa: BLE001 - already gone on the TV
                pass
        s["widgets"].pop(wid)
        self.save(s)
        return True

    # ---------------------------------------------------------------- themes
    def make_theme(self, text: str, session: str, lang: str | None) -> str:
        from .. import theme as th
        low = " " + re.sub(r"[^a-z0-9]+", " ", text.lower()) + " "
        for n in sorted(th.installed_themes(), key=len, reverse=True):   # "the Tokyo Night theme": the real one
            if not n.startswith("ai-") and " " + n.replace("-", " ") + " " in low:
                s = self.load()
                self._push_undo(s, session, {"op": "theme", "prev": th.theme_name(), "made": n})
                self.save(s)
                (self.set_theme or th.set_theme)(n)
                return n
        prompt = (f"(The person speaks {lang}.)\n" if lang else "") + "Theme wanted: " + text
        spec = rc.extract_json(self.ask_ai(SYSTEM_THEME, prompt, conv("maker-theme-", session)))
        colors = tg.check_palette(spec.get("colors") or {})
        mode = "light" if spec.get("mode") == "light" else "dark"
        style = spec.get("wallpaper") if spec.get("wallpaper") in tg.STYLES else "gradient"
        name = " ".join(str(spec.get("name") or "AI theme").split())[:40]
        png = tg.wallpaper(style, colors, seed=hash(name) & 0xffff)
        return self._apply_theme(name, colors, mode, session, png=png, pulse=spec.get("pulse"))

    def photo_theme(self, photo: Path, session: str) -> str:
        p = tg.palette_from_pixels(tg.photo_pixels(photo))
        colors = tg.check_palette(p)
        name = "Photo " + time.strftime("%d %b %H%M", time.localtime(self.now()))
        return self._apply_theme(name, colors, p.get("mode", "dark"), session, photo=photo)

    def _apply_theme(self, name, colors, mode, session, png=None, photo=None, pulse=None) -> str:
        from .. import theme as th
        before = th.theme_name()
        d = tg.write_theme(name, colors, mode, wallpaper_png=png, photo=photo)
        s = self.load()
        self._push_undo(s, session, {"op": "theme", "prev": before, "made": d.name})
        self.save(s)
        if self.set_theme:
            self.set_theme(d.name)
        else:
            res = th.set_theme(d.name)
            if res not in ("ok", "same"):
                raise RuntimeError(f"omarchy-theme-set: {res}")
        c = self.client()
        if c is not None:
            if pulse in tg.PULSE_SCENES:
                try:
                    c.request("PATCH", "/v1/settings", {"screensaver.pulseScene": pulse})
                except Exception:   # noqa: BLE001 - an older TV: the scene stays
                    pass
            threading.Thread(target=self._lights_later, args=(c,), daemon=True).start()
        return name

    def _lights_later(self, c) -> None:
        """The theme reaches the TV with the next sync (a few seconds); then the room's lights wear it."""
        time.sleep(8)
        try:
            c.request("POST", "/v1/lights/push")
        except Exception:   # noqa: BLE001 - no lights, or Ambilight off (409): nothing to do
            pass

    # ---------------------------------------------------------------- undo
    def _push_undo(self, s: dict, session: str, action: dict) -> None:
        action["session"] = session
        action["at"] = self.now()
        s["undo"] = (s["undo"] + [action])[-MAX_HISTORY:]

    def undo(self, session: str, lang: str | None) -> str:
        w = words(lang)
        s = self.load()
        if not s["undo"]:
            return w["nothing"]
        a = s["undo"].pop()
        c = self.client()
        if a["op"] == "widget_create":
            if c is not None:
                try:
                    c.request("DELETE", f"/v1/widgets/item/{a['id']}")
                except Exception:   # noqa: BLE001 - already gone
                    pass
            s["widgets"].pop(a["id"], None)
            if (self.recent.get(session) or {}).get("widget") == a["id"]:
                self.recent.pop(session, None)
        elif a["op"] == "widget_edit":
            prev = a["prev"]
            s["widgets"][a["id"]] = {**prev, "at": 0}   # refreshed (and so re-rendered) on the next tick
            if c is not None:
                rec = prev["recipe"]
                wtype, data = rc.render(rec, rc.fetch(rec, prev.get("lang", "en")))
                _patch(c, a["id"], {"title": rec["title"], "icon": rec["icon"],
                                    "w": rec["size"][0], "h": rec["size"][1], "data": data})
        elif a["op"] == "theme" and a.get("prev"):
            if self.set_theme:
                self.set_theme(a["prev"])
            else:
                from .. import theme as th
                th.set_theme(a["prev"])
        self.save(s)
        return w["undo_done"]

    # ---------------------------------------------------------------- listing (CLI)
    def listing(self) -> dict:
        s = self.load()
        return {"widgets": [{"id": k, "title": v["recipe"]["title"], "type": v["type"],
                             "refreshMin": v["recipe"]["refreshMin"], "hosts": rc.hosts(v["recipe"])}
                            for k, v in s["widgets"].items()],
                "hosts": s["hosts"], "undo": len(s["undo"])}


def conv(prefix: str, session: str) -> str:
    """A conversation id the assistant accepts (^[A-Za-z0-9._-]{1,64}$)."""
    return (prefix + re.sub(r"[^A-Za-z0-9._-]", "", str(session or "cli")))[:64]


def _patch(c, wid: str, body: dict) -> None:
    """PATCH a widget; a size that does not fit where it is (409) keeps the old size and changes the rest."""
    try:
        c.request("PATCH", f"/v1/widgets/item/{wid}", body)
    except Exception as e:   # noqa: BLE001
        if getattr(e, "status", 0) != 409:
            raise
        c.request("PATCH", f"/v1/widgets/item/{wid}", {k: v for k, v in body.items() if k not in ("w", "h", "x", "y")})


def latest_photo(max_age_s: int = 30 * 60, now=None) -> Path | None:
    """The newest picture in ~/Downloads or ~/Pictures from the last 30 minutes (LocalSend saves to Downloads)."""
    t = time.time() if now is None else now
    best = None
    for d in (config.HOME / "Downloads", config.HOME / "Pictures", config.HOME / "Immagini", config.HOME / "Scaricati"):
        try:
            for p in d.iterdir():
                if p.suffix.lower() in IMAGE_EXT and p.is_file():
                    m = p.stat().st_mtime
                    if t - m <= max_age_s and (best is None or m > best[0]):
                        best = (m, p)
        except OSError:
            continue
    return best[1] if best else None
