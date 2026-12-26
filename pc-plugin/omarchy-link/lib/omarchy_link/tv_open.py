"""v2.26 'Open on TV' from clipboard: omarchy-link tv open [URL]."""
from __future__ import annotations

import shutil
import subprocess
from urllib.parse import urlparse

from . import cast


class OpenUrlError(ValueError):
    """Raised when the clipboard or argument does not hold a valid http(s) URL."""


def read_clipboard() -> str:
    """Read text from the PC clipboard using standard Wayland/X11/macOS tools."""
    candidates = [
        ["wl-paste", "--no-newline"],
        ["xclip", "-o", "-selection", "clipboard"],
        ["xsel", "-ob"],
        ["pbpaste"],
    ]
    for cmd in candidates:
        if not shutil.which(cmd[0]):
            continue
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
            if r.returncode == 0 and r.stdout.strip():
                return r.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            continue
    return ""


def normalize_url(raw: str) -> str:
    """Extract and validate an http:// or https:// URL."""
    text = (raw or "").strip()
    if not text:
        raise OpenUrlError("clipboard is empty — copy a link or pass a URL")
    first = text.splitlines()[0].strip()
    parsed = urlparse(first)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise OpenUrlError(f"not an http(s) URL: {first[:80]}")
    return first


def classify_for_tv(url: str) -> dict:
    """Classify a validated URL into an OmarchyTV Link cast item."""
    clean = normalize_url(url)
    item = cast.classify(clean, None, None, None)
    return item


def open_on_tv(client, url: str | None = None, clipboard_fn=read_clipboard) -> dict:
    """Open a URL (or clipboard URL) on the paired TV over encrypted Link."""
    raw = url if (url is not None and url.strip()) else clipboard_fn()
    item = classify_for_tv(raw)
    result = cast.via_link(client, item, serve_ok=False, wait=False, say=lambda _m: None)
    return {"url": item.get("url", normalize_url(raw)), "kind": item.get("kind", "web"), "result": result}
