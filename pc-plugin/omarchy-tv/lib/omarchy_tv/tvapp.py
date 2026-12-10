"""v2.24 the TV web app from this PC, for a TV that has a browser but no developer mode (Hisense VIDAA, experimental).

`omarchy-tv webos-serve --tv-app omarchytv-vidaa-<ver>.tar.gz` (the package vidaa/build-tar.py makes, or the release
asset) serves that package, read-only, at http://<this PC's LAN address>:8765/tv/. Open that address in the TV's
browser and bookmark it: no firmware change on the TV. Off unless --tv-app is given. It is plain HTTP on the LAN,
like the rest of the bridge, so it serves only the app's own files (no listing, no other path) with a strict CSP
that keeps the page on this PC and the services the app already uses.
"""

from __future__ import annotations

import io
import mimetypes
import posixpath
import tarfile
from pathlib import Path

MAX_TOTAL = 200 * 1024 * 1024
MAX_FILE = 40 * 1024 * 1024
TYPES = {".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".html": "text/html",
         ".json": "application/json", ".ttf": "font/ttf", ".woff2": "font/woff2", ".svg": "image/svg+xml",
         ".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".mp4": "video/mp4",
         ".wav": "audio/wav", ".mp3": "audio/mpeg", ".txt": "text/plain"}

_files: dict[str, bytes] = {}
source = ""


class TvAppError(ValueError):
    pass


def load(path: str | Path) -> int:
    """Loads a tar.gz (entries under omarchytv/) or a folder into memory. Returns the number of files."""
    global _files, source
    p = Path(path).expanduser()
    files: dict[str, bytes] = {}
    total = 0
    if p.is_dir():
        for f in sorted(p.rglob("*")):
            if f.is_file() and not f.is_symlink():
                rel = f.relative_to(p).as_posix()
                data = f.read_bytes()
                total += len(data)
                files[rel] = data
    elif p.is_file():
        try:
            with tarfile.open(p, "r:gz") as tar:
                for m in tar.getmembers():
                    if not m.isfile() or m.size > MAX_FILE:
                        continue
                    name = m.name.lstrip("./")
                    name = name[len("omarchytv/"):] if name.startswith("omarchytv/") else name
                    if not name or name.startswith("/") or ".." in name.split("/"):
                        continue
                    total += m.size
                    if total > MAX_TOTAL:
                        raise TvAppError("package too large")
                    files[name] = tar.extractfile(m).read()
        except (tarfile.TarError, OSError, EOFError) as e:
            raise TvAppError(f"not a TV app package: {e}") from e
    else:
        raise TvAppError(f"no such package: {p}")
    if total > MAX_TOTAL:
        raise TvAppError("package too large")
    if "index.html" not in files:
        raise TvAppError("the package has no index.html")
    _files, source = files, str(p)
    return len(files)


def enabled() -> bool:
    return bool(_files)


def get(url_path: str) -> tuple[int, str, bytes]:
    """(status, content type, body) for GET /tv/... ; only the package's own files."""
    if not _files:
        return 404, "application/json", b'{"error":"tv_app_off"}'
    rel = url_path.split("?", 1)[0][len("/tv"):].lstrip("/") or "index.html"
    rel = posixpath.normpath(rel)
    if rel.startswith("..") or rel.startswith("/"):
        return 404, "application/json", b'{"error":"not_found"}'
    data = _files.get(rel)
    if data is None:
        return 404, "application/json", b'{"error":"not_found"}'
    ext = posixpath.splitext(rel)[1].lower()
    ctype = TYPES.get(ext) or mimetypes.guess_type(rel)[0] or "application/octet-stream"
    if ctype.startswith("text/") or ctype in ("application/json", "image/svg+xml"):
        ctype += "; charset=utf-8"
    return 200, ctype, data


# Scripts come only from this package; the page talks to this PC (same origin) and, like the LG / Samsung app, to the
# services it already uses (weather, radio, Pulse data, Home Assistant or Hue on the LAN). No plugins, no other base.
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob: https: http:; media-src 'self' blob: https: http:; connect-src 'self' https: http: wss:; "
       "font-src 'self' data:; frame-src 'self'; object-src 'none'; base-uri 'self'")


def headers() -> dict:
    return {"Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
            "Cache-Control": "no-cache"}


def reset() -> None:
    global _files, source
    _files, source = {}, ""


def from_bytes(data: bytes) -> None:
    """Tests: load a tar.gz from memory."""
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".tar.gz") as t:
        t.write(data)
        t.flush()
        load(t.name)


def make_tar(files: dict[str, bytes]) -> bytes:
    """Tests: a package like build-tar.py makes."""
    bio = io.BytesIO()
    with tarfile.open(fileobj=bio, mode="w:gz") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo("omarchytv/" + name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return bio.getvalue()
