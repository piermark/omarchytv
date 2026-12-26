"""v2.26 PC terminal mirror on the TV (read-only text, manual start, visible PC indicator).

Rules enforced by design:
  - Must be started manually every time (no auto-start, no persistence).
  - Streams only to a paired, connected TV over encrypted Link.
  - Shows a visible PC indicator while active (Waybar state JSON + desktop notification).
  - Strictly read-only (never accepts input from the TV).
  - Stops the TV view and clears the PC indicator as soon as the command exits.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from . import config

INDICATOR_FILE = "term-mirror-active.json"
NOTIFY_ID = "262601"
MAX_LINES = 60


def indicator_path(state_dir: Path | None = None) -> Path:
    base = state_dir if state_dir is not None else config.DIR
    return base / INDICATOR_FILE


def waybar_status(state_dir: Path | None = None) -> dict:
    """Return Waybar custom-module JSON showing when terminal mirroring is active."""
    p = indicator_path(state_dir)
    if not p.is_file():
        return {"text": "", "class": "inactive", "tooltip": ""}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"text": "", "class": "inactive", "tooltip": ""}
    if not data.get("active"):
        return {"text": "", "class": "inactive", "tooltip": ""}
    tv = data.get("tv") or "TV"
    cmd = data.get("cmd") or "terminal"
    return {
        "text": "TV TERM ●",
        "class": "active",
        "tooltip": f"Mirroring terminal ({cmd}) to {tv} (read-only)",
    }


def _set_indicator(tv_name: str, cmd_label: str, state_dir: Path | None = None,
                   notify_fn=None) -> Path:
    p = indicator_path(state_dir)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({
        "active": True,
        "tv": tv_name,
        "cmd": cmd_label,
        "pid": os.getpid(),
        "started_at": int(time.time()),
    }), encoding="utf-8")
    if notify_fn is not None:
        notify_fn(True, tv_name, cmd_label)
    elif shutil.which("notify-send"):
        try:
            subprocess.run(
                ["notify-send", "-u", "low", "-t", "0", "-r", NOTIFY_ID,
                 "OmarchyTV · Terminal mirroring active",
                 f"Read-only stream to {tv_name}: {cmd_label}"],
                capture_output=True, timeout=2,
            )
        except (OSError, subprocess.SubprocessError):
            pass
    return p


def _clear_indicator(state_dir: Path | None = None, notify_fn=None) -> None:
    p = indicator_path(state_dir)
    try:
        p.unlink(missing_ok=True)
    except OSError:
        pass
    if notify_fn is not None:
        notify_fn(False, "", "")
    elif shutil.which("notify-send"):
        try:
            subprocess.run(
                ["notify-send", "-u", "low", "-t", "1500", "-r", NOTIFY_ID,
                 "OmarchyTV · Terminal mirroring stopped", "Stream ended."],
                capture_output=True, timeout=2,
            )
        except (OSError, subprocess.SubprocessError):
            pass


def run_mirrored(client, cmd: list[str], tv_name: str = "TV",
                 state_dir: Path | None = None, notify_fn=None,
                 min_interval: float = 0.2) -> int:
    """Run a command locally and mirror its stdout/stderr text read-only to the paired TV."""
    if not cmd:
        raise ValueError("pass a command to mirror, e.g. omarchy-link tv term -- make build")
    # Verify TV is paired and reachable before starting the command
    client.status()
    label = " ".join(cmd)[:80]
    _set_indicator(tv_name, label, state_dir=state_dir, notify_fn=notify_fn)
    lines: list[str] = []
    last_push = 0.0
    rc = 0
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            print(line, end="", flush=True)
            lines.append(line.rstrip("\r\n"))
            if len(lines) > MAX_LINES:
                lines = lines[-MAX_LINES:]
            now = time.monotonic()
            if now - last_push >= min_interval:
                client.request("PUT", "/v1/term", {"title": label, "text": "\n".join(lines)})
                last_push = now
        rc = proc.wait()
        if lines:
            client.request("PUT", "/v1/term", {"title": label, "text": "\n".join(lines)})
        return rc
    finally:
        try:
            client.request("DELETE", "/v1/term", {})
        except Exception:
            pass
        _clear_indicator(state_dir=state_dir, notify_fn=notify_fn)
