"""v2.26 Screenshot to TV: omarchy-link tv screenshot [--region] [FILE]."""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from . import cast


class ScreenshotError(RuntimeError):
    """Raised when no screenshot tool is available or capture fails/is cancelled."""


def capture_screenshot(region: bool = False, out_path: Path | None = None,
                       which_fn=shutil.which, run_fn=subprocess.run) -> Path:
    """Capture the PC screen (or a selected region) to a PNG file."""
    target = Path(out_path) if out_path else Path(tempfile.mkstemp(prefix="otv-shot-", suffix=".png")[1])
    if which_fn("grim"):
        if region:
            if not which_fn("slurp"):
                raise ScreenshotError("slurp is required for --region screenshots")
            sel = run_fn(["slurp"], capture_output=True, text=True, timeout=60)
            geom = (sel.stdout or "").strip()
            if sel.returncode != 0 or not geom:
                raise ScreenshotError("region selection cancelled")
            cmd = ["grim", "-g", geom, str(target)]
        else:
            cmd = ["grim", str(target)]
    elif which_fn("scrot"):
        cmd = ["scrot", "-s", str(target)] if region else ["scrot", str(target)]
    else:
        raise ScreenshotError("no screenshot tool found (install grim + slurp on Wayland)")
    r = run_fn(cmd, capture_output=True, text=True, timeout=30)
    if r.returncode != 0 or not target.is_file() or target.stat().st_size == 0:
        raise ScreenshotError((r.stderr or "").strip() or "screenshot capture failed")
    return target


def send_screenshot(client, region: bool = False, file_path: str | None = None,
                    capture_fn=capture_screenshot) -> dict:
    """Capture (or read) a screenshot and show it fullscreen on the paired TV over encrypted Link."""
    temp_file: Path | None = None
    try:
        if file_path:
            p = Path(file_path)
            if not p.is_file():
                raise ScreenshotError(f"file not found: {file_path}")
        else:
            p = capture_fn(region=region)
            temp_file = p
        item = cast.classify(str(p), "image", "Screenshot", None)
        res = cast.via_link(client, item, serve_ok=False, wait=False, say=lambda _m: None)
        return {"ok": True, "region": bool(region), "bytes": p.stat().st_size, "result": res}
    finally:
        if temp_file is not None:
            try:
                temp_file.unlink(missing_ok=True)
            except OSError:
                pass
