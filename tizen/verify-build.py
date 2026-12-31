"""Check both widget build entry points without signing or contacting a TV."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

root = Path(__file__).resolve().parent.parent
out = root / "tizen/out"
out.mkdir(exist_ok=True)
work = Path(tempfile.mkdtemp(prefix="verify-build-", dir=out))
env = dict(os.environ, TIZEN_PROFILE="", OMARCHY_THEMES="")
version = ET.parse(root / "tizen/config.xml").getroot().get("version")
filename = "OmarchyTV-tizen-" + version + "-unsigned.wgt"


ALLOWED_PUBLIC_PRIVILEGES = {
    "http://tizen.org/privilege/internet",
    "http://tizen.org/privilege/application.launch",
    "http://tizen.org/privilege/appmanager.launch",
    "http://tizen.org/privilege/application.info",
    "http://tizen.org/privilege/tv.inputdevice",
    "http://tizen.org/privilege/tv.window",
}
REQUIRED_PUBLIC_PRIVILEGES = {
    "http://tizen.org/privilege/internet",
    "http://tizen.org/privilege/application.launch",
    "http://tizen.org/privilege/application.info",
    "http://tizen.org/privilege/tv.inputdevice",
    "http://tizen.org/privilege/tv.window",
}
W3C_NS = "http://www.w3.org/ns/widgets"
TIZEN_NS = "http://tizen.org/ns/widgets"
STRICT_ORIGINS = os.environ.get("TIZEN_STRICT_ORIGINS", "") == "1"


def verify_config_xml(raw_xml):
    """Validate packaged config.xml privileges, access origins, and TV profile."""
    widget = ET.fromstring(raw_xml)
    priv_nodes = widget.findall(f"{{{TIZEN_NS}}}privilege")
    priv_list = [p.get("name", "") for p in priv_nodes]
    assert len(priv_list) == len(set(priv_list)), "Duplicate privileges in config.xml"
    priv_set = set(priv_list)
    unexpected = sorted(priv_set - ALLOWED_PUBLIC_PRIVILEGES)
    assert not unexpected, "Unexpected or non-public Tizen privileges: " + str(unexpected)
    missing = sorted(REQUIRED_PUBLIC_PRIVILEGES - priv_set)
    assert not missing, "Missing required Tizen privileges: " + str(missing)

    access_nodes = widget.findall(f"{{{W3C_NS}}}access")
    assert access_nodes, "config.xml must declare at least one <access> element"
    origins = []
    for node in access_nodes:
        origin = (node.get("origin") or "").strip()
        assert origin == "*" or re.fullmatch(r"https?://[^\s/]+", origin), "Invalid <access> origin: " + repr(origin)
        origins.append(origin)
    has_wildcard = "*" in origins
    if STRICT_ORIGINS:
        assert not has_wildcard, "Wildcard <access origin=\"*\"> rejected under TIZEN_STRICT_ORIGINS=1"

    profiles = [p.get("name") for p in widget.findall(f"{{{TIZEN_NS}}}profile")]
    assert "tv-samsung" in profiles, "Missing tv-samsung profile in config.xml"
    settings = widget.findall(f"{{{TIZEN_NS}}}setting")
    assert settings and settings[0].get("background-support") == "disable", "Expected background-support=disable"
    return {"privileges": sorted(priv_set), "origins": origins, "wildcard_origin": has_wildcard}


def run(argv, expected=0, extra_env=None):
    result = subprocess.run(argv, cwd=root, env=extra_env or env, capture_output=True, text=True)
    if result.returncode != expected:
        raise RuntimeError(result.stdout + result.stderr)
    return result


run([sys.executable, str(root / "tizen/build-wgt.py"), str(work / "python")])
run(["bash", str(root / "tizen/build-wgt.sh"), str(work / "shell")])
first = work / "python" / filename
second = work / "shell" / filename
assert first.read_bytes() == second.read_bytes(), "Build entry points must produce the same archive"
with zipfile.ZipFile(first) as archive:
    names = set(archive.namelist())
    assert archive.testzip() is None
    required = {"config.xml", "index.html", "app.js", "data.js", "compat.js", "tizen-shim.js",
                "icon.png", "fonts/caskaydia_mono_regular.ttf", "saver/tte-bundle.js"}
    assert required <= names, "Missing assets: " + str(sorted(required - names))
    assert "appinfo.json" not in names and not any(n.startswith("rooted/") for n in names)
    assert not any(n.lower().endswith((".p12", ".pfx", ".pem", ".key", ".tpk", ".dll", ".map")) for n in names)
    assert not any(Path(n).name == ".DS_Store" or Path(n).name.startswith(".env") for n in names)
    cfg_report = verify_config_xml(archive.read("config.xml"))
    html = archive.read("index.html").decode()
    assert html.index('src="tizen-shim.js"') < html.index('src="compat.js"')
    for ref in re.findall(r'(?:src|href)="([^"#]+)"', html):
        if not re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", ref):
            path = ref.split("?", 1)[0].split("#", 1)[0]
            assert path in names, "Missing HTML asset: " + path
    assert archive.read("icon.png").startswith(b"\x89PNG")
    wallpapers = [n for n in names if n.startswith("wallpapers/") and n.endswith(".webp")]
    assert wallpapers and all(archive.read(n).startswith(b"RIFF") for n in wallpapers)

filtered_env = dict(env, OMARCHY_THEMES="tokyo-night")
run([sys.executable, str(root / "tizen/build-wgt.py"), str(work / "filtered")], extra_env=filtered_env)
with zipfile.ZipFile(work / "filtered" / filename) as filtered:
    fnames = set(filtered.namelist())
    assert "wallpapers-1080/index.js" in fnames, "OMARCHY_THEMES must keep wallpapers-1080/index.js"
    assert any(n.startswith("wallpapers/tokyo-night/") for n in fnames)
    assert not any(n.startswith("wallpapers/catppuccin/") for n in fnames)

before = hashlib.sha256(first.read_bytes()).hexdigest()
repeat = run([sys.executable, str(root / "tizen/build-wgt.py"), str(work / "python")], expected=2)
assert "already exists" in repeat.stderr
assert hashlib.sha256(first.read_bytes()).hexdigest() == before

stub_dir = work / "bin"
stub_dir.mkdir()
record = work / "signing-request.json"
stub = stub_dir / "tizen"
stub.write_text("#!" + sys.executable + "\nimport json, os, pathlib, sys\n"
                "pathlib.Path(os.environ['BUILD_TEST_RECORD']).write_text(json.dumps(sys.argv[1:]))\n")
stub.chmod(0o755)
signing_env = dict(env, PATH=str(stub_dir) + os.pathsep + env.get("PATH", ""),
                   TIZEN_PROFILE="test profile", BUILD_TEST_RECORD=str(record))
run(["bash", str(root / "tizen/build-wgt.sh"), str(work / "profile")], extra_env=signing_env)
args = json.loads(record.read_text())
assert args == ["package", "-t", "wgt", "-s", "test profile", "-o", str(work / "profile/signed"),
                "--", str(work / "profile/stage")]
assert (work / "profile" / filename).read_bytes() == first.read_bytes()
with zipfile.ZipFile(first) as archive:
    assert all((work / "profile/stage" / name).read_bytes() == archive.read(name) for name in names)

print("PASS: complete identical widgets, HTML assets, config.xml privileges/origins, no overwrite, and signing CLI contract")
if cfg_report["wildcard_origin"]:
    print('NOTE: config.xml uses wildcard <access origin="*"> (set TIZEN_STRICT_ORIGINS=1 for strict origin allow-list builds).')
print("Signing used a stub CLI; certificate validation requires the real Samsung tools.")
print("Build evidence retained in " + str(work))
