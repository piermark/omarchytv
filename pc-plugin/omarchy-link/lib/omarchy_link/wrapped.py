"""v2.24 OmarchyTV Wrapped from the PC: read the TV's summary (computed on the TV), open it on the TV, or draw a
share card (a PNG for X) with ffmpeg, the tool the theme sync already uses. Nothing is uploaded anywhere."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def lines(s: dict) -> list[str]:
    """The summary as short lines, real numbers only."""
    out = [f"My {s.get('year', '')} on OmarchyTV"]
    if s.get("appHours"):
        out.append(f"{s['appHours']} hours of TV")
    apps = s.get("apps") or []
    for i, a in enumerate(apps[:5]):
        out.append(f"{i + 1}. {a.get('label', '?')}  {a.get('hours', 0)} h")
    if s.get("pulseHours"):
        out.append(f"{s['pulseHours']} hours of Omarchy Pulse")
    elif s.get("saverHours"):
        out.append(f"{s['saverHours']} hours of screensaver")
    th = s.get("theme")
    if th:
        out.append(f"Theme: {th.get('name')} ({th.get('days')} days)")
    for k, label in (("casts", "casts from the PC"), ("radio", "songs on Radiomarchy"), ("questions", "questions from my agents")):
        if s.get(k):
            out.append(f"{s[k]} {label}")
    return out


def _esc(t: str) -> str:
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")


def card(s: dict, colors: dict, out: Path) -> Path:
    """A 1080x1350 PNG in the theme's colours. Needs ffmpeg with drawtext (fontconfig)."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is needed to draw the card")
    bg, fg, accent = colors.get("background", "#1a1b26"), colors.get("foreground", "#c0caf5"), colors.get("accent", "#7aa2f7")
    ls = lines(s)
    f = [f"drawtext=font=monospace:fontsize=64:fontcolor={accent}:x=(w-text_w)/2:y=120:text='{_esc(ls[0])}'"]
    y = 300
    for t in ls[1:12]:
        f.append(f"drawtext=font=monospace:fontsize=42:fontcolor={fg}:x=90:y={y}:text='{_esc(t)}'")
        y += 72
    f.append(f"drawtext=font=monospace:fontsize=40:fontcolor={accent}:x=(w-text_w)/2:y=h-140:text='#OmarchyTV'")
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c={bg}:s=1080x1350",
           "-frames:v", "1", "-vf", ",".join(f), str(out)]
    subprocess.run(cmd, check=True, capture_output=True, timeout=60)
    return out
