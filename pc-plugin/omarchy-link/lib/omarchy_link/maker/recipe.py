"""v2.24 AI widgets: a recipe is data, never code.

The AI writes a small JSON recipe: where the numbers come from (a fixed set of source types) and how they show on
one of the TV's own text widgets (lines, stat, text, chart). The PC fetches the sources, fills the templates and
sends plain text to the TV with the usual /v1/widgets API. Nothing the AI writes is ever run or rendered as HTML,
and a source may only read from hosts the person approved on the TV.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

VIEW_TYPES = ("lines", "stat", "text", "chart")
SOURCE_TYPES = ("weather", "json", "rss", "time", "countdown", "pc", "text", "pack")
NAME = re.compile(r"^[a-z][a-z0-9_]{0,15}$")
TEMPLATE = re.compile(r"\{([a-z][a-z0-9_]{0,15})\.([a-z][a-z0-9_]{0,23})\}")
BUILTIN_HOSTS = ("api.open-meteo.com", "geocoding-api.open-meteo.com")   # the weather source, documented
MAX_SOURCES = 6
MAX_BYTES = 256 * 1024
UA = "omarchy-link-maker/1"


class RecipeError(ValueError):
    pass


def _s(v, n: int) -> str:
    return " ".join(str(v if v is not None else "").split())[:n]


def extract_json(text: str) -> dict:
    """The first {...} object in an AI answer (CLIs like to add words or code fences around it)."""
    t = str(text or "")
    start = t.find("{")
    while start >= 0:
        depth, in_str, esc = 0, False, False
        for i in range(start, len(t)):
            ch = t[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            elif ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        obj = json.loads(t[start:i + 1])
                        if isinstance(obj, dict):
                            return obj
                    except ValueError:
                        break
        start = t.find("{", start + 1)
    raise RecipeError("the AI gave no recipe")


def _url_ok(url: str) -> bool:
    try:
        u = urllib.parse.urlparse(url)
    except ValueError:
        return False
    if u.scheme == "https" and u.hostname:
        return True
    if u.scheme == "http" and u.hostname:   # plain http only inside the house
        from .. import netpolicy
        return netpolicy.local_host(u.hostname)
    return False


def check(recipe: dict) -> dict:
    """A clean copy of an AI recipe, or RecipeError. Unknown keys are dropped."""
    if not isinstance(recipe, dict):
        raise RecipeError("recipe must be an object")
    out = {"title": _s(recipe.get("title") or "AI widget", 48), "icon": _s(recipe.get("icon"), 4)}
    size = recipe.get("size") or [4, 2]
    try:
        w, h = int(size[0]), int(size[1])
    except (TypeError, ValueError, IndexError):
        w, h = 4, 2
    out["size"] = [max(1, min(w, 12)), max(1, min(h, 6))]
    try:
        out["refreshMin"] = max(5, min(int(recipe.get("refreshMin", 15)), 1440))
    except (TypeError, ValueError):
        out["refreshMin"] = 15
    srcs = recipe.get("sources") or {}
    if not isinstance(srcs, dict) or len(srcs) > MAX_SOURCES:
        raise RecipeError(f"sources: an object with at most {MAX_SOURCES} entries")
    clean = {}
    for name, s in srcs.items():
        if not NAME.match(str(name)) or not isinstance(s, dict):
            raise RecipeError(f"bad source {name!r}")
        t = s.get("type")
        if t not in SOURCE_TYPES:
            raise RecipeError(f"source {name}: type must be one of {', '.join(SOURCE_TYPES)}")
        c = {"type": t}
        if t == "weather":
            if s.get("lat") is not None and s.get("lon") is not None:
                try:
                    c["lat"], c["lon"] = max(-90.0, min(float(s["lat"]), 90.0)), max(-180.0, min(float(s["lon"]), 180.0))
                except (TypeError, ValueError):
                    raise RecipeError(f"source {name}: lat/lon") from None
            c["place"] = _s(s.get("place"), 60)
            if not c["place"] and "lat" not in c:
                raise RecipeError(f"source {name}: a place or lat/lon")
        elif t in ("json", "rss"):
            url = str(s.get("url") or "").strip()
            if len(url) > 500 or not _url_ok(url):
                raise RecipeError(f"source {name}: https:// URL (http:// only on the LAN)")
            c["url"] = url
            if t == "json":
                pick = s.get("pick") or {}
                if not isinstance(pick, dict) or not pick or len(pick) > 12:
                    raise RecipeError(f"source {name}: pick, 1 to 12 fields")
                c["pick"] = {}
                for k, path in pick.items():
                    if not NAME.match(str(k)) or not isinstance(path, str) or len(path) > 120:
                        raise RecipeError(f"source {name}: pick {k!r}")
                    c["pick"][k] = path
            else:
                try:
                    c["items"] = max(1, min(int(s.get("items", 3)), 8))
                except (TypeError, ValueError):
                    c["items"] = 3
        elif t == "time":
            c["tz"] = _s(s.get("tz") or "", 48)
        elif t == "countdown":
            when = _s(s.get("date"), 25)
            try:
                datetime.fromisoformat(when)
            except ValueError:
                raise RecipeError(f"source {name}: date as YYYY-MM-DD or YYYY-MM-DDTHH:MM") from None
            c["date"] = when
        elif t == "text":
            c["text"] = _s(s.get("text"), 200)
        elif t == "pack":   # an installed widget pack (maker/packs.py): code the person installed, never the AI
            from . import packs
            pn = str(s.get("name") or "")
            if not packs.NAME.match(pn):
                raise RecipeError(f"source {name}: pack name")
            args = s.get("args") or {}
            if not isinstance(args, dict) or len(json.dumps(args)) > 2000:
                raise RecipeError(f"source {name}: args must be a small object")
            c["name"], c["args"] = pn, args
        clean[str(name)] = c
    out["sources"] = clean
    view = recipe.get("view") or {}
    vt = view.get("type") if isinstance(view, dict) else None
    if vt not in VIEW_TYPES:
        raise RecipeError(f"view.type must be one of {', '.join(VIEW_TYPES)}")
    v = {"type": vt}
    if vt == "lines":
        rows = view.get("rows") or []
        if not isinstance(rows, list) or not rows:
            raise RecipeError("view.rows: 1 to 8 rows")
        v["rows"] = [{"label": _s(r.get("label"), 24), "value": _s(r.get("value"), 120)}
                     for r in rows[:8] if isinstance(r, dict)]
    elif vt == "stat":
        for k, n in (("value", 60), ("unit", 16), ("label", 60), ("delta", 40)):
            v[k] = _s(view.get(k), n)
    elif vt == "text":
        v["text"] = str(view.get("text") or "")[:1000]
    else:
        v["source"] = _s(view.get("source"), 16)
        v["field"] = _s(view.get("field"), 24)
        v["label"] = _s(view.get("label"), 32)
        v["kind"] = "bars" if view.get("kind") == "bars" else "spark"
    out["view"] = v
    for name in TEMPLATE.findall(json.dumps(v)):
        if name[0] not in clean:
            raise RecipeError(f"the view uses {{{name[0]}.{name[1]}}} but there is no source {name[0]!r}")
    return out


def hosts(recipe: dict) -> list[str]:
    """Internet hosts the recipe reads (the weather's own hosts are built in and not listed)."""
    out = []
    for s in recipe.get("sources", {}).values():
        if s["type"] in ("json", "rss"):
            h = (urllib.parse.urlparse(s["url"]).hostname or "").lower()
            if h and h not in out:
                out.append(h)
    return out


# ------------------------------------------------------------------ fetching
def _get(url: str, opener=None, timeout: float = 10) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json, application/xml, text/xml, */*"})
    op = opener or urllib.request.build_opener(_NoRedirectElsewhere())
    from .. import netpolicy
    if netpolicy.offline:
        op.add_handler(netpolicy.guard_handler())
    with op.open(req, timeout=timeout) as r:
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise RecipeError("answer too large")
    return data


class _NoRedirectElsewhere(urllib.request.HTTPRedirectHandler):
    """A redirect may stay on the same host only: an approved host cannot send the PC somewhere else."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlparse(newurl).hostname != urllib.parse.urlparse(req.full_url).hostname:
            raise urllib.error.HTTPError(req.full_url, code, "redirect to another host", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


WMO = {
    "it": {0: "sereno", 1: "poco nuvoloso", 2: "parz. nuvoloso", 3: "coperto", 45: "nebbia", 48: "nebbia", 51: "pioviggine",
           53: "pioviggine", 55: "pioviggine", 61: "pioggia", 63: "pioggia", 65: "pioggia forte", 71: "neve", 73: "neve",
           75: "neve forte", 80: "rovesci", 81: "rovesci", 82: "rovesci forti", 95: "temporale", 96: "temporale", 99: "temporale"},
    "en": {0: "clear", 1: "mostly clear", 2: "partly cloudy", 3: "overcast", 45: "fog", 48: "fog", 51: "drizzle",
           53: "drizzle", 55: "drizzle", 61: "rain", 63: "rain", 65: "heavy rain", 71: "snow", 73: "snow", 75: "heavy snow",
           80: "showers", 81: "showers", 82: "heavy showers", 95: "thunderstorm", 96: "thunderstorm", 99: "thunderstorm"},
}


def _weather(s: dict, lang: str, get) -> dict:
    lat, lon, place = s.get("lat"), s.get("lon"), s.get("place", "")
    if lat is None:
        q = urllib.parse.urlencode({"name": place, "count": 1, "language": lang})
        g = json.loads(get("https://geocoding-api.open-meteo.com/v1/search?" + q))
        hit = (g.get("results") or [None])[0]
        if not hit:
            raise RecipeError(f"place not found: {place}")
        lat, lon, place = hit["latitude"], hit["longitude"], hit.get("name", place)
        s["lat"], s["lon"] = lat, lon   # cached in the recipe: one lookup only
    q = urllib.parse.urlencode({"latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 2,
                                "current": "temperature_2m,weather_code,wind_speed_10m,relative_humidity_2m",
                                "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code"})
    w = json.loads(get("https://api.open-meteo.com/v1/forecast?" + q))
    cur, day = w.get("current") or {}, w.get("daily") or {}
    words = WMO.get(lang, WMO["en"])
    code = cur.get("weather_code")

    def d(key, i):
        v = (day.get(key) or [None, None])
        return v[i] if len(v) > i else None
    rnd = lambda v: "–" if v is None else str(round(v))   # noqa: E731
    return {"temp": rnd(cur.get("temperature_2m")), "text": words.get(code, "–"), "wind": rnd(cur.get("wind_speed_10m")),
            "humidity": rnd(cur.get("relative_humidity_2m")), "max": rnd(d("temperature_2m_max", 0)),
            "min": rnd(d("temperature_2m_min", 0)), "rain": rnd(d("precipitation_probability_max", 0)),
            "tomorrow_max": rnd(d("temperature_2m_max", 1)), "tomorrow_min": rnd(d("temperature_2m_min", 1)),
            "tomorrow_text": words.get(d("weather_code", 1), "–"), "place": _s(place, 40)}


def pick(obj, path: str):
    """A tiny path: a.b[0].c, or $[0].x; never code."""
    p = path.strip()
    if p.startswith("$"):
        p = p[1:].lstrip(".")
    for part in re.findall(r"[^.\[\]]+|\[\d+\]", p):
        if part.startswith("["):
            i = int(part[1:-1])
            obj = obj[i] if isinstance(obj, list) and i < len(obj) else None
        else:
            obj = obj.get(part) if isinstance(obj, dict) else None
        if obj is None:
            return None
    return obj


def _rss(data: bytes, n: int) -> dict:
    root = ET.fromstring(data)
    titles = []
    for el in root.iter():
        tag = el.tag.split("}", 1)[-1]
        if tag in ("item", "entry"):
            for c in el:
                if c.tag.split("}", 1)[-1] == "title" and (c.text or "").strip():
                    titles.append(_s(c.text, 120))
                    break
        if len(titles) >= n:
            break
    out = {f"item{i + 1}": t for i, t in enumerate(titles)}
    out["items"] = " · ".join(titles)
    out["count"] = str(len(titles))
    return out


def _pc() -> dict:
    out = {}
    try:
        out["load"] = "%.2f" % os.getloadavg()[0]
    except OSError:
        pass
    try:
        mem = dict(line.split(":", 1) for line in open("/proc/meminfo").read().splitlines() if ":" in line)
        total, avail = int(mem["MemTotal"].split()[0]), int(mem["MemAvailable"].split()[0])
        out["ram"] = str(round(100 * (total - avail) / total))
    except (OSError, KeyError, ValueError, ZeroDivisionError):
        pass
    try:
        out["uptime"] = str(int(float(open("/proc/uptime").read().split()[0]) // 3600))
    except (OSError, ValueError):
        pass
    return out


def fetch(recipe: dict, lang: str = "en", now: float | None = None, get=None) -> dict:
    """{source: {field: text}} and {source: error}; one failing source never stops the others."""
    get = get or _get
    lang = (lang or "en")[:2].lower()
    values, errors = {}, {}
    t = time.time() if now is None else now
    for name, s in recipe.get("sources", {}).items():
        try:
            if s["type"] == "weather":
                values[name] = _weather(s, lang, get)
            elif s["type"] == "json":
                obj = json.loads(get(s["url"]))
                vals = {}
                for k, path in s["pick"].items():
                    v = pick(obj, path)
                    vals[k] = _s(v if not isinstance(v, (dict, list)) else json.dumps(v)[:120], 120) if v is not None else "–"
                values[name] = vals
            elif s["type"] == "rss":
                values[name] = _rss(get(s["url"]), s.get("items", 3))
            elif s["type"] == "time":
                tz = None
                if s.get("tz"):
                    try:
                        from zoneinfo import ZoneInfo
                        tz = ZoneInfo(s["tz"])
                    except Exception:
                        tz = None
                d = datetime.fromtimestamp(t, tz or timezone.utc if s.get("tz") else None)
                values[name] = {"time": d.strftime("%H:%M"), "date": d.strftime("%d/%m"), "weekday": d.strftime("%A")}
            elif s["type"] == "countdown":
                target = datetime.fromisoformat(s["date"])
                left = (target.timestamp() if target.tzinfo else target.timestamp()) - t
                days = max(0, int(left // 86400))
                values[name] = {"days": str(days), "hours": str(max(0, int(left // 3600))),
                                "done": "yes" if left <= 0 else "no"}
            elif s["type"] == "pc":
                values[name] = _pc()
            elif s["type"] == "text":
                values[name] = {"text": s.get("text", "")}
            elif s["type"] == "pack":
                from . import packs
                values[name] = packs.run(s["name"], s.get("args"), lang)
        except Exception as e:   # noqa: BLE001 - a source error is shown, never raised
            errors[name] = _s(str(e) or type(e).__name__, 80)
    return {"values": values, "errors": errors}


def fill(template: str, values: dict) -> str:
    return TEMPLATE.sub(lambda m: str((values.get(m.group(1)) or {}).get(m.group(2), "–")), template or "")


def render(recipe: dict, got: dict) -> tuple[str, dict]:
    """(widget type, data) for /v1/widgets/item. Plain text only."""
    v, vals = recipe["view"], got.get("values", {})
    if v["type"] == "lines":
        rows = [{"label": fill(r["label"], vals)[:16], "value": fill(r["value"], vals)[:64]} for r in v["rows"]]
        if got.get("errors") and len(rows) < 8:
            rows.append({"label": "!", "value": ("no data: " + ", ".join(sorted(got["errors"])))[:64]})
        return "lines", {"lines": rows}
    if v["type"] == "stat":
        return "stat", {k: fill(v.get(k, ""), vals) for k in ("value", "unit", "label", "delta")}
    if v["type"] == "text":
        return "text", {"text": fill(v["text"], vals)[:1000]}
    src = vals.get(v["source"], {})
    raw = src.get(v["field"], "")
    try:
        pts = [float(x) for x in json.loads(raw)] if raw.startswith("[") else []
    except (ValueError, TypeError):
        pts = []
    return "chart", {"points": pts[:120] or [0], "kind": v["kind"], "label": v["label"]}
