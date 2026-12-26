"""Opt-in local / LAN / Tailscale open-model client for omarchy-link.

Inspired by Omarchy 4.6.0 local and tailnet open-model support (basecamp/omarchy, MIT).
Off by default ("localModelUrl": None). Refuses non-local/non-private hosts so TV prompts
cannot accidentally be sent to public third-party endpoints. Zero external dependencies.
"""

from __future__ import annotations

import ipaddress
import json
import urllib.parse
import urllib.request

TAILSCALE_CGNAT = ipaddress.ip_network("100.64.0.0/10")


def is_allowed_local_url(url: str) -> bool:
    """Allow only http(s) endpoints on loopback, RFC1918 LAN, or Tailscale CGNAT (100.64.0.0/10)."""
    if not url or not isinstance(url, str):
        return False
    p = urllib.parse.urlparse(url.strip())
    if p.scheme not in ("http", "https") or not p.hostname:
        return False
    host = p.hostname.lower().strip("[]")
    if host in ("localhost", "localhost.localdomain") or host.endswith(".local") or host.endswith(".ts.net"):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    if ip.is_loopback or ip.is_private:
        return True
    if isinstance(ip, ipaddress.IPv4Address) and ip in TAILSCALE_CGNAT:
        return True
    return False


def chat_completion(base_url: str, model: str, prompt: str, *, system: str = "", timeout: float = 15.0) -> str:
    """Call an OpenAI-compatible /v1/chat/completions endpoint on a validated local/tailnet URL."""
    if not is_allowed_local_url(base_url):
        raise ValueError(f"refusing non-local model URL: {base_url!r}")
    if not model or not isinstance(model, str):
        raise ValueError("localModelName must be set")
    endpoint = base_url.rstrip("/")
    if not endpoint.endswith("/chat/completions"):
        endpoint = endpoint + ("/chat/completions" if endpoint.endswith("/v1") else "/v1/chat/completions")
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    body = json.dumps({"model": model, "messages": messages, "stream": False}).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    choices = data.get("choices") or []
    if not choices:
        return ""
    msg = choices[0].get("message") or {}
    return str(msg.get("content") or "").strip()
