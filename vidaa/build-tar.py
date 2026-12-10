"""Build a VIDAA deployment tar from the shared webos/app tree.

Output: vidaa/out/omarchytv-vidaa-<version>.tar.gz
        Unpack into /APPS/omarchytv/ on the TV.

Mirrors the structure of tizen/build-wgt.py:
  - copies webos/app/ as the base
  - injects vidaa-shim.js before compat.js in index.html
  - bundles fonts, wallpapers, fractals, saver from the Android assets tree
"""
import argparse
import hashlib
import re
import tarfile
import io
from pathlib import Path

root = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("output", nargs="?", type=Path, default=root / "vidaa/out")
args = parser.parse_args()
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=True)

# Read version from data.js (the "version" field in OMARCHY_DATA)
data_js = (root / "webos/app/data.js").read_text()
m = re.search(r'"version"\s*:\s*"([0-9]+\.[0-9]+\.[0-9]+)"', data_js)
if not m:
    raise ValueError("Could not read version from webos/app/data.js")
version = m.group(1)

target = out / ("omarchytv-vidaa-" + version + ".tar.gz")
if target.exists():
    parser.error("Build output already exists; choose a new output directory or delete " + str(target))

payload = {}

# Base: the shared webos/app tree
for path in (root / "webos/app").rglob("*"):
    if path.is_file():
        name = path.relative_to(root / "webos/app").as_posix()
        # Drop LG-specific files not needed on VIDAA
        if name != "appinfo.json" and not name.startswith("rooted/"):
            payload[name] = path.read_bytes()

# Optional assets from the Android launcher tree (same as Tizen build)
main = root / "launcher/app/src/main"
cal = main / "assets/racing_2026.json"
if cal.is_file():
    payload["racing_2026.json"] = cal.read_bytes()

for prefix, source in [
    ("fonts",       main / "res/font"),
    ("wallpapers",  main / "assets/wallpapers"),
    ("fractals",    main / "assets/fractals"),
    ("licenses",    main / "assets/licenses"),
    ("saver",       main / "assets/saver"),
]:
    if not source.is_dir():
        continue
    for path in source.rglob("*"):
        if path.is_file() and (prefix != "fonts" or path.suffix == ".ttf"):
            name = prefix + "/" + path.relative_to(source).as_posix()
            if name != "saver/index.html" or name not in payload:
                payload[name] = path.read_bytes()

# Inject vidaa-shim.js before compat.js in index.html
payload["vidaa-shim.js"] = (root / "vidaa/vidaa-shim.js").read_bytes()
html = payload["index.html"].decode()
assert html.count('<script src="compat.js"></script>') == 1, \
    "Expected exactly one compat.js script tag in index.html"
payload["index.html"] = html.replace(
    '<script src="compat.js"></script>',
    '<script src="vidaa-shim.js"></script>\n<script src="compat.js"></script>'
).encode()

# Sanity checks
assert "fonts/caskaydia_mono_regular.ttf" in payload, "Missing CaskaydiaMono font"

# Write tar.gz — entries sorted for reproducibility
with tarfile.open(target, "w:gz") as archive:
    for name in sorted(payload.keys()):
        data = payload[name]
        info = tarfile.TarInfo(name="omarchytv/" + name)
        info.size = len(data)
        info.mode = 0o644
        archive.addfile(info, io.BytesIO(data))

print(str(target))
print(hashlib.sha256(target.read_bytes()).hexdigest())
print("Serve it to the TV browser: omarchy-tv webos-serve --tv-app " + str(target) + "  then open http://<PC-IP>:8765/tv/")
