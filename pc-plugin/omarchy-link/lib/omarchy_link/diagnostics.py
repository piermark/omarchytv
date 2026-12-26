"""Save redacted TV diagnostics received over omarchy-link to the local state folder."""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any

MAX_BYTES = 256 * 1024

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_MAC_RE = re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b")
_IPV4_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}(?::\d{1,5})?\b")
_IPV6_RE = re.compile(r"(?i)\b(?:[0-9a-f]{1,4}:){2,7}[0-9a-f]{0,4}\b")
_HOME_RE = re.compile(r'(/home/|/Users/)[^/\s"\',;]+')
_HOST_RE = re.compile(r"(?i)\b[A-Za-z0-9][A-Za-z0-9\-]*(?:\.[A-Za-z0-9\-]+)*\.(?:local|lan|home|internal|corp|ts\.net|localdomain)\b")


def redact_text(s: str) -> str:
    s = _EMAIL_RE.sub("<email>", s)
    s = _MAC_RE.sub("<mac>", s)
    s = _IPV4_RE.sub("<ip>", s)
    s = _IPV6_RE.sub("<ip>", s)
    s = _HOME_RE.sub(r"\1<user>", s)
    s = _HOST_RE.sub("<host>", s)
    return s


def redact_value(val: Any) -> Any:
    if isinstance(val, dict):
        out = {}
        for k, v in val.items():
            kl = str(k).lower()
            if kl in ("hostname", "host", "username", "user", "email", "mac") and v is not None:
                out[k] = "<redacted>"
            else:
                out[k] = redact_value(v)
        return out
    if isinstance(val, list):
        return [redact_value(x) for x in val]
    if isinstance(val, str):
        return redact_text(val)
    return val


def default_dir() -> Path:
    base = Path(os.environ.get("XDG_STATE_HOME") or (Path.home() / ".local" / "state"))
    return base / "omarchy-link" / "diagnostics"


def save_diagnostics(data: dict, out_dir: Path | None = None, now: float | None = None) -> Path:
    if not isinstance(data, dict):
        raise ValueError("diagnostics payload must be a dict")
    if len(json.dumps(data).encode("utf-8")) > MAX_BYTES:
        raise ValueError("diagnostics payload exceeds 256 KB")
    safe = redact_value(data)
    raw = json.dumps(safe, indent=2, sort_keys=True).encode("utf-8")
    if len(raw) > MAX_BYTES:
        raise ValueError("diagnostics payload exceeds 256 KB")
    folder = out_dir or default_dir()
    folder.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(folder, 0o700)
    except OSError:
        pass
    stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(now if now is not None else time.time()))
    dest = folder / f"omarchytv-diag-{stamp}.json"
    i = 1
    while dest.exists():
        dest = folder / f"omarchytv-diag-{stamp}-{i}.json"
        i += 1
    fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.write(fd, raw)
    finally:
        os.close(fd)
    return dest
