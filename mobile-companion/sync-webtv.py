#!/usr/bin/env python3
"""Generate mobile-companion/app/src/main/assets/webtv/ from webos/app/.

Mirrors vidaa/build-tar.py so the Mobile Companion's built-in /tv/ HTTP server
(and VIDAA Android server base) always serves the current OmarchyTV web launcher:
  - copies webos/app/ as the base (excluding appinfo.json and rooted/)
  - injects vidaa/vidaa-shim.js before compat.js in index.html
  - in full build mode (default), also bundles fonts, wallpapers, fractals,
    licenses, saver and racing_2026.json from launcher/app/src/main/
  - in --core-only mode, writes only the lightweight HTML/JS/JSON/saver core
    so the repo stays small while never drifting from webos/app/.
"""
import argparse
import hashlib
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "mobile-companion/app/src/main/assets/webtv"
CORE_EXTS = {".html", ".js", ".json", ".css", ".svg", ".txt"}


def build_payload(root: Path = ROOT, core_only: bool = False) -> dict[str, bytes]:
    webos_app = root / "webos/app"
    data_js = (webos_app / "data.js").read_text(encoding="utf-8")
    if not re.search(r'"version"\s*:\s*"([0-9]+\.[0-9]+\.[0-9]+)"', data_js):
        raise ValueError("Could not read version from webos/app/data.js")

    payload: dict[str, bytes] = {}
    for path in sorted(webos_app.rglob("*")):
        if not path.is_file():
            continue
        name = path.relative_to(webos_app).as_posix()
        if name == "appinfo.json" or name.startswith("rooted/"):
            continue
        if core_only:
            if name.startswith(("vendor/", "wallpapers-1080/", "fractals/", "games/")):
                continue
            if path.suffix.lower() not in CORE_EXTS:
                continue
        payload[name] = path.read_bytes()

    if not core_only:
        main = root / "launcher/app/src/main"
        cal = main / "assets/racing_2026.json"
        if cal.is_file():
            payload["racing_2026.json"] = cal.read_bytes()
        for prefix, source in [
            ("fonts", main / "res/font"),
            ("wallpapers", main / "assets/wallpapers"),
            ("fractals", main / "assets/fractals"),
            ("licenses", main / "assets/licenses"),
            ("saver", main / "assets/saver"),
        ]:
            if not source.is_dir():
                continue
            for path in sorted(source.rglob("*")):
                if path.is_file() and (prefix != "fonts" or path.suffix == ".ttf"):
                    name = prefix + "/" + path.relative_to(source).as_posix()
                    if name != "saver/index.html" or name not in payload:
                        payload[name] = path.read_bytes()

    # Inject vidaa-shim.js before compat.js in index.html (same as vidaa/build-tar.py)
    payload["vidaa-shim.js"] = (root / "vidaa/vidaa-shim.js").read_bytes()
    html = payload["index.html"].decode("utf-8")
    if html.count('<script src="compat.js"></script>') != 1:
        raise ValueError("Expected exactly one compat.js script tag in index.html")
    payload["index.html"] = html.replace(
        '<script src="compat.js"></script>',
        '<script src="vidaa-shim.js"></script>\n<script src="compat.js"></script>',
    ).encode("utf-8")

    if not core_only and "fonts/caskaydia_mono_regular.ttf" not in payload:
        raise ValueError("Missing CaskaydiaMono font in full payload")

    return payload


def write_payload(payload: dict[str, bytes], out_dir: Path) -> None:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in sorted(payload.keys()):
        dest = out_dir / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(payload[name])


def check_sync(out_dir: Path, root: Path = ROOT, core_only: bool = True) -> list[str]:
    expected = build_payload(root=root, core_only=core_only)
    diffs: list[str] = []
    if not out_dir.is_dir():
        return [f"missing directory: {out_dir}"]
    actual_files = {
        p.relative_to(out_dir).as_posix()
        for p in out_dir.rglob("*")
        if p.is_file()
    }
    for name, data in sorted(expected.items()):
        p = out_dir / name
        if not p.is_file():
            diffs.append(f"missing: {name}")
        elif p.read_bytes() != data:
            diffs.append(f"drifted: {name}")
    for extra in sorted(actual_files - set(expected.keys())):
        if extra == "icon.png":
            continue
        diffs.append(f"extra: {extra}")
    return diffs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--core-only", action="store_true",
                        help="Write only core HTML/JS/JSON/saver files (lightweight repo sync)")
    parser.add_argument("--check", action="store_true",
                        help="Fail non-zero if --out has drifted from webos/app/")
    args = parser.parse_args(argv)
    if args.check:
        diffs = check_sync(args.out, core_only=args.core_only)
        if diffs:
            for d in diffs[:20]:
                print(d, file=sys.stderr)
            return 1
        print("OK: mobile-companion webtv is in sync with webos/app/")
        return 0
    payload = build_payload(core_only=args.core_only)
    write_payload(payload, args.out)
    digest = hashlib.sha256(b"".join(payload[k] for k in sorted(payload))).hexdigest()[:12]
    print(f"Synced {len(payload)} files to {args.out} ({digest})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
