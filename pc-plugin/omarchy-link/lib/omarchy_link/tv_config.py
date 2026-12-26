"""v2.26 The TV as a dotfile: omarchy-link tv config edit.

Opens the paired TV's settings as a formatted JSON text file in $EDITOR.
Pairing tokens, API keys, passwords and secrets are stripped before opening
the editor and preserved automatically on save. On syntax or validation error,
prints the exact line number and keeps the previous TV config untouched.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import tempfile
from pathlib import Path

SECRET_KEY_RE = re.compile(
    r"(token|secret|password|passphrase|apikey|api_key|webhookkey|webhook_key|pairing|auth|privatekey|private_key|senderkey|sender_key|bearer|cookie)",
    re.IGNORECASE,
)


def is_secret_key(key: str) -> bool:
    return bool(SECRET_KEY_RE.search(key or ""))


def split_secrets(obj: dict) -> tuple[dict, dict]:
    """Recursively separate secret keys from editable settings."""
    editable: dict = {}
    hidden: dict = {}
    for k, v in obj.items():
        if is_secret_key(k):
            hidden[k] = v
        elif isinstance(v, dict):
            ed_sub, hid_sub = split_secrets(v)
            editable[k] = ed_sub
            if hid_sub:
                hidden[k] = hid_sub
        else:
            editable[k] = v
    return editable, hidden


def merge_secrets(edited: dict, hidden: dict) -> dict:
    """Re-attach preserved secret keys onto the validated edited config."""
    out = dict(edited)
    for k, v in hidden.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = merge_secrets(out[k], v)
        else:
            out[k] = v
    return out


class ConfigValidationError(ValueError):
    def __init__(self, message: str, line: int | None = None, col: int | None = None):
        super().__init__(message)
        self.line = line
        self.col = col

    def format_error(self) -> str:
        if self.line is not None:
            pos = f"line {self.line}" + (f", col {self.col}" if self.col is not None else "")
            return f"{pos}: {self}"
        return str(self)


def _find_key_line(text: str, key: str) -> int | None:
    needle = f'"{key}"'
    for idx, ln in enumerate(text.splitlines(), start=1):
        if needle in ln:
            return idx
    return None


def validate_config_text(text: str) -> dict:
    """Parse and validate edited config JSON, reporting line numbers on error."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise ConfigValidationError(e.msg, line=e.lineno, col=e.colno) from e
    if not isinstance(data, dict):
        raise ConfigValidationError("root config must be a JSON object ({...})", line=1, col=1)
    # Lightweight sanity checks for common fields
    for k in ("theme", "lang", "wallpaper"):
        if k in data and data[k] is not None and not isinstance(data[k], str):
            raise ConfigValidationError(f"'{k}' must be a string", line=_find_key_line(text, k))
    for k in ("offlineMode", "lightMode", "bootAnimation", "blurPanels", "agentNotice"):
        if k in data and not isinstance(data[k], bool):
            raise ConfigValidationError(f"'{k}' must be a boolean (true/false)", line=_find_key_line(text, k))
    return data


def default_editor() -> str:
    return os.environ.get("VISUAL") or os.environ.get("EDITOR") or "nano"


def edit_tv_config(client, editor_fn=None) -> dict:
    """Fetch TV config, strip secrets, open in $EDITOR, validate, merge secrets back, and push."""
    raw = client.request("GET", "/v1/config").get("config", {})
    if not isinstance(raw, dict):
        raise ConfigValidationError("TV returned an invalid config payload")
    editable, hidden = split_secrets(raw)
    original_text = json.dumps(editable, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    fd, tmp_name = tempfile.mkstemp(prefix="omarchytv-config-", suffix=".json")
    tmp_path = Path(tmp_name)
    try:
        os.chmod(tmp_path, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(original_text)
        if editor_fn is not None:
            editor_fn(tmp_path)
        else:
            cmd = shlex.split(default_editor()) + [str(tmp_path)]
            r = subprocess.run(cmd)
            if r.returncode != 0:
                raise ConfigValidationError(f"editor exited with status {r.returncode}; keeping previous config")
        new_text = tmp_path.read_text(encoding="utf-8")
        if new_text == original_text:
            return {"ok": True, "changed": False}
        validated = validate_config_text(new_text)
        # Never allow secrets injected/overwritten accidentally to drop preserved ones
        merged = merge_secrets(validated, hidden)
        client.request("PUT", "/v1/config", {"config": merged})
        return {"ok": True, "changed": True, "preserved_secrets": len(hidden)}
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
