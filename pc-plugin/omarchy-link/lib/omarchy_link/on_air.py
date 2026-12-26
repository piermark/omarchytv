"""Detect whether the PC microphone or webcam is actively in use via PipeWire (pw-dump / pactl)."""
from __future__ import annotations

import json
import re
import subprocess
from typing import Any


def parse_pw_dump(raw: str) -> dict[str, Any]:
    """Parse pw-dump JSON array and detect running audio-input or video-capture nodes."""
    try:
        items = json.loads(raw)
    except (ValueError, TypeError):
        return {"active": False, "mic": False, "camera": False, "app": ""}
    if not isinstance(items, list):
        return {"active": False, "mic": False, "camera": False, "app": ""}
    mic = False
    cam = False
    app = ""
    for obj in items:
        if not isinstance(obj, dict):
            continue
        if obj.get("type") != "PipeWire:Interface:Node":
            continue
        info = obj.get("info")
        if not isinstance(info, dict):
            continue
        if str(info.get("state", "")).lower() != "running":
            continue
        props = info.get("props") if isinstance(info.get("props"), dict) else {}
        mclass = str(props.get("media.class", ""))
        if mclass == "Stream/Input/Audio":
            mic = True
            if not app:
                app = _clean_app(props.get("application.name") or props.get("node.name") or "")
        elif mclass in ("Stream/Input/Video", "Video/Source"):
            cam = True
            if not app:
                app = _clean_app(props.get("application.name") or props.get("node.name") or "")
    return {"active": mic or cam, "mic": mic, "camera": cam, "app": app}


def parse_pactl_source_outputs(text: str) -> dict[str, Any]:
    """Fallback parser for pactl list source-outputs."""
    if not text:
        return {"active": False, "mic": False, "camera": False, "app": ""}
    blocks = re.split(r"(?m)^Source Output #\d+", text)[1:]
    for blk in blocks:
        if re.search(r"(?i)Corked:\s*yes", blk):
            continue
        m = re.search(r'application\.name\s*=\s*"([^"]+)"', blk)
        app = _clean_app(m.group(1) if m else "")
        return {"active": True, "mic": True, "camera": False, "app": app}
    return {"active": False, "mic": False, "camera": False, "app": ""}


def _clean_app(name: str) -> str:
    s = re.sub(r"[^A-Za-z0-9 ._-]", "", str(name)).strip()
    return s[:32]


def detect(timeout: float = 1.5) -> dict[str, Any]:
    """Run pw-dump (or fall back to pactl) to check if mic/webcam is currently active."""
    try:
        r = subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=timeout, check=False)
        if r.returncode == 0 and r.stdout.strip():
            return parse_pw_dump(r.stdout)
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        r = subprocess.run(["pactl", "list", "source-outputs"], capture_output=True, text=True, timeout=timeout, check=False)
        if r.returncode == 0:
            return parse_pactl_source_outputs(r.stdout)
    except (OSError, subprocess.SubprocessError):
        pass
    return {"active": False, "mic": False, "camera": False, "app": ""}
