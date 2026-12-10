"""v2.24 WireGuard as a first-class way home, and the offline mode (both off by default).

WireGuard ("wireguard": true in config.json, `omarchy-link wireguard on`): when this PC has a WireGuard interface up,
a TV on a private address that is not on one of this PC's subnets is accepted (a laptop that comes home through a
tunnel to the router reaches the TV's LAN that way). The TV has its own switch and only accepts the tunnel's networks
that this PC sends it (PUT /v1/link/wireguard). Never a public address, never the tailnet range by this route.

Offline ("offline": true, `omarchy-link offline on`): omarchy-link itself reaches nothing outside the house. urllib
requests to an internet host fail before any DNS lookup, the TV assistant and the AI maker use only local models
(ollama, or an API on the LAN), and sign-in CLIs that call home (Claude Code, Codex, Gemini, Grok) are not used.
"""

from __future__ import annotations

import ipaddress
import json
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request

offline = False      # set by config.load_config()
wireguard = False    # set by config.load_config()
MAX_NETS = 4


# ------------------------------------------------------------------ house addresses
def local_host(host: str | None) -> bool:
    """A host that never leaves the house: a literal private / loopback / link-local / tailnet address, localhost,
    or a *.local name. A DNS name is never resolved to decide."""
    if not host:
        return False
    h = host.strip().lower().strip("[]")
    if h == "localhost" or h.endswith(".local"):
        return True
    try:
        ip = ipaddress.ip_address(h.split("%", 1)[0])
    except ValueError:
        return False
    if ip.version == 4:
        return ip.is_private or ip.is_loopback or ip.is_link_local or ip in ipaddress.ip_network("100.64.0.0/10")
    return ip.is_loopback or ip.is_link_local or ip in ipaddress.ip_network("fc00::/7")


def url_allowed(url: str) -> bool:
    if not offline:
        return True
    try:
        return local_host(urllib.parse.urlparse(url).hostname)
    except ValueError:
        return False


class OfflineError(urllib.error.URLError):
    def __init__(self, host: str):
        super().__init__(f"offline mode: {host} is outside the house")


class _Guard(urllib.request.BaseHandler):
    """Runs before every urllib opener's http/https handler: offline, an internet host fails here."""
    handler_order = 100

    def _check(self, req):
        if offline:
            host = urllib.parse.urlparse(req.full_url).hostname
            if not local_host(host):
                raise OfflineError(host or "?")
        return req

    http_request = _check
    https_request = _check


_installed = False


def install_guard() -> None:
    """Adds the guard to urllib's default opener (once). Online it lets everything through."""
    global _installed
    if _installed:
        return
    urllib.request.install_opener(urllib.request.build_opener(_Guard()))
    _installed = True


def guard_handler() -> urllib.request.BaseHandler:
    """For code that builds its own opener."""
    return _Guard()


# ------------------------------------------------------------------ WireGuard
def parse_net(text: str):
    """A private network the TV will accept: RFC 1918 IPv4 /16-/32 or ULA IPv6 /48-/128, not the tailnet. Or None."""
    try:
        n = ipaddress.ip_network(str(text).strip(), strict=False)
    except ValueError:
        return None
    if "/" not in str(text):
        return None
    if n.version == 4:
        private = any(n.subnet_of(ipaddress.ip_network(r)) for r in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
        return n if private and n.prefixlen >= 16 else None
    if not n.subnet_of(ipaddress.ip_network("fc00::/7")) or n.prefixlen < 48:
        return None
    if n.subnet_of(ipaddress.ip_network("fd7a:115c:a1e0::/48")):
        return None
    return n


def wg_interfaces(run=subprocess.run) -> list[dict]:
    """[{name, nets: [network]}] of this PC's WireGuard interfaces that are up (from `ip -j -d addr`)."""
    if not shutil.which("ip"):
        return []
    try:
        out = run(["ip", "-j", "-d", "addr"], capture_output=True, text=True, timeout=3).stdout
        data = json.loads(out or "[]")
    except (OSError, ValueError, subprocess.SubprocessError):
        return []
    found = []
    for iface in data if isinstance(data, list) else []:
        kind = ((iface.get("linkinfo") or {}).get("info_kind") or "")
        if kind != "wireguard" and not str(iface.get("ifname", "")).startswith("wg"):
            continue
        if "UP" not in (iface.get("flags") or []) and iface.get("operstate") not in ("UP", "UNKNOWN"):
            continue
        nets = []
        for a in iface.get("addr_info", []):
            try:
                n = ipaddress.ip_interface(f"{a['local']}/{a['prefixlen']}").network
            except (KeyError, ValueError):
                continue
            if parse_net(str(n)) is not None:
                nets.append(n)
        found.append({"name": iface.get("ifname", "wg"), "nets": nets})
    return found


def wireguard_up(run=subprocess.run) -> bool:
    return bool(wg_interfaces(run))


def tunnel_ok(host: str, run=subprocess.run) -> bool:
    """With the switch on and a tunnel up, a private TV address off this PC's subnets is reachable through it."""
    if not wireguard:
        return False
    try:
        ip = ipaddress.ip_address(host.split("%", 1)[0])
    except ValueError:
        return False
    if ip in ipaddress.ip_network("100.64.0.0/10"):
        return False
    lan = ip.is_private and not ip.is_loopback if ip.version == 4 else ip in ipaddress.ip_network("fc00::/7")
    return lan and wireguard_up(run)
