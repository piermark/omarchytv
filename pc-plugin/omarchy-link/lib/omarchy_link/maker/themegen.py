"""v2.24 AI themes: a palette from words (the AI) or from a photo (no AI), a wallpaper drawn here, an Omarchy theme.

The AI only picks colours, a wallpaper style and a Pulse scene; the PC checks the colours (contrast included),
draws the wallpaper itself (pure Python, no new dependency) and writes a normal Omarchy theme folder
(~/.config/omarchy/themes/<slug>/colors.toml + backgrounds/). omarchy-theme-set applies it, and the usual sync sends
it to the TV. Nothing is downloaded.
"""

from __future__ import annotations

import colorsys
import math
import random
import re
import shutil
import struct
import subprocess
import zlib
from pathlib import Path

from .. import config

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
STYLES = ("gradient", "rain", "stars", "grid", "aurora", "snow", "bokeh", "waves")
PULSE_SCENES = ("sphere", "skyline", "orbit", "calm", "hacker", "noir", "mars", "monolith")
MARK = ".omarchytv-maker"   # a theme this feature wrote (only those may be replaced or removed by it)
ANSI_HUES = {1: 0, 2: 120, 3: 50, 4: 220, 5: 300, 6: 185}   # red green yellow blue magenta cyan


class ThemeError(ValueError):
    pass


def themes_dir() -> Path:
    return config.HOME / ".config/omarchy/themes"


def slug(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", str(name or "").lower()).strip("-")[:40] or "ai-theme"
    return s if s.startswith("ai-") else "ai-" + s


# ------------------------------------------------------------------ colours
def rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def hexc(c) -> str:
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in c)


def mix(a: str, b: str, t: float) -> str:
    x, y = rgb(a), rgb(b)
    return hexc([x[i] * (1 - t) + y[i] * t for i in range(3)])


def luminance(h: str) -> float:
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def readable(fg: str, bg: str, ratio: float = 4.5) -> str:
    """fg moved toward white (dark bg) or black (light bg) until it reads on bg."""
    target = "#ffffff" if luminance(bg) < 0.5 else "#000000"
    t = 0.0
    while contrast(fg if t == 0 else mix(fg, target, t), bg) < ratio and t < 1:
        t += 0.05
    return fg if t == 0 else mix(fg, target, min(t, 1))


def _hue_color(hue: float, bg: str, bright: bool) -> str:
    dark = luminance(bg) < 0.5
    light = (0.68 if bright else 0.6) if dark else (0.38 if bright else 0.32)
    r, g, b = colorsys.hls_to_rgb(hue / 360, light, 0.65)
    return hexc((r * 255, g * 255, b * 255))


def check_palette(p: dict) -> dict:
    """Omarchy colors.toml keys from an AI (or photo) palette: checked, completed, readable."""
    if not isinstance(p, dict):
        raise ThemeError("palette must be an object")
    c = {k: str(v).strip().lower() for k, v in p.items() if isinstance(v, str) and HEX.match(str(v).strip())}
    if "background" not in c or "foreground" not in c:
        raise ThemeError("a palette needs background and foreground (#rrggbb)")
    bg = c["background"]
    c["foreground"] = readable(c["foreground"], bg)
    accent = c.get("accent") or c.get("color4") or _hue_color(220, bg, False)
    c["accent"] = readable(accent, bg, 3.0)
    c["cursor"] = c.get("cursor") or c["accent"]
    c["selection_background"] = c.get("selection_background") or mix(bg, c["accent"], 0.3)
    c["selection_foreground"] = readable(c.get("selection_foreground") or c["foreground"], c["selection_background"])
    c["color0"] = c.get("color0") or mix(bg, c["foreground"], 0.12)
    c["color7"] = c.get("color7") or c["foreground"]
    c["color8"] = c.get("color8") or mix(bg, c["foreground"], 0.4)
    c["color15"] = c.get("color15") or mix(c["foreground"], "#ffffff", 0.3)
    for i, hue in ANSI_HUES.items():
        c[f"color{i}"] = readable(c.get(f"color{i}") or _hue_color(hue, bg, False), bg, 3.0)
        c[f"color{i + 8}"] = readable(c.get(f"color{i + 8}") or mix(c[f"color{i}"], "#ffffff", 0.2), bg, 3.0)
    keys = ["accent", "cursor", "foreground", "background", "selection_foreground", "selection_background"]
    keys += [f"color{i}" for i in range(16)]
    return {k: c[k] for k in keys}


def colors_toml(c: dict) -> str:
    head = ["accent", "cursor", "foreground", "background", "selection_foreground", "selection_background"]
    lines = [f'{k} = "{c[k]}"' for k in head] + [""] + [f'color{i} = "{c[f"color{i}"]}"' for i in range(16)]
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ a palette from a photo (no AI)
def photo_pixels(path: Path, w: int = 64, h: int = 36) -> list[tuple[int, int, int]]:
    """Downscaled RGB pixels via ffmpeg (or ImageMagick), the tools the theme sync already uses."""
    if shutil.which("ffmpeg"):
        cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(path), "-frames:v", "1",
               "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    elif shutil.which("magick"):
        cmd = ["magick", str(path) + "[0]", "-resize", f"{w}x{h}!", "-depth", "8", "rgb:-"]
    else:
        raise ThemeError("ffmpeg (or ImageMagick) is needed to read a photo")
    data = subprocess.run(cmd, capture_output=True, timeout=60, check=True).stdout
    if len(data) < 3 * 16:
        raise ThemeError("could not read that photo")
    return [tuple(data[i:i + 3]) for i in range(0, len(data) - 2, 3)]


def kmeans(px: list, k: int = 8, rounds: int = 12, seed: int = 7) -> list[tuple[tuple, int]]:
    rnd = random.Random(seed)
    centers = [list(p) for p in rnd.sample(px, min(k, len(px)))]
    groups = [[] for _ in centers]
    for _ in range(rounds):
        groups = [[] for _ in centers]
        for p in px:
            i = min(range(len(centers)), key=lambda j: sum((p[d] - centers[j][d]) ** 2 for d in range(3)))
            groups[i].append(p)
        for i, g in enumerate(groups):
            if g:
                centers[i] = [sum(q[d] for q in g) / len(g) for d in range(3)]
    return sorted(((tuple(round(v) for v in centers[i]), len(g)) for i, g in enumerate(groups) if g), key=lambda x: -x[1])


def palette_from_pixels(px: list) -> dict:
    clusters = kmeans(px)
    cols = [hexc(c) for c, _ in clusters]
    by_light = sorted(cols, key=luminance)
    dark = luminance(by_light[len(by_light) // 2]) < 0.45   # mostly dark photo: a dark theme
    bg = mix(by_light[0], "#000000", 0.55) if dark else mix(by_light[-1], "#ffffff", 0.6)
    fg = mix(by_light[-1], "#ffffff", 0.5) if dark else mix(by_light[0], "#000000", 0.6)

    def sat(h):
        r, g, b = [v / 255 for v in rgb(h)]
        return colorsys.rgb_to_hls(r, g, b)[2]
    vivid = sorted(cols, key=lambda h: -sat(h) * (0.5 + min(1, abs(luminance(h) - luminance(bg)) * 3)))
    p = {"background": bg, "foreground": fg, "accent": vivid[0]}
    for i, hue in ANSI_HUES.items():   # the photo's colour closest to each ANSI hue, if near enough
        best = None
        for h in cols:
            r, g, b = [v / 255 for v in rgb(h)]
            hh, _, s = colorsys.rgb_to_hls(r, g, b)
            d = min(abs(hh * 360 - hue), 360 - abs(hh * 360 - hue))
            if s > 0.25 and d < 35 and (best is None or d < best[0]):
                best = (d, h)
        if best:
            p[f"color{i}"] = best[1]
    p["mode"] = "dark" if dark else "light"
    return p


# ------------------------------------------------------------------ wallpaper (pure Python PNG)
def png(width: int, height: int, rows: bytes) -> bytes:
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    raw = b"".join(b"\x00" + rows[y * width * 3:(y + 1) * width * 3] for y in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def wallpaper(style: str, colors: dict, width: int = 1920, height: int = 1080, seed: int = 0) -> bytes:
    """A wallpaper in the palette: a vertical gradient plus the style's light marks."""
    style = style if style in STYLES else "gradient"
    rnd = random.Random(seed or 2024)
    bg, accent = colors["background"], colors["accent"]
    second = colors.get("color5") or colors.get("color4") or accent
    top, bottom = mix(bg, "#000000", 0.35), mix(bg, second, 0.35)
    buf = bytearray()
    for y in range(height):
        buf += bytes(rgb(mix(top, bottom, (y / (height - 1)) ** 1.4))) * width

    def plot(x, y, col, a):
        if 0 <= x < width and 0 <= y < height:
            i = (y * width + x) * 3
            for d in range(3):
                buf[i + d] = round(buf[i + d] * (1 - a) + col[d] * a)

    def disc(cx, cy, r, col, a):
        r2 = r * r
        for yy in range(max(0, cy - r), min(height, cy + r + 1)):
            for xx in range(max(0, cx - r), min(width, cx + r + 1)):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if d2 <= r2:
                    plot(xx, yy, col, a * (1 - d2 / (r2 + 1)) ** 0.7)
    acc, sec, fg = rgb(accent), rgb(second), rgb(colors["foreground"])
    if style == "rain":
        sky = int(height * 0.72)   # a city skyline with lit windows, then the rain over it
        x = 0
        while x < width:
            bw, bh = rnd.randint(40, 130), rnd.randint(int(height * 0.12), int(height * 0.45))
            dark = rgb(mix(colors["background"], "#000000", 0.55))
            for yy in range(sky - bh, sky):
                i = (yy * width + x) * 3
                buf[i:i + 3 * min(bw, width - x)] = bytes(dark) * min(bw, width - x)
            for _ in range(bw * bh // 900):
                wx, wy = x + rnd.randrange(4, max(5, bw - 6)), sky - bh + rnd.randrange(6, max(7, bh - 6))
                for k in range(3):
                    plot(wx + k, wy, acc if rnd.random() < 0.5 else sec, 0.8)
            x += bw + rnd.randint(0, 12)
        for _ in range(1800):
            x, y, ln = rnd.randrange(width), rnd.randrange(height), rnd.randint(25, 110)
            col = acc if rnd.random() < 0.6 else sec
            a = rnd.uniform(0.15, 0.5)
            for k in range(ln):
                plot(x - k // 6, y + k, col, a * (1 - k / ln))
        for _ in range(40):   # neon reflections at the bottom
            x, w = rnd.randrange(width), rnd.randint(40, 220)
            y = rnd.randint(sky + 4, height - 2)
            col = acc if rnd.random() < 0.5 else sec
            for xx in range(x, x + w):
                plot(xx, y, col, 0.45)
    elif style in ("stars", "snow"):
        n = 1600 if style == "stars" else 700
        for _ in range(n):
            x, y = rnd.randrange(width), rnd.randrange(height)
            if style == "stars":
                plot(x, y, fg, rnd.uniform(0.2, 0.9))
                if rnd.random() < 0.04:
                    disc(x, y, 2, acc, 0.6)
            else:
                disc(x, y, rnd.choice((1, 2, 2, 3, 4)), (255, 255, 255), rnd.uniform(0.3, 0.8))
    elif style == "grid":   # synthwave floor and sun
        horizon = int(height * 0.62)
        disc(width // 2, horizon - 120, 170, acc, 0.85)
        for y in range(horizon, height, 1):
            t = (y - horizon) / (height - horizon)
            if int(t * t * 40) != int(((y - 1 - horizon) / (height - horizon)) ** 2 * 40):
                for x in range(width):
                    plot(x, y, sec, 0.55)
        for k in range(-24, 25):
            for y in range(horizon, height):
                t = (y - horizon) / (height - horizon)
                plot(int(width / 2 + k * 40 * (0.15 + t * 3)), y, sec, 0.45)
    elif style == "aurora":
        for band in range(3):
            col = (acc, sec, rgb(colors.get("color2") or accent))[band]
            phase, amp, base = rnd.uniform(0, 6.28), rnd.uniform(40, 110), height * (0.25 + 0.12 * band)
            for x in range(0, width):
                yc = int(base + amp * math.sin(x / 260 + phase) + 30 * math.sin(x / 70 + phase * 2))
                for k in range(0, 220, 2):
                    plot(x, yc + k, col, 0.22 * (1 - k / 220))
    elif style == "bokeh":
        for _ in range(60):
            disc(rnd.randrange(width), rnd.randrange(height), rnd.randint(18, 70), acc if rnd.random() < 0.5 else sec,
                 rnd.uniform(0.12, 0.35))
    elif style == "waves":
        for k in range(14):
            col = acc if k % 2 else sec
            y0 = height * (0.35 + k * 0.045)
            for x in range(width):
                plot(x, int(y0 + 28 * math.sin(x / (180 + k * 9) + k)), col, 0.35)
    return png(width, height, bytes(buf))


# ------------------------------------------------------------------ the Omarchy theme folder
def write_theme(name: str, colors: dict, mode: str = "dark", wallpaper_png: bytes | None = None,
                photo: Path | None = None, root: Path | None = None) -> Path:
    """~/.config/omarchy/themes/ai-<slug>/ with colors.toml, backgrounds/ and the maker's mark. A folder that the
    maker did not write is never touched (another name is used instead)."""
    root = root or themes_dir()
    base = slug(name)
    d = root / base
    n = 2
    while d.exists() and not (d / MARK).exists():
        d = root / f"{base}-{n}"
        n += 1
    (d / "backgrounds").mkdir(parents=True, exist_ok=True)
    for old in (d / "backgrounds").iterdir():
        old.unlink()
    (d / "colors.toml").write_text(colors_toml(colors), encoding="utf-8")
    light = d / "light.mode"
    if mode == "light":
        light.write_text("", encoding="utf-8")
    elif light.exists():
        light.unlink()
    if photo is not None:
        ext = photo.suffix.lower() if photo.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") else ".jpg"
        shutil.copyfile(photo, d / "backgrounds" / ("1-photo" + ext))
    if wallpaper_png:
        (d / "backgrounds" / ("2-ai.png" if photo is not None else "1-ai.png")).write_bytes(wallpaper_png)
    (d / MARK).write_text(name[:60] + "\n", encoding="utf-8")
    return d


def made_by_maker(path: Path) -> bool:
    return (path / MARK).is_file()
