"""v2.26 PC keyboard -> TV text field via Link: omarchy-link tv type."""
from __future__ import annotations

import sys

MAX_LEN = 512


def prepare_text(raw: str) -> str:
    text = (raw or "").replace("\r", "").replace("\n", "")
    if not text:
        raise ValueError("nothing to type (pass text or '-' to read from stdin)")
    if len(text) > MAX_LEN:
        raise ValueError(f"text too long ({len(text)} > {MAX_LEN} chars)")
    return text


def send_text(client, raw: str, submit: bool = False, append: bool = False) -> dict:
    text = prepare_text(raw)
    return client.request("POST", "/v1/remote/text", {"text": text, "submit": bool(submit), "append": bool(append)})


def read_stdin_line() -> str:
    return sys.stdin.read().rstrip("\r\n")
