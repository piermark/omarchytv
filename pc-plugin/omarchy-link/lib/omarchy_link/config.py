"""Paths, user config and pairing state. Secrets live only in owner-only files."""

from __future__ import annotations

import json
import os
import secrets
import socket
import stat
import tempfile
from pathlib import Path

HOME = Path.home()


def _xdg(var: str, default: str) -> Path:
    return Path(os.environ.get(var) or (HOME / default))


CONFIG_DIR = _xdg("XDG_CONFIG_HOME", ".config") / "omarchy-link"
STATE_DIR = _xdg("XDG_STATE_HOME", ".local/state") / "omarchy-link"
CACHE_DIR = _xdg("XDG_CACHE_HOME", ".cache") / "omarchy-link"


class UnsafeRuntimeDir(RuntimeError):
    """The runtime directory is not a real directory owned by this user with mode 0700: refuse to use it."""


def _private_dir_ok(st: os.stat_result) -> bool:
    return stat.S_ISDIR(st.st_mode) and st.st_uid == os.getuid() and not st.st_mode & (stat.S_IRWXG | stat.S_IRWXO)


def _runtime_base() -> Path:
    """$XDG_RUNTIME_DIR when it is what the spec says it is (absolute, a real directory, ours, 0700), else the
    system temp dir; in the latter case the per-user directory below is created and checked by runtime_dir()."""
    xdg = os.environ.get("XDG_RUNTIME_DIR") or ""
    if xdg and os.path.isabs(xdg):
        try:
            if _private_dir_ok(os.lstat(xdg)):
                return Path(xdg)
        except OSError:
            pass
    return Path(tempfile.gettempdir())


RUNTIME_DIR = _runtime_base() / f"omarchy-link-{os.getuid()}"

CONFIG_FILE = CONFIG_DIR / "config.json"
WIDGETS_FILE = CONFIG_DIR / "widgets.json"
AI_FILE = CONFIG_DIR / "ai.json"
PAIRING_FILE = STATE_DIR / "pairing.json"
SYNC_FILE = STATE_DIR / "last-sync.json"

OMARCHY_STATE = HOME / ".local/state/omarchy/current"

DEFAULTS = {
    "themeSync": True,          # push colours on theme change
    "wallpaperSync": True,      # and the current background
    "themeFromTv": True,
    "mediaFromTv": True,        # Cinemarchy may browse and play this PC's media folders (XDG Videos, Music, Pictures, Download, ~/Movies)
    "powerFromTv": True,        # TV off -> suspend after powerGraceS; TV on -> it wakes this PC (TV side: off until enabled)
    "powerGraceS": 60,
    "updateFromTv": True,       # LG/Samsung "Update via PC" (omarchy-tv webos-serve) may install official releases
    "livingToTv": True,         # Living screensaver feed (the TV asks for notifications / GitHub / X; off there by default)
    "githubUser": None,         # default: gh's signed-in login
    "githubRepos": [],          # e.g. ["piermark/omarchytv"]: stars, forks, PRs on your repos
    "xApi": True,               # X API mentions when the TV picks "X: API" (needs `omarchy-link x setup`)
    "xPollMinutes": 3,          # only while the TV screensaver runs, only new mentions
    "xMonthlyUsd": 1.0,         # estimated X API spend per month; polling stops at this
    "omastormFromTv": True,     # the TV's Omastorm plugin may show this PC's Omastorm window (stream of that window only)
    "liftoffToTv": True,        # show `omarchy-link liftoff -- <build>` and TV updates as a countdown on the TV
    "onAirToTv": False,         # opt-in: push PipeWire mic/cam IN CALL state to TV        # the TV may switch the PC's theme ("theme_set"; the TV asks only when its own setting is on)
    "pcPane": True,             # push the "this PC" info pane every minute while connected
    "aiCredits": True,          # push ai.json providers (if the file exists)
    "aiRefreshMinutes": 15,
    "aiSourcesFromTv": True,
    "castPrefer": "cast",       # Send to TV: "cast" (Google Cast via catt) or "link" (OmarchyTV) first
    "castDevice": None,         # Cast device name; None = the only one / the one named like the TV
    "castServe": False,         # UNENCRYPTED serving from this PC (plain HTTP, TV-only port): big files, --screen, console (also --serve). Off.
    "agentMonitor": {"enabled": False},  # live agent feed on the TV (docs/AGENTS.md); off until enabled
    "agentControlFromTv": False,  # let the TV send instructions to an idle agent session
    "agentConfirm": True,       # ...and only after a click on a PC notification
    "agentToolApprovalFromTv": False,  # never let TV instructions auto-approve tool permissions
    "prompt": None,             # {"user", "host"} for the TV's home prompt; None = not sent    # the TV may switch mirror sources on/off ("ai_sources" event)
    "assistant": True,          # answer voice questions from the TV (assistant.json, signed-in CLIs)
    "allowOtherSubnets": False,
    "tailscale": False,   # v2.21: also talk to TVs on this PC's tailnet (100.64.0.0/10), see docs/TAILSCALE.md
    "actions": {},              # id -> {"label", "exec": [argv], "confirm": true}
    "localModelUrl": None,      # opt-in (Omarchy 4.6): local/LAN/tailnet OpenAI-compatible base URL
    "localModelName": None,     # opt-in model name for localModelUrl
}


def _tighten(path: Path, expect: os.stat_result) -> None:
    """chmod 0700 through an O_NOFOLLOW descriptor, only if it is still the directory we checked."""
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        st = os.fstat(fd)
        if (st.st_dev, st.st_ino) != (expect.st_dev, expect.st_ino) or st.st_uid != os.getuid():
            raise UnsafeRuntimeDir(f"{path} changed while it was being checked")
        if stat.S_IMODE(st.st_mode) != 0o700:
            os.fchmod(fd, 0o700)
    finally:
        os.close(fd)


def ensure_private_dir(path: Path, strict: bool | None = None) -> Path:
    """Creates `path` with mode 0700 (os.mkdir is atomic: we either create it or find it) and checks it.

    strict (the default for the runtime dir, which may sit in the shared /tmp): checked with lstat, so it must be
    a real directory, not a symlink, owned by this user; looser permission bits are tightened through an
    O_NOFOLLOW descriptor. Anything else raises UnsafeRuntimeDir and nothing is written (fail closed).
    Not strict (config/state/cache dirs under $HOME, where a dotfiles manager may symlink them): the directory
    a symlink points to must still be a directory owned by this user, and it is tightened the same way."""
    path = Path(path)
    if strict is None:
        strict = path == RUNTIME_DIR or RUNTIME_DIR in path.parents
    if not path.parent.is_dir():
        if strict:
            raise UnsafeRuntimeDir(f"{path.parent} does not exist")
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        os.mkdir(path, 0o700)
    except FileExistsError:
        pass
    try:
        st = os.lstat(path)
        if not strict and stat.S_ISLNK(st.st_mode):
            path = path.resolve(strict=True)
            st = os.lstat(path)
    except OSError as e:
        raise UnsafeRuntimeDir(f"{path}: {e}") from e
    if not stat.S_ISDIR(st.st_mode):
        kind = "a symlink" if stat.S_ISLNK(st.st_mode) else "not a directory"
        raise UnsafeRuntimeDir(f"{path} is {kind}: refusing to use it (remove it and try again)")
    if st.st_uid != os.getuid():
        raise UnsafeRuntimeDir(f"{path} is owned by uid {st.st_uid}, not by you: refusing to use it")
    if stat.S_IMODE(st.st_mode) != 0o700:
        _tighten(path, st)
    return path


def runtime_dir() -> Path:
    """The checked per-user runtime directory (locks, liftoff state)."""
    return ensure_private_dir(RUNTIME_DIR, strict=True)


def read_json(path: Path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except (OSError, ValueError) as e:
        raise ValueError(f"cannot read {path}: {e}") from e


def write_json_private(path: Path, data) -> None:
    """Atomic write, mode 0600, parent 0700."""
    ensure_private_dir(path.parent)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=True)
            f.write("\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def is_private_file(path: Path) -> bool:
    st = path.stat()
    return st.st_uid == os.getuid() and not st.st_mode & (stat.S_IRWXG | stat.S_IRWXO)


def load_config() -> dict:
    cfg = dict(DEFAULTS)
    user = read_json(CONFIG_FILE, {})
    if isinstance(user, dict):
        cfg.update(user)
    from . import netcheck, netpolicy
    netcheck.allow_tailnet = cfg.get("tailscale") is True
    netpolicy.offline = cfg.get("offline") is True       # v2.24
    netpolicy.wireguard = cfg.get("wireguard") is True   # v2.24
    if netpolicy.offline:
        netpolicy.install_guard()   # only then: online, urllib stays exactly as it was
    return cfg


def save_config(changes: dict) -> dict:
    """Merge `changes` into config.json (None deletes a key)."""
    cur = read_json(CONFIG_FILE, {})
    cur = cur if isinstance(cur, dict) else {}
    for k, v in changes.items():
        if v is None:
            cur.pop(k, None)
        else:
            cur[k] = v
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    write_json_private(CONFIG_FILE, cur)
    return cur


class Pairing:
    """~/.local/state/omarchy-link/pairing.json (0600): one TV for now."""

    def __init__(self, data: dict):
        self.data = data

    @classmethod
    def load(cls) -> "Pairing":
        data = read_json(PAIRING_FILE, {})
        if data and not is_private_file(PAIRING_FILE):
            os.chmod(PAIRING_FILE, 0o600)
        if not data.get("pcId"):
            data["pcId"] = secrets.token_hex(16)
        data.setdefault("pcName", socket.gethostname())
        return cls(data)

    def save(self) -> None:
        write_json_private(PAIRING_FILE, self.data)

    @property
    def pc_id(self) -> str:
        return self.data["pcId"]

    @property
    def pc_name(self) -> str:
        return self.data["pcName"]

    @property
    def tv(self) -> dict | None:
        return self.data.get("tv")

    @property
    def paired(self) -> bool:
        return bool(self.tv and self.tv.get("token"))

    @property
    def tvs(self) -> list[dict]:
        """Every paired TV, primary first (2.13 multi-device theme sync). Extras live under "tvs"."""
        out, seen = [], set()
        for t in [self.tv] + list(self.data.get("tvs") or []):
            if t and t.get("token") and t.get("id") not in seen:
                seen.add(t.get("id")); out.append(t)
        return out

    def set_tv(self, tv: dict) -> None:
        old = self.data.get("tv")
        extras = [t for t in (self.data.get("tvs") or []) if t.get("id") != tv.get("id")]
        if old and old.get("token") and old.get("id") != tv.get("id"):
            extras = [t for t in extras if t.get("id") != old.get("id")] + [old]  # keep the previous TV paired
        if extras:
            self.data["tvs"] = extras
        else:
            self.data.pop("tvs", None)
        self.data["tv"] = tv
        self.save()

    def forget(self) -> None:
        """Forget the primary TV; the next extra TV (if any) becomes primary."""
        self.data.pop("tv", None)
        extras = list(self.data.get("tvs") or [])
        if extras:
            self.data["tv"] = extras.pop(0)
            if extras:
                self.data["tvs"] = extras
            else:
                self.data.pop("tvs", None)
        self.save()
