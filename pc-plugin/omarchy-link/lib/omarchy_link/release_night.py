"""v2.26 Omarchy Release Night (opt-in, OFF by default, respects offline mode).

Checks GitHub releases of basecamp/omarchy with polite ETag + TTL caching.
When a new version comes out:
  - shows a launch card with release notes on the paired TV
  - offers 'omarchy-update' on the PC (NEVER runs it automatically)
  - when the user confirms and runs the update, the TV celebrates on success
    or shows an alarm on failure.
When offline mode is enabled, performs zero network checks.
"""
from __future__ import annotations

import json
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import cast, config, netpolicy

GITHUB_LATEST_URL = "https://api.github.com/repos/basecamp/omarchy/releases/latest"
CACHE_FILE = "release-night-cache.json"
DEFAULT_TTL_SEC = 3600


def _cache_path(state_dir: Path | None = None) -> Path:
    base = state_dir if state_dir is not None else config.DIR
    return base / CACHE_FILE


def is_enabled(cfg: dict) -> bool:
    return bool((cfg.get("release_night") or {}).get("enabled", False))


def set_enabled(cfg: dict, enabled: bool) -> dict:
    cfg = dict(cfg)
    rn = dict(cfg.get("release_night") or {})
    rn["enabled"] = bool(enabled)
    cfg["release_night"] = rn
    return cfg


def is_offline(cfg: dict) -> bool:
    return bool(netpolicy.offline or cfg.get("offline", False))


def _load_cache(state_dir: Path | None = None) -> dict:
    p = _cache_path(state_dir)
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _save_cache(data: dict, state_dir: Path | None = None) -> None:
    p = _cache_path(state_dir)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _default_fetch(url: str, etag: str | None = None) -> tuple[int, dict, str | None]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "OmarchyTV-Link/2.26",
    }
    if etag:
        headers["If-None-Match"] = etag
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return resp.status, body, resp.headers.get("ETag")
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return 304, {}, etag
        raise


def summarize_notes(body: str, max_chars: int = 600) -> str:
    lines = [ln.strip() for ln in (body or "").splitlines() if ln.strip()]
    text = "\n".join(lines)
    if len(text) > max_chars:
        text = text[: max_chars - 1].rstrip() + "…"
    return text or "New Omarchy release available."


def check_release(client, cfg: dict, force: bool = False,
                  state_dir: Path | None = None, fetch_fn=None,
                  now_fn=time.time, ttl_sec: int = DEFAULT_TTL_SEC) -> dict:
    """Check basecamp/omarchy releases politely. Never runs omarchy-update automatically."""
    if not is_enabled(cfg) and not force:
        return {"ok": True, "skipped": "disabled"}
    if is_offline(cfg):
        return {"ok": True, "skipped": "offline"}

    now = int(now_fn())
    cache = _load_cache(state_dir)
    checked_at = int(cache.get("checked_at", 0) or 0)
    fetcher = fetch_fn if fetch_fn is not None else _default_fetch

    if not force and checked_at and (now - checked_at) < ttl_sec and cache.get("tag"):
        tag = cache["tag"]
        notes = cache.get("notes", "")
        cached = True
    else:
        status, data, new_etag = fetcher(GITHUB_LATEST_URL, cache.get("etag"))
        if status == 304 and cache.get("tag"):
            tag = cache["tag"]
            notes = cache.get("notes", "")
        else:
            tag = str(data.get("tag_name") or "").strip()
            notes = summarize_notes(str(data.get("body") or ""))
            if new_etag:
                cache["etag"] = new_etag
            if tag:
                cache["tag"] = tag
                cache["notes"] = notes
        cache["checked_at"] = now
        _save_cache(cache, state_dir)
        cached = False

    if not tag:
        return {"ok": False, "reason": "no_release_found"}

    seen = str(cache.get("seen_tag") or "")
    is_new = (tag != seen)
    if is_new and client is not None:
        title = f"Omarchy {tag} Released!"
        item = cast.text_item(notes, title)
        cast.via_link(client, item, serve_ok=False, wait=False, say=lambda _m: None)
        cache["seen_tag"] = tag
        _save_cache(cache, state_dir)

    return {
        "ok": True,
        "tag": tag,
        "notes": notes,
        "new_release": is_new,
        "cached": cached,
        "offer": "omarchy-update" if is_new else None,
    }


def run_update(client, confirm: bool = False, run_fn=subprocess.run) -> dict:
    """Run omarchy-update ONLY when explicitly confirmed, then celebrate or alarm on the TV."""
    if not confirm:
        return {"ok": False, "skipped": "confirmation_required", "command": "omarchy-update"}
    r = run_fn(["omarchy-update"], capture_output=False)
    rc = int(getattr(r, "returncode", 1))
    if rc == 0:
        if client is not None:
            item = cast.text_item("Omarchy update finished cleanly. Enjoy the new release!", "✓ Omarchy Updated!")
            cast.via_link(client, item, serve_ok=False, wait=False, say=lambda _m: None)
            try:
                client.request("POST", "/v1/notify", {"title": "Omarchy Updated", "body": "Update succeeded ✓", "level": "info"})
            except Exception:
                pass
        return {"ok": True, "returncode": 0, "tv_state": "celebrate"}
    if client is not None:
        item = cast.text_item(f"omarchy-update exited with code {rc}. Check the PC terminal.", "⚠ Omarchy Update Failed")
        cast.via_link(client, item, serve_ok=False, wait=False, say=lambda _m: None)
        try:
            client.request("POST", "/v1/notify", {"title": "Omarchy Update Failed", "body": f"Exit code {rc}", "level": "error"})
        except Exception:
            pass
    return {"ok": False, "returncode": rc, "tv_state": "alarm"}
