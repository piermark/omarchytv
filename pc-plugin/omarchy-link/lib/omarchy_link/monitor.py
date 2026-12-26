"""v2.26 monitoring wall as widget packs (opt-in, OFF by default).

Three bundled packs, installed only when asked (omarchy-link monitor install):
  prometheus   generic Prometheus instant queries
  http-check   simple HTTP up/down checks of home servers
  zabbix       generic Zabbix JSON-RPC API (problem.get, severities, host up/down)

Tokens (Zabbix API token, optional Prometheus bearer) are read by the packs from the owner-only secrets store
~/.config/omarchy-link/secrets.json, never from the editable config or a recipe, and never logged.
"""
from __future__ import annotations

from pathlib import Path

from . import config
from .maker import packs

PACKS = ("prometheus", "http-check", "zabbix")
ROOT = Path(__file__).resolve().parents[2]


def bundled_dir() -> Path:
    return ROOT / "examples" / "widget-packs"


def is_enabled(cfg: dict) -> bool:
    m = cfg.get("monitor")
    return bool(m.get("enabled", False)) if isinstance(m, dict) else False


def set_enabled(cfg: dict, enabled: bool) -> dict:
    cfg = dict(cfg)
    m = dict(cfg.get("monitor") or {}) if isinstance(cfg.get("monitor"), dict) else {}
    m["enabled"] = bool(enabled)
    cfg["monitor"] = m
    return cfg


def status() -> dict:
    have = {p["name"] for p in packs.installed()}
    return {name: name in have for name in PACKS}


def install(cfg: dict) -> dict:
    if not is_enabled(cfg):
        return {"ok": False, "skipped": "disabled"}
    done = []
    for name in PACKS:
        src = bundled_dir() / name
        if not (src / "manifest.json").is_file():
            continue
        packs.install(str(src))
        done.append(name)
    return {"ok": True, "installed": done}


def remove(cfg: dict) -> dict:
    removed = [n for n in PACKS if packs.remove(n)]
    return {"ok": True, "removed": removed}
