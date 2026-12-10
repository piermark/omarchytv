"""v2.24 widget packs: anyone can add a data source or a ready-made widget, in any language.

A pack is a folder in ~/.config/omarchy-link/widget-packs/<name>/:

    manifest.json   {"name": "juventus", "description": "Juventus: next match and last result",
                     "version": "1.0.0", "author": "…", "homepage": "https://…",
                     "fields": {"next": "next match", "last": "last result"},      # what the source prints
                     "args": {"team": "team id (default 496)"},                     # optional, for the AI and people
                     "refreshMin": 30}
    source          optional executable (Python, shell, Go…): reads {"args": {...}, "lang": "it"} as JSON on stdin and
                    prints one JSON object of fields (strings or numbers) on stdout, within 20 s, at most 64 KB.
    widget.json     optional ready-made recipe (docs/WIDGET-PACKS.md); it may use {"type": "pack", "name": "<this>"}.

The source runs on this PC only, as the person who installed the pack, in the pack's folder, without a shell and
with stdin, a timeout and an output limit. The AI can only name installed packs; it never writes or installs code.
Installing is a person's explicit act (omarchy-link widgets install), like any Omarchy plugin.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from .. import config

NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
MAX_OUT = 64 * 1024
TIMEOUT_S = 20


class PackError(ValueError):
    pass


def packs_dir() -> Path:
    return config.CONFIG_DIR / "widget-packs"


def _manifest(d: Path) -> dict | None:
    try:
        m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(m, dict) or m.get("name") != d.name or not NAME.match(d.name):
        return None
    return m


def installed() -> list[dict]:
    """[{name, description, fields, args, has_source, has_widget, version, homepage}] of valid packs."""
    out = []
    try:
        dirs = sorted(p for p in packs_dir().iterdir() if p.is_dir())
    except OSError:
        return out
    for d in dirs:
        m = _manifest(d)
        if not m:
            continue
        src = d / "source"
        out.append({"name": d.name, "description": str(m.get("description", ""))[:160],
                    "fields": {str(k)[:24]: str(v)[:80] for k, v in (m.get("fields") or {}).items()} if isinstance(m.get("fields"), dict) else {},
                    "args": {str(k)[:24]: str(v)[:80] for k, v in (m.get("args") or {}).items()} if isinstance(m.get("args"), dict) else {},
                    "has_source": src.is_file() and os.access(src, os.X_OK),
                    "has_widget": (d / "widget.json").is_file(),
                    "version": str(m.get("version", ""))[:20], "homepage": str(m.get("homepage", ""))[:200],
                    "refreshMin": m.get("refreshMin")})
    return out


def for_ai() -> str:
    """The packs the AI may use, one line each (empty when none)."""
    lines = []
    for p in installed():
        if not p["has_source"]:
            continue
        fields = ", ".join(p["fields"]) or "see its description"
        args = ("; args: " + ", ".join(f"{k} ({v})" for k, v in p["args"].items())) if p["args"] else ""
        lines.append(f'- pack "{p["name"]}": {p["description"]} Fields: {fields}{args}')
    return "\n".join(lines)


def run(name: str, args: dict | None = None, lang: str = "en", timeout: float = TIMEOUT_S) -> dict:
    """Runs an installed pack's source; returns its fields as strings."""
    if not NAME.match(str(name or "")):
        raise PackError(f"bad pack name {name!r}")
    d = packs_dir() / name
    if not _manifest(d):
        raise PackError(f"pack {name!r} is not installed (omarchy-link widgets list)")
    src = d / "source"
    if not (src.is_file() and os.access(src, os.X_OK)):
        raise PackError(f"pack {name!r} has no executable source")
    from .. import netpolicy
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "LC_ALL", "TZ", "XDG_CONFIG_HOME",
                                                         "XDG_STATE_HOME", "XDG_CACHE_HOME", "XDG_RUNTIME_DIR")}
    env["OMARCHY_WIDGET_LANG"] = lang
    if netpolicy.offline:
        env["OMARCHY_OFFLINE"] = "1"   # packs are asked to respect the offline mode (documented)
    try:
        p = subprocess.run([str(src)], input=json.dumps({"args": args or {}, "lang": lang}), capture_output=True,
                           text=True, timeout=timeout, cwd=str(d), env=env, start_new_session=True)
    except subprocess.TimeoutExpired:
        raise PackError(f"pack {name}: no answer within {int(timeout)} s") from None
    except OSError as e:
        raise PackError(f"pack {name}: {e}") from e
    if p.returncode != 0:
        raise PackError(f"pack {name}: " + ((p.stderr or "").strip().splitlines() or [f"exit {p.returncode}"])[-1][:120])
    out = p.stdout[:MAX_OUT + 1]
    if len(out) > MAX_OUT:
        raise PackError(f"pack {name}: output over 64 KB")
    try:
        obj = json.loads(out)
    except ValueError:
        raise PackError(f"pack {name}: the output is not a JSON object") from None
    if not isinstance(obj, dict):
        raise PackError(f"pack {name}: the output is not a JSON object")
    fields = {}
    for k, v in list(obj.items())[:40]:
        if re.match(r"^[a-z][a-z0-9_]{0,23}$", str(k)):
            fields[k] = json.dumps(v)[:400] if isinstance(v, (list, dict)) else " ".join(str(v).split())[:200]
    return fields


def ready_widget(name: str) -> dict:
    """A pack's ready-made recipe (widget.json)."""
    d = packs_dir() / str(name)
    if not NAME.match(str(name)) or not _manifest(d):
        raise PackError(f"pack {name!r} is not installed")
    try:
        return json.loads((d / "widget.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise PackError(f"pack {name!r} has no widget.json") from None


def install(src: str, run_cmd=subprocess.run) -> dict:
    """Copies a pack from a folder, or clones it from a git URL (https only). Returns its manifest entry.
    The caller has already shown the person that the pack's source will run on this PC and got a yes."""
    packs = packs_dir()
    packs.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=packs) as tmp:
        stage = Path(tmp) / "pack"
        if re.match(r"^https://[A-Za-z0-9.-]+/[\w./~-]+$", src):
            r = run_cmd(["git", "clone", "--depth", "1", "--quiet", src, str(stage)], capture_output=True, text=True,
                        timeout=120)
            if r.returncode != 0:
                raise PackError("git clone failed: " + (r.stderr or "").strip()[-160:])
            shutil.rmtree(stage / ".git", ignore_errors=True)
        else:
            p = Path(src).expanduser()
            if not (p / "manifest.json").is_file():
                raise PackError("a pack is a folder with manifest.json (or an https git URL)")
            shutil.copytree(p, stage, symlinks=False, ignore=shutil.ignore_patterns(".git"))
        try:
            m = json.loads((stage / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise PackError("manifest.json is not valid JSON") from None
        name = str(m.get("name", "")) if isinstance(m, dict) else ""
        if not NAME.match(name):
            raise PackError("manifest name: lowercase letters, digits and -, up to 40")
        dest = packs / name
        if dest.exists():
            shutil.rmtree(dest)
        stage.rename(dest)
    return next(p for p in installed() if p["name"] == name)


def remove(name: str) -> bool:
    d = packs_dir() / str(name)
    if not NAME.match(str(name)) or not d.is_dir():
        return False
    shutil.rmtree(d)
    return True
