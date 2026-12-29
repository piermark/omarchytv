"""
v2.27 Optional PC-side Photo & Video Slideshow helper for OmarchyTV.

Supports three sources, all cached locally in ~/.cache/omarchy-link/photos/ so no Google
credentials ever live on the TV:
  1. Google Photos Picker API (official post-March-31-2025 API; scope:
     https://www.googleapis.com/auth/photospicker.mediaitems.readonly).
     OAuth client_id / client_secret / refresh_token live ONLY in
     ~/.config/omarchy-link/secrets.json (0600, never committed or printed).
  2. Public shared-album link (photos.app.goo.gl/... or photos.google.com/share/...):
     unofficial / best-effort; fails gracefully if Google changes page markup.
  3. Local folder (Syncthing, Nextcloud, rclone, Takeout, etc.).

Run 'omarchy-link photos serve' to expose /manifest.json + /media/* on the LAN for the TV.
"""
from __future__ import annotations

import http.server
import ipaddress
import json
import os
import re
import shutil
import stat
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CACHE_DIR = Path.home() / ".cache" / "omarchy-link" / "photos"
SECRETS_PATH = Path.home() / ".config" / "omarchy-link" / "secrets.json"
PICKER_API = "https://photospicker.googleapis.com/v1"
TOKEN_URL = "https://oauth2.googleapis.com/token"
PICKER_SCOPE = "https://www.googleapis.com/auth/photospicker.mediaitems.readonly"
LH3_RE = re.compile(r"https://lh3\.googleusercontent\.com/(?:pw/|p/)[A-Za-z0-9_\-]{20,220}")
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_.\-]{1,120}$")
MAX_ITEMS = 200


def detect_media_kind(head: bytes) -> tuple[str, str] | None:
    """Return (kind, ext) from magic bytes, or None if unsupported."""
    if len(head) < 12:
        return None
    if head[:3] == b"\xff\xd8\xff":
        return ("photo", "jpg")
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        return ("photo", "png")
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return ("photo", "webp")
    if head[:4] == b"\x1a\x45\xdf\xa3":
        return ("video", "webm")
    if head[4:8] == b"ftyp":
        brand = head[8:12]
        if brand in (b"heic", b"heix", b"hevc", b"mif1", b"msf1"):
            return ("photo", "heic")
        if brand in (b"isom", b"iso2", b"mp41", b"mp42", b"avc1", b"M4V ", b"qt  ", b"dash"):
            return ("video", "mp4")
    return None


def is_private_ip(addr: str) -> bool:
    try:
        ip = ipaddress.ip_address(addr)
        return ip.is_private or ip.is_loopback or ip.is_link_local or (
            isinstance(ip, ipaddress.IPv4Address) and ip in ipaddress.ip_network("100.64.0.0/10")
        )
    except ValueError:
        return False


def read_google_secrets(path: Path = SECRETS_PATH) -> dict[str, str]:
    """Read google_photos section from owner-only secrets.json; returns {} if missing or insecure perms."""
    try:
        st = path.stat()
    except OSError:
        return {}
    if stat.S_IMODE(st.st_mode) & 0o077:
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    sec = data.get("google_photos")
    return {k: str(v) for k, v in sec.items() if isinstance(v, str)} if isinstance(sec, dict) else {}


def _save_photo_resized(src: Path, dst: Path, max_dim: int = 1920) -> None:
    """Resize photo and fix EXIF orientation with Pillow if available; otherwise copy safely."""
    try:
        from PIL import Image, ImageOps  # type: ignore
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im)
            im.thumbnail((max_dim, max_dim))
            if im.mode not in ("RGB", "L"):
                im = im.convert("RGB")
            im.save(dst, format="JPEG", quality=88, optimize=True)
            return
    except Exception:
        pass
    shutil.copy2(src, dst)


def sync_folder(src_dir: Path, cache_dir: Path = CACHE_DIR, max_dim: int = 1920) -> int:
    """Scan a local folder for validated photos & videos and populate cache_dir."""
    if not src_dir.is_dir():
        return 0
    cache_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for p in sorted(src_dir.iterdir()):
        if count >= MAX_ITEMS:
            break
        if not p.is_file():
            continue
        try:
            head = p.read_bytes()[:16]
        except OSError:
            continue
        det = detect_media_kind(head)
        if not det:
            continue
        kind, ext = det
        if kind == "photo" and ext in ("jpg", "png", "webp"):
            dst = cache_dir / f"folder_{count:03d}.jpg"
            _save_photo_resized(p, dst, max_dim=max_dim)
        else:
            dst = cache_dir / f"folder_{count:03d}.{ext}"
            shutil.copy2(p, dst)
        count += 1
    return count


def extract_shared_album_urls(html: str, max_dim: int = 1920) -> list[str]:
    """Best-effort extraction of photo URLs from a Google Photos public shared-album page."""
    seen: list[str] = []
    suffix = f"=w{max_dim}-h{max_dim}"
    for m in LH3_RE.finditer(html or ""):
        u = m.group(0) + suffix
        if u not in seen:
            seen.append(u)
        if len(seen) >= 60:
            break
    return seen


def sync_shared_album(shared_url: str, cache_dir: Path = CACHE_DIR, max_dim: int = 1920) -> int:
    """Best-effort download of a Google Photos public shared-album link into cache_dir."""
    if not (shared_url.startswith("https://photos.app.goo.gl/") or shared_url.startswith("https://photos.google.com/share/")):
        return 0
    cache_dir.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(shared_url, headers={"User-Agent": "OmarchyTV-Slideshow/2.27"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            html = resp.read(4 * 1024 * 1024).decode("utf-8", errors="ignore")
    except Exception:
        return 0
    urls = extract_shared_album_urls(html, max_dim=max_dim)
    saved = 0
    for i, u in enumerate(urls):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "OmarchyTV-Slideshow/2.27"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = resp.read(25 * 1024 * 1024)
            det = detect_media_kind(data[:16])
            if not det or det[0] != "photo":
                continue
            (cache_dir / f"shared_{i:03d}.{det[1]}").write_bytes(data)
            saved += 1
        except Exception:
            continue
    return saved


def refresh_access_token(secrets: dict[str, str]) -> str:
    """Exchange OAuth refresh_token from secrets.json for a short-lived access_token."""
    cid = secrets.get("client_id", "")
    csec = secrets.get("client_secret", "")
    rtok = secrets.get("refresh_token", "")
    if not (cid and csec and rtok):
        raise RuntimeError("Missing client_id / client_secret / refresh_token in ~/.config/omarchy-link/secrets.json (google_photos)")
    body = urllib.parse.urlencode({
        "client_id": cid,
        "client_secret": csec,
        "refresh_token": rtok,
        "grant_type": "refresh_token",
    }).encode("utf-8")
    req = urllib.request.Request(TOKEN_URL, data=body, method="POST")
    with urllib.request.urlopen(req, timeout=15) as resp:
        tok = json.loads(resp.read().decode("utf-8")).get("access_token", "")
    if not tok:
        raise RuntimeError("Google OAuth did not return an access_token")
    return tok


def parse_picker_media_items(payload: dict, max_dim: int = 1920) -> list[tuple[str, str]]:
    """Extract (download_url, kind) pairs from a Google Photos Picker API mediaItems response."""
    out: list[tuple[str, str]] = []
    for item in (payload or {}).get("mediaItems") or []:
        mf = item.get("mediaFile") or {}
        base = mf.get("baseUrl") or ""
        mime = (mf.get("mimeType") or "").lower()
        if not base.startswith("https://"):
            continue
        if mime.startswith("video/"):
            out.append((base + "=dv", "video"))
        else:
            out.append((base + f"=w{max_dim}-h{max_dim}", "photo"))
    return out


def sync_picker_session(access_token: str, cache_dir: Path = CACHE_DIR, max_dim: int = 1920,
                        poll_timeout: int = 300) -> int:
    """Create a Google Photos Picker session, print pickerUri, wait for user selection, and cache locally."""
    headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
    req = urllib.request.Request(f"{PICKER_API}/sessions", data=b"{}", headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=15) as resp:
        sess = json.loads(resp.read().decode("utf-8"))
    sid = sess["id"]
    uri = sess["pickerUri"]
    print(f"Open in your browser to pick photos/videos:\n  {uri}\nWaiting for selection...")
    deadline = time.time() + poll_timeout
    while time.time() < deadline:
        time.sleep(3)
        greq = urllib.request.Request(f"{PICKER_API}/sessions/{urllib.parse.quote(sid)}", headers=headers)
        with urllib.request.urlopen(greq, timeout=15) as resp:
            st = json.loads(resp.read().decode("utf-8"))
        if st.get("mediaItemsSet"):
            break
    else:
        return 0
    lreq = urllib.request.Request(f"{PICKER_API}/mediaItems?sessionId={urllib.parse.quote(sid)}&pageSize=100", headers=headers)
    with urllib.request.urlopen(lreq, timeout=20) as resp:
        items = parse_picker_media_items(json.loads(resp.read().decode("utf-8")), max_dim=max_dim)
    cache_dir.mkdir(parents=True, exist_ok=True)
    saved = 0
    for i, (u, kind) in enumerate(items[:MAX_ITEMS]):
        try:
            dreq = urllib.request.Request(u, headers={"Authorization": f"Bearer {access_token}"})
            with urllib.request.urlopen(dreq, timeout=30) as resp:
                data = resp.read(150 * 1024 * 1024 if kind == "video" else 25 * 1024 * 1024)
            det = detect_media_kind(data[:16])
            if not det:
                continue
            (cache_dir / f"picker_{i:03d}.{det[1]}").write_bytes(data)
            saved += 1
        except Exception:
            continue
    return saved


def build_manifest(cache_dir: Path, base_url: str) -> dict:
    """Build the LAN JSON manifest consumed by OmarchyTV's slideshow.lanUrl."""
    items = []
    base = base_url.rstrip("/")
    if cache_dir.is_dir():
        for p in sorted(cache_dir.iterdir()):
            if not p.is_file() or not SAFE_NAME_RE.match(p.name):
                continue
            try:
                det = detect_media_kind(p.read_bytes()[:16])
            except OSError:
                continue
            if not det:
                continue
            items.append({"url": f"{base}/media/{p.name}", "kind": det[0], "name": p.name})
    return {"items": items[:MAX_ITEMS]}


def make_lan_server(cache_dir: Path, host: str = "0.0.0.0", port: int = 8767,
                    public_base: str = "") -> http.server.ThreadingHTTPServer:
    """Create a LAN-only HTTP server exposing /manifest.json and /media/<name>."""
    cache_root = cache_dir.resolve()

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def do_GET(self):
            peer = self.client_address[0]
            if not is_private_ip(peer):
                self.send_error(403, "LAN only")
                return
            if self.path == "/manifest.json":
                base = public_base or f"http://{self.headers.get('Host', f'127.0.0.1:{port}')}"
                body = json.dumps(build_manifest(cache_root, base)).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path.startswith("/media/"):
                name = self.path[len("/media/"):]
                if not SAFE_NAME_RE.match(name) or ".." in name or "/" in name:
                    self.send_error(400, "Bad filename")
                    return
                target = (cache_root / name).resolve()
                if target.parent != cache_root or not target.is_file():
                    self.send_error(404, "Not found")
                    return
                data = target.read_bytes()
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            self.send_error(404, "Not found")

    return http.server.ThreadingHTTPServer((host, port), Handler)


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help", "status"):
        files = list(CACHE_DIR.glob("*")) if CACHE_DIR.is_dir() else []
        print(f"omarchy-link photos: {len(files)} cached items in {CACHE_DIR}")
        print("Usage: omarchy-link photos <folder PATH | shared URL | picker | serve [--port 8767]>")
        return 0
    cmd = argv[0]
    if cmd == "folder" and len(argv) >= 2:
        n = sync_folder(Path(argv[1]).expanduser())
        print(f"Cached {n} photos/videos from {argv[1]} into {CACHE_DIR}")
        return 0
    if cmd == "shared" and len(argv) >= 2:
        n = sync_shared_album(argv[1])
        print(f"Cached {n} photos from shared album into {CACHE_DIR}")
        return 0 if n > 0 else 1
    if cmd == "picker":
        sec = read_google_secrets()
        tok = refresh_access_token(sec)
        n = sync_picker_session(tok)
        print(f"Cached {n} items from Google Photos Picker into {CACHE_DIR}")
        return 0
    if cmd == "serve":
        port = 8767
        if "--port" in argv:
            i = argv.index("--port")
            if i + 1 < len(argv):
                port = int(argv[i + 1])
        srv = make_lan_server(CACHE_DIR, "0.0.0.0", port)
        print(f"Serving slideshow manifest on LAN port {port} (/manifest.json)")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            srv.server_close()
        return 0
    print(f"Unknown photos subcommand: {cmd}", file=sys.stderr)
    return 2
