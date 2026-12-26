"""v2.26 TV and PC lock together (opt-in, OFF by default).

On hyprlock/suspend (omarchy-link tv lock-sync lock):
  - saves the TV's previous state (home vs foreground app vs already in screensaver)
  - puts the TV into OmarchyTV's screensaver
On unlock (omarchy-link tv lock-sync unlock):
  - returns the TV to its previous state if lock-sync was the one that started the screensaver.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from . import config

STATE_FILE = "lock-sync-state.json"


def _state_path(state_dir: Path | None = None) -> Path:
    base = state_dir if state_dir is not None else config.DIR
    return base / STATE_FILE


def is_enabled(cfg: dict) -> bool:
    return bool((cfg.get("lock_sync") or {}).get("enabled", False))


def set_enabled(cfg: dict, enabled: bool) -> dict:
    cfg = dict(cfg)
    ls = dict(cfg.get("lock_sync") or {})
    ls["enabled"] = bool(enabled)
    cfg["lock_sync"] = ls
    return cfg


def hypridle_snippet() -> str:
    return """# Add to ~/.config/hypr/hypridle.conf (opt-in):
general {
    before_sleep_cmd = omarchy-link tv lock-sync lock
    after_sleep_cmd  = omarchy-link tv lock-sync unlock
}
"""


def on_lock(client, cfg: dict, state_dir: Path | None = None) -> dict:
    if not is_enabled(cfg):
        return {"ok": True, "skipped": "disabled"}
    st = client.status()
    if st.get("screensaver"):
        return {"ok": True, "skipped": "already_screensaver"}
    fg = (st.get("foreground") or {}).get("package") or ""
    saved = {
        "locked_at": int(time.time()),
        "homeVisible": bool(st.get("homeVisible", True)),
        "package": fg,
    }
    p = _state_path(state_dir)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(saved), encoding="utf-8")
    client.request("POST", "/v1/open", {"target": "screensaver"})
    return {"ok": True, "action": "screensaver", "previous": saved}


def on_unlock(client, cfg: dict, state_dir: Path | None = None) -> dict:
    if not is_enabled(cfg):
        return {"ok": True, "skipped": "disabled"}
    p = _state_path(state_dir)
    if not p.is_file():
        return {"ok": True, "skipped": "no_saved_state"}
    try:
        saved = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        saved = {}
    try:
        p.unlink(missing_ok=True)
    except OSError:
        pass
    pkg = (saved.get("package") or "").strip()
    if not saved.get("homeVisible", True) and pkg and pkg != "com.omarchytv.home":
        client.launch(pkg)
        return {"ok": True, "restored": pkg}
    client.request("POST", "/v1/open", {"target": "home"})
    return {"ok": True, "restored": "home"}
