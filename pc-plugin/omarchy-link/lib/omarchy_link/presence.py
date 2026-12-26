"""v2.26 phone presence on the LAN (opt-in, OFF by default, no cloud).

Watches one configured phone on the home LAN with the kernel neighbour table (ARP / IPv6 neighbour, ip neigh) and,
when ping is installed, an ICMP ping. When the phone arrives or leaves, runs a scene from
~/.config/omarchy-tv/scenes (scenes must be on too).

config.json:
  "presence": {"enabled": false, "phone": "192.0.2.30", "mac": "", "arrive": "welcome-home", "leave": "away",
               "intervalSec": 30, "awayAfter": 3}
"""
from __future__ import annotations

import ipaddress
import json
import re
import shutil
import subprocess
import time
from pathlib import Path

from . import config, scenes

MAC = re.compile(r"^([0-9a-f]{2}:){5}[0-9a-f]{2}$")


def _conf(cfg: dict) -> dict:
    c = cfg.get("presence")
    return c if isinstance(c, dict) else {}


def is_enabled(cfg: dict) -> bool:
    return bool(_conf(cfg).get("enabled", False))


def set_enabled(cfg: dict, enabled: bool) -> dict:
    cfg = dict(cfg)
    c = dict(_conf(cfg))
    c["enabled"] = bool(enabled)
    cfg["presence"] = c
    return cfg


def lan_target(value: str) -> bool:
    try:
        ip = ipaddress.ip_address((value or "").strip())
    except ValueError:
        return False
    return ip.is_private or ip.is_link_local


def neigh_table(run=subprocess.run) -> str:
    if shutil.which("ip"):
        try:
            r = run(["ip", "neigh", "show"], capture_output=True, text=True, timeout=5)
            if r.returncode == 0:
                return r.stdout
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        return Path("/proc/net/arp").read_text()
    except OSError:
        return ""


def in_neigh(table: str, phone: str, mac: str = "") -> bool:
    mac = (mac or "").lower()
    for line in table.splitlines():
        parts = line.split()
        if not parts:
            continue
        low = [p.lower() for p in parts]
        if "failed" in low or "incomplete" in low or "0x0" in low:
            continue
        macs = [p for p in low if MAC.match(p) and p != "00:00:00:00:00:00"]
        if phone and parts[0] == phone and macs:
            return True
        if mac and mac in macs:
            return True
    return False


def ping(phone: str, run=subprocess.run) -> bool:
    exe = shutil.which("ping")
    if not exe or not phone:
        return False
    try:
        r = run([exe, "-c", "1", "-W", "1", phone], capture_output=True, text=True, timeout=4)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def probe(cfg: dict, neigh=neigh_table, ping_fn=ping) -> bool:
    c = _conf(cfg)
    phone = str(c.get("phone") or "").strip()
    mac = str(c.get("mac") or "").strip().lower()
    if phone and not lan_target(phone):
        return False
    if not phone and not MAC.match(mac):
        return False
    if in_neigh(neigh(), phone, mac):
        return True
    return bool(phone) and ping_fn(phone)


class Tracker:
    """Turns probe results into arrive/leave events; leaving needs away_after misses in a row."""

    def __init__(self, away_after: int = 3):
        self.away_after = max(1, int(away_after))
        self.home: bool | None = None
        self.misses = 0

    def update(self, present: bool) -> str | None:
        if present:
            self.misses = 0
            if self.home is True:
                return None
            was = self.home
            self.home = True
            return "arrive" if was is False else None   # first sighting at startup is not an arrival
        if self.home is None:
            self.home = False
            return None
        if self.home is False:
            return None
        self.misses += 1
        if self.misses >= self.away_after:
            self.home = False
            self.misses = 0
            return "leave"
        return None


def state_path() -> Path:
    return config.STATE_DIR / "presence.json"


def check(cfg: dict, client=None, tracker: Tracker | None = None, present: bool | None = None,
          runner=scenes.run_scene) -> dict:
    if not is_enabled(cfg):
        return {"ok": False, "skipped": "disabled"}
    c = _conf(cfg)
    here = probe(cfg) if present is None else present
    if tracker is None:
        tracker = Tracker(c.get("awayAfter", 3))
        try:
            saved = json.loads(state_path().read_text())
            tracker.home = saved.get("home")
            tracker.misses = int(saved.get("misses", 0))
        except (OSError, ValueError, TypeError):
            pass
    event = tracker.update(here)
    try:
        state_path().parent.mkdir(parents=True, exist_ok=True)
        state_path().write_text(json.dumps({"home": tracker.home, "misses": tracker.misses, "at": int(time.time())}))
    except OSError:
        pass
    out = {"ok": True, "present": here, "event": event}
    if event:
        name = str(c.get("arrive" if event == "arrive" else "leave") or "")
        if name:
            try:
                out["scene"] = runner(name, cfg, client)
            except scenes.SceneError as e:
                out["scene"] = {"ok": False, "error": str(e)}
    return out


def watch(cfg: dict, client=None, sleep=time.sleep, iterations: int | None = None) -> None:
    c = _conf(cfg)
    try:
        interval = max(10, int(c.get("intervalSec", 30)))
    except (TypeError, ValueError):
        interval = 30
    n = 0
    while iterations is None or n < iterations:
        if not is_enabled(cfg):
            return
        check(cfg, client)
        n += 1
        if iterations is None or n < iterations:
            sleep(interval)
