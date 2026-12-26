"""omarchy-link command line. Run `omarchy-link help`."""

from __future__ import annotations

import argparse
import json
from . import tv_open, tv_type, tv_screenshot, lock_sync, tv_term, tv_config, release_night, scenes, monitor, pc_remote, presence
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import DEFAULT_PORT, VERSION, ai, assistant, cast, client as link, config, crypto, mdns, netcheck, panes, sync, tailnet, theme
from .session import KEYS, Session

ROOT = Path(__file__).resolve().parents[2]
EXIT_NOT_PAIRED = 3


def _client(cfg) -> link.Client:
    p = config.Pairing.load()
    if not p.paired:
        print("omarchy-link: not paired; run: omarchy-link pair", file=sys.stderr)
        raise SystemExit(EXIT_NOT_PAIRED)
    return link.Client(p.tv, p.pc_id, not cfg.get("allowOtherSubnets"))


def _tty() -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty()


def hostport(host: str, port) -> str:
    """host:port, with brackets for IPv6: [fd7a:115c:a1e0::2]:47800."""
    return f"[{host}]:{port}" if ":" in str(host) else f"{host}:{port}"


def _is_ip(host: str) -> bool:
    import ipaddress
    try:
        ipaddress.ip_address(host.strip("[]").split("%", 1)[0])
        return True
    except ValueError:
        return False


def _tailnet_tvs(cfg) -> list:
    """v2.21: OmarchyTVs on this PC's tailnet (only with "tailscale": true)."""
    if cfg.get("tailscale") is not True:
        return []
    return tailnet.discover(tailnet.status(), lambda h, p: link.probe(h, p, 1.5))


def cmd_discover(a, cfg):
    devs = mdns.browse(a.timeout)
    seen = {d["address"] for d in devs}
    devs += [d for d in _tailnet_tvs(cfg) if d["address"] not in seen]
    if a.json:
        print(json.dumps(devs, indent=2))
    elif not devs:
        print("No OmarchyTV found. Open “Connect Omarchy Linux” on the TV, or pair by IP.")
    for d in devs if not a.json else []:
        print(f"{d['name']}\t{hostport(d['address'], d['port'])}\t{'pairing open' if d['txt'].get('pair') == '1' else ''}"
              + ("\ttailscale" if d.get("via") == "tailscale" else ""))
    return 0 if devs else 1


def _host_port(text: str) -> tuple[str, int]:
    """host[:port], [v6]:port, or a bare IPv6 address (v2.21: the tailnet's fd7a:115c:a1e0::/48 too)."""
    text = text.strip()
    if text.startswith("["):
        host, _, rest = text[1:].partition("]")
        return host, int(rest[1:]) if rest.startswith(":") and rest[1:].isdigit() else DEFAULT_PORT
    if text.count(":") > 1:   # a bare IPv6 address has no port
        return text, DEFAULT_PORT
    host, sep, port = text.rpartition(":")
    if sep and port.isdigit():
        return host, int(port)
    return text, DEFAULT_PORT


def cmd_pair(a, cfg):
    pairing = config.Pairing.load()
    if a.target:
        host, port = _host_port(a.target)
        if not _is_ip(host):   # v2.21: a MagicDNS / tailnet host name ("cafe" and "beef" are names too)
            ip = tailnet.resolve(host, tailnet.status()) if cfg.get("tailscale") is True else None
            if not ip:
                print(f"omarchy-link: {host} is not an IP address" + ("" if cfg.get("tailscale") is True else
                      "; for a Tailscale name run: omarchy-link tailscale on") + ".", file=sys.stderr)
                return 1
            host = ip
    else:
        devs = mdns.browse(2.5)
        if not devs:
            devs = _tailnet_tvs(cfg)
        if not devs:
            print("No TV answered on mDNS. Pass its IP: omarchy-link pair 192.168.1.50", file=sys.stderr)
            return 1
        if len(devs) > 1 and _tty() and shutil.which("gum"):
            labels = [f"{d['name']} ({d['address']})" for d in devs]
            pick = subprocess.run(["gum", "choose", *labels], stdout=subprocess.PIPE, text=True).stdout.strip()
            devs = [d for d, l in zip(devs, labels) if l == pick] or devs
        host, port = devs[0]["address"], devs[0]["port"]
    netcheck.check_host(host, not cfg.get("allowOtherSubnets"))
    info = link.probe(host, port)
    code = a.code
    if not code:
        if not _tty():
            print("omarchy-link: --code is required without a terminal", file=sys.stderr)
            return 2
        prompt = f"Code shown on {info.get('name', 'the TV')}: "
        if shutil.which("gum"):
            code = subprocess.run(["gum", "input", "--placeholder", "123 456", "--prompt", prompt],
                                  stdout=subprocess.PIPE, text=True).stdout
        else:
            code = input(prompt)
    tv = link.pair(host, port, code.replace(" ", "").strip(), pairing.pc_id, pairing.pc_name)
    tv["name"] = tv.get("name") or info.get("name")
    pairing.set_tv(tv)
    print(f"Paired with {tv['name']} ({hostport(host, port)}).")
    if cfg.get("themeSync", True):
        try:
            sync.sync_theme(link.Client(tv, pairing.pc_id, not cfg.get("allowOtherSubnets")), cfg, True, print)
        except Exception as e:  # pairing succeeded; a sync problem is only a warning
            print(f"theme sync: {e}", file=sys.stderr)
    return 0


def cmd_unpair(a, cfg):
    p = config.Pairing.load()
    if p.paired:
        try:
            link.Client(p.tv, p.pc_id, False).unpair()
        except (link.LinkError, ValueError) as e:
            print(f"TV not told ({e}); forgetting locally", file=sys.stderr)
    p.forget()
    print("Forgotten.")
    return 0


def cmd_forget_tv(a, cfg):
    """v2.22 the TV is leaving: revoke its app tokens, unpair, and undo this PC's agent setup (see decommission.py)."""
    from . import decommission, hookpack
    p = config.Pairing.load()
    steps = []
    if p.paired:
        steps.append("on the TV: revoke every app token, then unpair this PC")
    steps += decommission.plan()
    hooks_on = hookpack.installed()
    if hooks_on:
        steps.append("the Omarchy hook pack (" + ", ".join(hooks_on) + ")")
    if cfg.get("tailscale") is True:
        steps.append("Omarchy Link over Tailscale: off")
    if not steps:
        print("Nothing to forget: no pairing, no agent setup, no hooks.")
        return 0
    print("omarchy-link forget-tv will:")
    for s in steps:
        print("  - " + s)
    if a.dry_run:
        return 0
    if not a.yes:
        if not sys.stdin.isatty():
            print("Run it again with --yes to go ahead.", file=sys.stderr)
            return 2
        if input("Go ahead? [y/N] ").strip().lower() not in ("y", "yes"):
            print("Nothing changed.")
            return 1
    done = []
    if p.paired:
        try:
            c = link.Client(p.tv, p.pc_id, not cfg.get("allowOtherSubnets"))
            apps = c.request("GET", "/v1/tokens").get("apps", [])
            for x in apps:
                c.request("DELETE", "/v1/tokens/" + x["id"])
            done.append(f"TV: {len(apps)} app token(s) revoked")
            c.unpair()
            done.append("TV: this PC unpaired")
        except (link.LinkError, ValueError, OSError) as e:
            done.append(f"TV not reached ({e}): on the TV, Settings > Connect Omarchy Linux > forget this PC and "
                        "revoke the app tokens, or reset OmarchyTV (tokens live only there)")
        p.forget()
        done.append("this PC: pairing forgotten")
    done += decommission.clean_pc()
    if hooks_on:
        hookpack.remove(hookpack.EVENTS)
        done.append("Omarchy hook pack removed")
    if cfg.get("tailscale") is True:
        config.save_config({"tailscale": False})
        done.append("Omarchy Link over Tailscale: off")
    for d in done:
        print("✓ " + d)
    print("Left for you: remove the TV from your tailnet in the Tailscale admin console (login.tailscale.com/admin/machines), "
          "and delete any omarchytv skill folders you copied (~/.claude/skills, ~/.hermes/skills) if you no longer want them.")
    return 0


def waybar(state: dict) -> dict:
    if not state.get("paired"):
        return {"text": "󰔂", "tooltip": "OmarchyTV: not paired (omarchy-link pair)", "class": "unpaired", "alt": "unpaired"}
    name = (state.get("tv") or {}).get("name", "TV")
    if not state.get("connected"):
        return {"text": "󰔂", "tooltip": f"{name}: offline", "class": "offline", "alt": "offline"}
    if state.get("screensaver"):
        return {"text": "󰔂 󰒲", "tooltip": f"{name}: screensaver", "class": "screensaver", "alt": "screensaver"}
    fg = state.get("foreground") or {}
    label = fg.get("label") or ("Home" if state.get("homeVisible") else "")
    return {"text": f"󰔂 {label}".strip(), "tooltip": f"{name}: {label or 'on'}", "class": "connected", "alt": "connected"}


def cmd_status(a, cfg):
    p = config.Pairing.load()
    state = {"paired": p.paired, "connected": False, "tv": p.tv and {k: p.tv[k] for k in ("id", "name", "address", "port")}}
    if p.paired:
        try:
            st = link.Client(p.tv, p.pc_id, not cfg.get("allowOtherSubnets")).status()
            state.update(connected=True, foreground=st.get("foreground"), screensaver=st.get("screensaver"),
                         homeVisible=st.get("homeVisible"), capabilities=st.get("capabilities"))
        except (link.LinkError, ValueError) as e:
            state["error"] = str(e)
    if a.waybar:
        print(json.dumps(waybar(state), ensure_ascii=False))
    elif a.json:
        print(json.dumps(state, indent=2))
    else:
        w = waybar(state)
        print(w["tooltip"])
    return 0


def cmd_key(a, cfg):
    """A remote key to the paired Android TV, or (v2.23) to an LG / Samsung TV paired on the bridge."""
    from . import actions
    if a.key not in actions.KEYS:
        print(f"unknown key; one of: {' '.join(sorted(actions.KEYS))}", file=sys.stderr)
        return 2
    try:
        if config.Pairing.load().paired:
            if a.key not in KEYS:
                raise ValueError(f"an Android TV has no {a.key} key from the PC")
            _client(cfg).key(a.key)
        else:
            actions.target(cfg).key(a.key)
    except (ValueError, link.LinkError, OSError) as e:
        if not a.quiet:
            print(f"omarchy-link: {e}", file=sys.stderr)
        return 0 if a.quiet else 1
    return 0


def _plan_print(steps) -> None:
    from . import actions
    for i, s in enumerate(steps, 1):
        print(f"  {i}. {actions.describe(s)}")


def _run_print(t, steps) -> int:
    from . import actions
    bad = 0
    for r in actions.run(t, steps):
        print(("✓ " if r["ok"] else "✗ ") + r["step"] + ("" if r["ok"] else f": {r['error']}"))
        bad += not r["ok"]
    return 1 if bad else 0


def cmd_macro(a, cfg):
    """v2.23 one-click remote macros: list | run NAME | save NAME --steps JSON | remove NAME."""
    from . import actions
    try:
        if a.action == "list":
            ms = actions.macros()
            if a.json:
                print(json.dumps(ms, indent=2))
            for name, steps in ms.items():
                if not a.json:
                    print(f"{name}{'' if name not in actions.BUILTIN else '  (built in)'}")
                    _plan_print(steps)
            return 0
        name = " ".join(a.name).strip()
        if a.action == "run":
            hit = actions.find_macro(name)
            if not hit:
                print(f"omarchy-link: no macro called {name}", file=sys.stderr)
                return 1
            return _run_print(actions.target(cfg), hit[1])
        if a.action == "save":
            steps = actions.save_macro(name, json.loads(a.steps or "[]"))
            print(f"saved {name}")
            _plan_print(steps)
            return 0
        if a.action == "remove":
            print("removed" if actions.remove_macro(name) else "no such macro of yours (built-in ones stay)")
            return 0
    except (ValueError, link.LinkError, OSError) as e:
        print(f"omarchy-link: {e}", file=sys.stderr)
        return 1
    return 2


def cmd_do(a, cfg):
    """v2.23 "Tell the TV": plain words (or, with --ai, the PC's AI) turned into remote steps, shown, then run."""
    from . import actions
    text = " ".join(a.text).strip()
    try:
        steps = [] if a.ai else actions.plan_from_words(text)
        if not steps:
            from . import assistant
            t = actions.target(cfg)
            steps = actions.plan_with_ai(lambda system, user: assistant.Assistant().ask(user, system=system)["text"], text, t.apps())
        if not steps:
            print("omarchy-link: nothing to do on the TV for that", file=sys.stderr)
            return 1
        print("Plan:")
        _plan_print(steps)
        if a.dry_run:
            return 0
        if not a.yes:
            if not _tty():
                print("omarchy-link: add --yes to run it (or --dry-run to only see it)", file=sys.stderr)
                return 2
            if input("Run it? [y/N] ").strip().lower() not in ("y", "yes", "s", "si", "sì"):
                return 1
        return _run_print(actions.target(cfg), steps)
    except (ValueError, link.LinkError, OSError) as e:
        print(f"omarchy-link: {e}", file=sys.stderr)
        return 1


def cmd_briefing(a, cfg):
    """Prepare a morning briefing on the PC and push it to the TV's v2.22 Studio (/v1/briefing)."""
    from . import briefing, stats
    raw = []
    if a.wake:
        raw.extend(["--wake", a.wake])
    if a.title:
        raw.extend(["--title", a.title])
    for n in (a.note or []):
        raw.extend(["--note", n])
    if a.ai:
        raw.append("--ai")
    if a.show:
        raw.append("--show")
    if a.dry_run:
        raw.append("--dry-run")
    def _ai(prompt):
        return assistant.ask(prompt, cfg)[0]
    return briefing.cmd_briefing(raw, client_fn=lambda: _client(cfg), stats_fn=lambda: stats.collect(cfg), ai_fn=_ai)


def cmd_doctor(a, cfg):
    """Read-only diagnostics; exit 1 when something needs attention."""
    from . import doctor
    lines, ok = doctor.report()
    for line in lines:
        print(line)
    return 0 if ok else 1


def cmd_tv_keys(a, cfg):
    """v2.23 SUPER+ALT+T: the keyboard as the TV remote (a Hyprland submap)."""
    from . import hyprkeys
    if a.action == "show":
        print(hyprkeys.render(os.environ.get("OMARCHY_LINK_BIN") or str(ROOT / "bin" / "omarchy-link")), end="")
        return 0
    done = hyprkeys.remove() if a.action == "remove" else hyprkeys.install(
        os.environ.get("OMARCHY_LINK_BIN") or str(ROOT / "bin" / "omarchy-link"), apply=a.apply)
    for line in done:
        print(line)
    return 0


def codex_text(text: str) -> str:
    """Codex's notify hook passes a JSON event as the last argument: keep its last assistant message."""
    t = text.strip()
    if not t.startswith("{"):
        return text
    try:
        ev = json.loads(t)
    except ValueError:
        return text
    if not isinstance(ev, dict):
        return text
    msg = ev.get("last-assistant-message") or ev.get("message") or ""
    kind = str(ev.get("type", "")).replace("-", " ")
    return str(msg or kind or text)


def cmd_watch(a, cfg):
    """v2.21 run a command, then tell the TV how it went: omarchy-link watch -- make build."""
    import subprocess as sp
    import time as _t
    argv = list(a.argv)
    if argv[:1] == ["--"]:
        argv = argv[1:]
    if not argv:
        print("omarchy-link watch [--speak] [--only-fail] -- COMMAND …", file=sys.stderr)
        return 2
    t0 = _t.monotonic()
    last = ""
    try:
        p = sp.Popen(argv, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, errors="replace")
    except OSError as e:
        print(f"omarchy-link watch: {e}", file=sys.stderr)
        return 127
    for line in p.stdout:
        sys.stdout.write(line)
        if line.strip():
            last = line.strip()
    rc = p.wait()
    if rc == 0 and getattr(a, "only_fail", False):
        return 0  # v2.22: --only-fail keeps green runs off the TV
    secs = int(_t.monotonic() - t0)
    took = f"{secs // 60}m{secs % 60:02d}s" if secs >= 60 else f"{secs}s"
    name = " ".join(argv)[:50]
    title = ("✓ " if rc == 0 else f"✗ exit {rc} · ") + name
    ns = argparse.Namespace(text=[f"{took} · {last}"[:200] if last else took], source=a.source or "watch",
                            title=title, level="info" if rc == 0 else "alert", speak=a.speak, quiet=True, hint=True)
    cmd_notify(ns, cfg)
    return rc


def cmd_notify(a, cfg):
    """v2.21: a short message on the TV over whatever is playing, for agent hooks and scripts.

    Exit 0 shown, 4 when agent alerts are off on the TV, 3 not paired. Text from the argument or stdin; one line,
    200 characters. Never fails a hook loudly: --quiet prints nothing and always exits 0.
    """
    text = " ".join(a.text) if a.text else ("" if sys.stdin.isatty() else sys.stdin.read(4096))
    text = " ".join(codex_text(text).split())[:200]
    if not text:
        print("omarchy-link notify: nothing to say", file=sys.stderr)
        return 0 if a.quiet else 2
    p = config.Pairing.load()
    if not p.paired:
        return 0 if a.quiet else EXIT_NOT_PAIRED
    try:
        r = link.Client(p.tv, p.pc_id, not cfg.get("allowOtherSubnets")).request(
            "POST", "/v1/notify", {"text": text, "title": (a.title or "")[:60], "level": a.level, "speak": bool(a.speak),
                                   "from": (a.source or "PC")[:40]}, timeout=4)
        if r.get("deferred") and not a.quiet:
            print("held: shown when the TV is back on Home (use --level warn to show it now)", file=sys.stderr)
        if r.get("filtered") and not a.quiet:   # v2.22: below the level picked on the TV with the remote
            print("filtered: the TV shows only higher levels (Settings > Grok Bot & AI > Which agent messages show)",
                  file=sys.stderr)
        return 0
    except (link.LinkError, OSError, ValueError) as e:
        off = _alerts_off(e)
        far = getattr(e, "code", "") in NOT_REACHABLE
        if a.quiet:
            if getattr(a, "hint", False) and (off or far):   # watch: the command's result wins; say why the TV is silent
                why = "turn on agent alerts (Settings > Grok Bot & AI > AI agent alerts while you watch)." if off else NOT_REACHABLE_HINT
                print("omarchy-link watch: the TV did not show it: " + why, file=sys.stderr)
            return 0
        if far:
            print(NOT_REACHABLE_HINT, file=sys.stderr)
            return 1
        if off:
            print("The TV does not show notifications: turn on agent alerts (Settings > Grok Bot & AI > AI agent alerts while you watch).", file=sys.stderr)
            return 4
        print(f"omarchy-link notify: {e}", file=sys.stderr)
        return 1


NOT_REACHABLE = ("not_lan", "not_tailnet")
NOT_REACHABLE_HINT = ("The TV refused this address (not on its LAN). Over Tailscale, turn on the TV's switch "
                      "(Settings > Connect Omarchy Linux > Allow Tailscale (tailnet)) and run omarchy-link tailscale on.")


def _alerts_off(e) -> bool:
    """403 because agent alerts are off; a 403 not_lan / not_tailnet is the address, not the setting."""
    code = getattr(e, "code", "")
    return code == "notify_off" or (getattr(e, "status", 0) == 403 and code not in NOT_REACHABLE)


def _call(cfg, method, path, payload=None, timeout=8.0):
    return _client(cfg).request(method, path, payload, timeout=timeout)


def cmd_token(a, cfg):
    """v2.21 app tokens for dashboards and agents: add NAME --scope read|notify|control, list, revoke ID."""
    if a.action == "add":
        if not a.name:
            print("omarchy-link token add NAME [--scope read|notify|control]", file=sys.stderr)
            return 2
        body = {"name": " ".join(a.name), "scope": a.scope}
        if a.max_level:
            body["maxLevel"] = a.max_level   # v2.22: higher levels from this app are lowered on the TV
        if a.min_level:
            body["minLevel"] = a.min_level   # v2.22: this app's own floor; lower levels are dropped on the TV
        if a.expire_days is not None:
            body["expireDays"] = a.expire_days   # v2.22: days without use before the TV drops it (0 = never)
        r = _call(cfg, "POST", "/v1/tokens", body)
        if a.json:
            print(json.dumps(r, indent=2))
        else:
            cap = f", at most {r['maxLevel']}" if r.get("maxLevel", "alert") != "alert" else ""
            cap += f", at least {r['minLevel']}" if r.get("minLevel", "info") != "info" else ""
            ed = r.get("expireDays")
            exp = "" if ed is None else (", never expires" if ed == 0 else f", expires after {ed} days unused")
            print(f"{r['name']} ({r['scope']}{cap}{exp}), id {r['id']}")
            print(r["token"])
            print("Shown once: keep it in your app's settings. Revoke: omarchy-link token revoke " + r["id"], file=sys.stderr)
            if a.remote:
                print(remote_setup(cfg, r["token"]))
        return 0
    if a.action in ("level", "floor"):   # v2.22: token level ID MAX (ceiling) | token floor ID MIN
        if len(a.name) != 2 or a.name[1] not in ("info", "warn", "alert"):
            print(f"omarchy-link token {a.action} ID info|warn|alert", file=sys.stderr)
            return 2
        key = "maxLevel" if a.action == "level" else "minLevel"
        try:
            _call(cfg, "PUT", "/v1/tokens/" + a.name[0], {key: a.name[1]})
        except link.LinkError as e:
            print(f"omarchy-link token {a.action}: {e}", file=sys.stderr)
            return 1
        print(f"{a.name[0]}: " + (f"at most {a.name[1]}" if a.action == "level" else f"at least {a.name[1]}"))
        return 0
    if a.action == "revoke":
        if not a.name:
            print("omarchy-link token revoke ID", file=sys.stderr)
            return 2
        _call(cfg, "DELETE", "/v1/tokens/" + a.name[0])
        print("revoked")
        return 0
    r = _call(cfg, "GET", "/v1/tokens")
    if a.json:
        print(json.dumps(r, indent=2))
        return 0
    if not r.get("apps"):
        print("No app tokens. Add one: omarchy-link token add \"My dashboard\" --scope read")
    for x in r.get("apps", []):
        lvl, low = x.get("maxLevel", "alert"), x.get("minLevel", "info")
        notes = ([f"at least {low}"] if low != "info" else []) + ([f"at most {lvl}"] if lvl != "alert" else [])
        print(f"{x['id']}\t{x['scope']:<8}\t{x['name']}" + (f"\t({', '.join(notes)})" if notes else ""))
    return 0


def home_motion(h: dict) -> str:
    """How the Home wallpaper moves, from the TV's diagnostics (2.21: "intro" none | full | light | skip)."""
    plan = h.get("intro") or ("light" if h.get("lightLoop") else "full")
    if plan == "none":
        return "still image (no animation for this wallpaper)"
    if plan == "skip":
        return "still image (weak TV, no light copy of this animation)"
    if h.get("loopStutter"):
        return "still image (the loop stopped: the TV could not keep up)"
    copy = " (light 540p copy)" if plan == "light" else ""
    return ("looping" if h.get("loop") else "plays once, then the still") + copy


def remote_setup(cfg, token: str) -> str:
    """v2.21 "TV anywhere": what a machine elsewhere on the tailnet needs to reach this TV with an app token."""
    try:
        d = _call(cfg, "GET", "/v1/diagnostics")
    except Exception:
        d = {}
    ts = (d.get("network") or {}).get("tailnet")
    on = (d.get("settings") or {}).get("tailscale")
    host = (f"[{ts}]" if ts and ":" in ts else ts) or "<the TV's 100.x address>"
    base = f"http://{host}:47800"
    lines = ["", "From another machine on your tailnet:"]
    if not on:
        lines.append("  first turn on the TV's switch: Settings > Connect Omarchy Linux > Allow Tailscale (tailnet)")
    lines += [
        f"  curl -s -X POST {base}/v1/notify -H 'Authorization: Bearer {token}' -d '{{\"text\":\"build done\"}}'",
        f"  claude mcp add --transport http omarchytv {base}/v1/mcp --header 'Authorization: Bearer {token}'",
        "  Hermes (~/.hermes/config.yaml):",
        "    mcp_servers:",
        "      omarchytv:",
        f"        url: \"{base}/v1/mcp\"",
        f"        headers: {{Authorization: \"Bearer {token}\"}}",
        "        timeout: 130",
        "  Limit who can reach port 47800: omarchy-link tailscale acl",
    ]
    return "\n".join(lines)


def cmd_ask(a, cfg):
    """v2.21 ask the person at the TV; prints the answer. Exit 0 answered, 5 no answer in time, 4 alerts off."""
    q = " ".join(a.question).strip()
    if not q:
        print("omarchy-link ask \"Deploy now?\" [--choice Yes --choice No] [--timeout 120]", file=sys.stderr)
        return 2
    try:
        body = {"question": q, "choices": a.choice or [], "timeout": a.timeout, "from": (a.source or "PC")[:40]}
        if getattr(a, "speak", False):
            body["speak"] = True   # v2.22: the TV reads the question aloud first
        if getattr(a, "detail", None):
            body["detail"] = a.detail[:2000]   # v2.22: full text under the question, scrollable
        r = _call(cfg, "POST", "/v1/ask", body)
    except link.LinkError as e:
        if getattr(e, "code", "") in NOT_REACHABLE:
            print(NOT_REACHABLE_HINT, file=sys.stderr)
            return 1
        if _alerts_off(e):
            print("The TV does not take questions: turn on agent alerts (Settings > Grok Bot & AI > AI agent alerts while you watch).", file=sys.stderr)
            return 4
        raise
    import time as _t
    end = _t.time() + a.timeout + 5
    while _t.time() < end:
        s = _call(cfg, "GET", f"/v1/ask/{r['id']}?wait=25", timeout=35)
        if s.get("state") == "answered":
            print(s["answer"])
            return 0
        if s.get("state") == "expired":
            break
    print("no answer", file=sys.stderr)
    return 5


def cmd_page(a, cfg):
    """v2.21 open a page of the LAN / tailnet full screen on the TV, or --close it."""
    if a.close:
        r = _call(cfg, "DELETE", "/v1/page")
        print("closed" if r.get("closed") else "no page was open")
        return 0
    if not a.url:
        print("omarchy-link page http://192.168.1.20:8080/ [up to 3 more, tiled]  (or --close)", file=sys.stderr)
        return 2
    _call(cfg, "POST", "/v1/page", {"urls": a.url[:4]} if len(a.url) > 1 else {"url": a.url[0]})
    return 0


def cmd_radio(a, cfg):
    """v2.21 Radiomarchy on the TV: now | play | pause | next | previous | stop."""
    if a.action == "now":
        r = _call(cfg, "GET", "/v1/radio")
    else:
        r = _call(cfg, "POST", "/v1/radio", {"action": a.action})
    if r.get("title"):
        print(("▶ " if r.get("playing") else "❚❚ ") + f"{r['title']} · {r.get('artist') or ''}".rstrip(" ·"))
    else:
        print("nothing playing")
    return 0


def cmd_open(a, cfg):
    """v2.21 open a part of OmarchyTV on the TV."""
    _call(cfg, "POST", "/v1/open", {"target": a.target})
    return 0


def cmd_mcp(a, cfg):
    """v2.21 the TV's MCP on stdio for desktop agents (claude mcp add omarchytv -- omarchy-link mcp)."""
    from . import mcp_bridge
    return mcp_bridge.serve(lambda: _client(cfg), a.scope)


def cmd_pages(a, cfg):
    """v2.21 agent pages as Home tiles: list | add ID NAME URL [--icon X] [--badge N] | badge ID N | show ID | remove ID."""
    from urllib.parse import quote
    args = a.args
    if a.action == "list":
        r = _call(cfg, "GET", "/v1/pages")
        for pg in r.get("pages", []):
            badge = f" ({pg['badge']})" if pg.get("badge") else ""
            print(f"{pg['id']}\t{pg['name']}{badge}\t{pg['url']}\t{pg.get('by', '')}")
        if not r.get("pages"):
            print("No pages on the TV's Home. Add one: omarchy-link pages add dash \"My dashboard\" http://192.168.1.20:8080/")
        return 0
    if a.action == "add" and len(args) >= 3:
        _call(cfg, "PUT", "/v1/pages/" + quote(args[0]), {"name": args[1], "url": args[2], "icon": a.icon or "", "badge": a.badge})
        return 0
    if a.action == "badge" and len(args) >= 2 and args[1].isdigit():
        _call(cfg, "POST", "/v1/pages/" + quote(args[0]) + "/badge", {"badge": int(args[1])})
        return 0
    if a.action in ("show", "remove") and args:
        _call(cfg, "POST" if a.action == "show" else "DELETE", "/v1/pages/" + quote(args[0]) + ("/show" if a.action == "show" else ""))
        return 0
    print("omarchy-link pages [list] | add ID NAME URL [--icon X] [--badge N] | badge ID N | show ID | remove ID", file=sys.stderr)
    return 2



def cmd_scenes(a, cfg):
    """v2.26 scenes as text files in ~/.config/omarchy-tv/scenes (opt-in, off by default)."""
    action = a.action or "status"
    if action == "on":
        config.save_config({"scenes": scenes.set_enabled(cfg, True)["scenes"]})
        print("scenes: on")
        return 0
    if action == "off":
        config.save_config({"scenes": scenes.set_enabled(cfg, False)["scenes"]})
        print("scenes: off")
        return 0
    if action == "list":
        names = scenes.list_scenes()
        if a.json:
            print(json.dumps({"enabled": scenes.is_enabled(cfg), "scenes": names, "dir": str(scenes.scenes_dir())}))
        else:
            print("\n".join(names) if names else f"no scenes in {scenes.scenes_dir()}")
        return 0
    if action == "run":
        if not a.name:
            print("omarchy-link scenes run NAME [--dry-run]", file=sys.stderr)
            return 2
        try:
            res = scenes.run_scene(a.name, cfg, _client_or_none(cfg), dry_run=a.dry_run)
        except scenes.SceneError as e:
            print(f"omarchy-link scenes: {e}", file=sys.stderr)
            return 2
        if a.json:
            print(json.dumps(res))
        elif res.get("skipped"):
            print("scenes: off (off by default; turn on with: omarchy-link scenes on)")
        else:
            print(f"scene {a.name}: " + (", ".join(res["done"]) or "nothing done")
                  + ("; failed: " + "; ".join(res["failed"]) if res["failed"] else ""))
        return 0 if res.get("ok") or res.get("skipped") else 1
    st = {"enabled": scenes.is_enabled(cfg), "dir": str(scenes.scenes_dir()), "scenes": scenes.list_scenes()}
    print(json.dumps(st) if a.json else f"scenes: {'on' if st['enabled'] else 'off'} (off by default), "
          f"{len(st['scenes'])} scene(s) in {st['dir']}")
    return 0


def cmd_monitor(a, cfg):
    """v2.26 monitoring wall widget packs: Prometheus, HTTP checks, Zabbix (opt-in, off by default)."""
    action = a.action or "status"
    if action == "on":
        config.save_config({"monitor": monitor.set_enabled(cfg, True)["monitor"]})
        print("monitor: on (install the packs with: omarchy-link monitor install)")
        return 0
    if action == "off":
        config.save_config({"monitor": monitor.set_enabled(cfg, False)["monitor"]})
        print("monitor: off")
        return 0
    if action == "install":
        res = monitor.install(cfg)
        if res.get("skipped"):
            print("monitor: off (off by default; turn on with: omarchy-link monitor on)")
            return 1
        print("monitor: installed " + ", ".join(res["installed"]) + "; put one on the TV with: omarchy-link widgets add PACK")
        return 0
    if action == "remove":
        print("monitor: removed " + (", ".join(monitor.remove(cfg)["removed"]) or "nothing"))
        return 0
    st = {"enabled": monitor.is_enabled(cfg), "packs": monitor.status()}
    if a.json:
        print(json.dumps(st))
    else:
        print(f"monitor: {'on' if st['enabled'] else 'off'} (off by default); " +
              ", ".join(f"{k} {'installed' if v else 'not installed'}" for k, v in st["packs"].items()))
    return 0


def cmd_pc_remote(a, cfg):
    """v2.26 TV remote controls the PC (mpv IPC, Hyprland dispatch), opt-in with an allowlist."""
    action = a.action or "status"
    if action in ("on", "off"):
        config.save_config({"pc_remote": pc_remote.set_enabled(cfg, action == "on")["pc_remote"]})
        print(f"pc-remote: {action}")
        return 0
    st = {"enabled": pc_remote.is_enabled(cfg), "allow": sorted(pc_remote.allowlist(cfg)),
          "mpvSocket": pc_remote.mpv_socket(cfg) or None}
    if a.json:
        print(json.dumps(st))
    else:
        print(f"pc-remote: {'on' if st['enabled'] else 'off'} (off by default); allow: {', '.join(st['allow'])}")
        print('TV side: "pcRemote": true in omarchytv.json, then Up Up Down on the remote enters PC control')
    return 0


def cmd_presence(a, cfg):
    """v2.26 phone presence on the LAN (ARP / ping), runs scenes on arrive / leave. Opt-in, off by default."""
    action = a.action or "status"
    if action in ("on", "off"):
        config.save_config({"presence": presence.set_enabled(cfg, action == "on")["presence"]})
        print(f"presence: {action}")
        return 0
    if action == "check":
        res = presence.check(cfg, _client_or_none(cfg))
        print(json.dumps(res) if a.json else ("presence: off (off by default)" if res.get("skipped") else
                                             f"presence: phone {'home' if res['present'] else 'away'}"
                                             + (f", {res['event']}" if res.get("event") else "")))
        return 0
    if action == "watch":
        if not presence.is_enabled(cfg):
            print("presence: off (off by default; turn on with: omarchy-link presence on)")
            return 1
        presence.watch(cfg, _client_or_none(cfg))
        return 0
    pc = cfg.get("presence") if isinstance(cfg.get("presence"), dict) else {}
    st = {"enabled": presence.is_enabled(cfg), "phone": pc.get("phone", ""), "arrive": pc.get("arrive", ""),
          "leave": pc.get("leave", "")}
    print(json.dumps(st) if a.json else f"presence: {'on' if st['enabled'] else 'off'} (off by default)")
    return 0

def cmd_tv(a, cfg):
    """v2.21 tv logs | tv diagnostics: what a bug report needs (no tokens, no keys)."""
    if a.what == "release":
        sub = (a.file or "status").lower()
        if sub == "on":
            config.save(release_night.set_enabled(cfg, True))
            print("release night: on (checks basecamp/omarchy releases politely when online)")
            return 0
        if sub == "off":
            config.save(release_night.set_enabled(cfg, False))
            print("release night: off")
            return 0
        if sub == "check":
            res = release_night.check_release(_client(cfg) if config.Pairing.load().paired else None, cfg, force=True)
            if a.json:
                print(json.dumps(res))
            elif res.get("skipped"):
                print(f"release night: skipped ({res['skipped']})")
            elif res.get("new_release"):
                print(f"New Omarchy release {res['tag']}!\n{res['notes']}\nRun 'omarchy-link tv release update' or 'omarchy-update' when ready.")
            else:
                print(f"Omarchy {res.get('tag', '?')} (already seen)")
            return 0
        if sub == "update":
            ans = input("Run 'omarchy-update' now? [y/N] ").strip().lower()
            if ans not in ("y", "yes"):
                print("cancelled (no automatic updates)")
                return 0
            res = release_night.run_update(_client(cfg) if config.Pairing.load().paired else None, confirm=True)
            print(json.dumps(res) if a.json else f"update: {res['tv_state']} (exit {res['returncode']})")
            return 0 if res.get("ok") else 1
        st = {"enabled": release_night.is_enabled(cfg), "offline": release_night.is_offline(cfg)}
        print(json.dumps(st) if a.json else f"release night: {'on' if st['enabled'] else 'off'} (offline={'on' if st['offline'] else 'off'})")
        return 0
    if a.what == "config":
        sub = (a.file or "edit").lower()
        if sub != "edit":
            print("omarchy-link tv config edit", file=sys.stderr)
            return 2
        try:
            res = tv_config.edit_tv_config(_client(cfg))
            if a.json:
                print(json.dumps(res))
            elif res.get("changed"):
                print("TV config validated and reloaded live (pairing tokens and keys preserved)")
            else:
                print("no changes")
            return 0
        except tv_config.ConfigValidationError as e:
            print(f"omarchy-link tv config edit: {e.format_error()} (previous config kept)", file=sys.stderr)
            return 2
    if a.what == "term":
        parts = ([a.file] if a.file is not None else []) + list(getattr(a, "extra", None) or [])
        if parts == ["--bar"]:
            print(json.dumps(tv_term.waybar_status()))
            return 0
        if parts and parts[0] == "--":
            parts = parts[1:]
        try:
            p = config.Pairing.load()
            tv_name = (p.tv or {}).get("name", "TV") if p.paired else "TV"
            return tv_term.run_mirrored(_client(cfg), parts, tv_name=tv_name)
        except ValueError as e:
            print(f"omarchy-link tv term: {e}", file=sys.stderr)
            return 2
    if a.what == "lock-sync":
        sub = (a.file or "status").lower()
        if sub == "on":
            config.save(lock_sync.set_enabled(cfg, True))
            print("lock-sync: on (TV enters screensaver when PC locks)")
            return 0
        if sub == "off":
            config.save(lock_sync.set_enabled(cfg, False))
            print("lock-sync: off")
            return 0
        if sub == "snippet":
            print(lock_sync.hypridle_snippet())
            return 0
        if sub == "lock":
            res = lock_sync.on_lock(_client(cfg), cfg)
            print(json.dumps(res) if a.json else f"lock-sync: {res.get('action') or res.get('skipped')}")
            return 0
        if sub == "unlock":
            res = lock_sync.on_unlock(_client(cfg), cfg)
            print(json.dumps(res) if a.json else f"lock-sync: {res.get('restored') or res.get('skipped')}")
            return 0
        st = {"enabled": lock_sync.is_enabled(cfg)}
        print(json.dumps(st) if a.json else f"lock-sync: {'on' if st['enabled'] else 'off'} (off by default)")
        return 0
    if a.what == "screenshot":
        parts = ([a.file] if a.file is not None else []) + list(getattr(a, "extra", None) or [])
        region = "--region" in parts or "-r" in parts
        files = [x for x in parts if not x.startswith("-")]
        try:
            res = tv_screenshot.send_screenshot(_client(cfg), region=region, file_path=files[0] if files else None)
            if a.json:
                print(json.dumps(res))
            else:
                print(f"screenshot sent to TV ({res['bytes']} bytes)")
            return 0
        except tv_screenshot.ScreenshotError as e:
            print(f"omarchy-link tv screenshot: {e}", file=sys.stderr)
            return 2
    if a.what == "type":
        parts = ([a.file] if a.file is not None else []) + list(getattr(a, "extra", None) or [])
        submit = "--submit" in parts or "--enter" in parts
        append = "--append" in parts
        words = [p for p in parts if p not in ("--submit", "--enter", "--append")]
        raw = tv_type.read_stdin_line() if words == ["-"] else " ".join(words)
        try:
            res = tv_type.send_text(_client(cfg), raw, submit=submit, append=append)
            if a.json:
                print(json.dumps(res))
            else:
                print(f"typed into TV field ({res.get('via', 'ok')})")
            return 0
        except ValueError as e:
            print(f"omarchy-link tv type: {e}", file=sys.stderr)
            return 2
    if a.what == "open":
        try:
            url_arg = a.file or (a.extra[0] if getattr(a, "extra", None) else None)
            res = tv_open.open_on_tv(_client(cfg), url_arg)
            if a.json:
                print(json.dumps(res))
            else:
                print(f"opened on TV ({res['kind']}): {res['url']}")
            return 0
        except tv_open.OpenUrlError as e:
            print(f"omarchy-link tv open: {e}", file=sys.stderr)
            return 2
    if a.what == "backup":   # v2.21: the TV's omarchytv.json (settings, layout, themes chosen; no secrets)
        c = _call(cfg, "GET", "/v1/config").get("config", {})
        text = json.dumps(c, indent=2, ensure_ascii=False)
        if a.file:
            Path(a.file).write_text(text + "\n", encoding="utf-8")
            print(f"saved {a.file}")
        else:
            print(text)
        return 0
    if a.what == "restore":
        if not a.file:
            print("omarchy-link tv restore FILE", file=sys.stderr)
            return 2
        data = json.loads(Path(a.file).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            print("not an omarchytv.json backup", file=sys.stderr)
            return 2
        _call(cfg, "PUT", "/v1/config", {"config": data})
        print("restored (this TV's pairings and panes were kept)")
        return 0
    if a.what == "keepalive":   # v2.21: Link after boot (auto: only on TVs above 2.5 GB of RAM)
        if a.file:
            if a.file not in ("auto", "on", "off"):
                print("omarchy-link tv keepalive [auto|on|off]", file=sys.stderr)
                return 2
            _call(cfg, "PUT", "/v1/link/keepalive", {"mode": a.file})
        d = _call(cfg, "GET", "/v1/diagnostics")
        s, dev = d.get("settings", {}), d.get("device", {})
        if a.json:
            print(json.dumps({"keepAlive": s.get("keepAlive"), "active": s.get("keepAliveActive"), "ramMb": dev.get("ramMb")}))
            return 0
        print(f"keep Link reachable after boot: {s.get('keepAlive', '?')} -> "
              f"{'on' if s.get('keepAliveActive') else 'off'} on this TV ({dev.get('ramMb', '?')} MB RAM)")
        return 0
    if a.what == "home":   # v2.21: what the Home shows (Eyes Wide default, loop, light copy, stutter fallback)
        h = _call(cfg, "GET", "/v1/diagnostics").get("home", {})
        if a.json:
            print(json.dumps(h))
            return 0
        if not h:
            print("this TV does not report its Home (OmarchyTV before 2.21)")
            return 0
        wp = h.get("wallpaper")
        what = (f"the theme's wallpaper #{h.get('wallpaperBg', 0)}" if wp == "omarchy" else wp)
        print(f"theme {h.get('theme')} · wallpaper {what} · {home_motion(h)}")
        return 0
    d = _call(cfg, "GET", "/v1/diagnostics")
    if a.json or a.what == "diagnostics":
        print(json.dumps(d, indent=2))
        return 0
    for line in d.get("log", []):
        print(line)
    return 0


def cmd_launch(a, cfg):
    _client(cfg).launch(a.package)
    return 0


def cmd_apps(a, cfg):
    apps = _client(cfg).apps()
    if a.json:
        print(json.dumps(apps, indent=2))
    for app in apps if not a.json else []:
        print(f"{app.get('label', '')}\t{app.get('package', '')}")
    return 0


def cmd_sync(a, cfg):
    p = config.Pairing.load()
    if not p.paired:
        return 0 if a.quiet else EXIT_NOT_PAIRED
    failed = 0
    for tv in p.tvs:  # 2.13: every paired TV gets the theme
        try:
            res = sync.sync_theme(link.Client(tv, p.pc_id, not cfg.get("allowOtherSubnets")), cfg, a.force,
                                  (lambda m: None) if a.quiet else print)
            if res is None and not a.quiet:
                why = ("This PC has no Omarchy theme; the TV keeps its own." if not theme.has_theme() else
                       "Nothing to send (unchanged, or themeSync is off; use --force).")
                print(why if len(p.tvs) == 1 else f"{tv.get('name') or tv.get('address')}: {why}")
        except (link.LinkError, OSError, RuntimeError, ValueError, subprocess.SubprocessError) as e:
            failed += 1
            if not a.quiet:
                print(f"omarchy-link: {tv.get('name') or tv.get('address')}: {e}", file=sys.stderr)
    return 0 if a.quiet or not failed else 1  # a hook must never fail a theme switch


def cmd_push_widgets(a, cfg):
    if a.file:
        widgets = panes.load_widgets(Path(a.file))
        if cfg.get("pcPane", True):
            widgets["panes"] = [panes.pc_pane()] + list(widgets.get("panes", []))
        clean = panes.validate(widgets, cfg.get("actions", {}))
    else:
        clean = panes.home_widgets(cfg)
    if a.dry_run:
        print(json.dumps(clean, indent=2))
        return 0
    _client(cfg).put_widgets(clean)
    print(f"Sent {len(clean['panes'])} panes and {len(clean['shortcuts'])} shortcuts.")
    return 0


def cmd_push_ai(a, cfg):
    data = ai.payload()
    if a.dry_run:
        print(json.dumps(data, indent=2))
        return 0
    _client(cfg).put_ai(data)
    print(f"Sent {len(data['ai'])} AI credit entries.")
    return 0


def _preview(preset: str) -> str:
    try:
        data = ai.collect({"providers": [{"type": "mirror", "preset": preset}], "autoDetect": False},
                          config.AI_FILE)["ai"]
    except Exception as e:  # noqa: BLE001 - a preview must never break setup
        return f"(preview failed: {e})"
    parts = []
    for e in data[:4]:
        if e.get("status") == "error":
            parts.append(f"{e['name']}: {e.get('error', 'error')}")
        elif e.get("unit") == "%":
            parts.append(f"{e['name']} {e['used']:g}%" if e.get("used") is not None else e["name"])
        else:
            val = e.get("remaining") if e.get("remaining") is not None else e.get("used")
            parts.append(f"{e['name']} {e['unit']}{val:g}" if val is not None else e["name"])
    return "; ".join(parts) + (f" (+{len(data) - 4} more)" if len(data) > 4 else "") if parts else "(no rows yet)"


def cmd_ai_setup(a, cfg):
    """Pick which bar widget the TV mirrors; writes ai.json. Nothing is recomputed."""
    from . import widgets
    cands = widgets.candidates()
    if a.json:
        print(json.dumps({"candidates": cands, "default": widgets.default_preset()}, indent=2))
        return 0
    if not cands:
        print("No AI-usage bar widget found in ~/.config/omarchy/plugins or the Agents panel records.\n"
              "Without one, omarchy-link reads signed-in Claude Code / Codex itself (see docs/AI-CREDITS.md),\n"
              "or set a generic mirror in ai.json.")
        return 0
    default = widgets.default_preset()
    print("AI-usage widgets on this PC:")
    for i, c in enumerate(cands, 1):
        tag = "  [default]" if c["preset"] and c["preset"] == default else ""
        bar = "in bar" if c["inBar"] else "not in bar"
        print(f" {i}. {c['name']} ({c['id']}) - {bar}; {c['why']}{tag}")
        if c["preset"] and not a.list:
            print(f"    now shows: {_preview(c['preset'])}")
    if a.list:
        return 0
    if a.use:
        chosen = [x.strip() for x in a.use.split(",") if x.strip()]
    elif _tty() and not a.yes:
        ans = input(f"Mirror which? numbers, comma separated [{default or 1}]: ").strip()
        if not ans:
            chosen = [default] if default else [cands[0]["preset"]]
        else:
            chosen = []
            for tok in ans.split(","):
                tok = tok.strip()
                if tok.isdigit() and 1 <= int(tok) <= len(cands):
                    chosen.append(cands[int(tok) - 1]["preset"])
    else:
        chosen = [default] if default else []
    chosen = [c for c in chosen if c]
    from .ai.providers import mirror
    bad = [c for c in chosen if c not in mirror.PRESETS]
    if bad or not chosen:
        print(f"omarchy-link: nothing to mirror{' (unknown: ' + ', '.join(bad) + ')' if bad else ''}; "
              "generic widgets need a source in ai.json (docs/AI-CREDITS.md)", file=sys.stderr)
        return 1
    include = [x.strip() for x in a.include.split(",")] if a.include else None
    providers = [{"type": "mirror", "preset": c, **({"include": include} if include else {})} for c in chosen]
    old = config.read_json(config.AI_FILE, {})
    keep = [p for p in old.get("providers", []) if isinstance(p, dict) and p.get("type") == "manual"] if a.keep_manual else []
    new = {**{k: v for k, v in old.items() if k not in ("providers", "autoDetect")}, "autoDetect": False,
           "providers": providers + keep}
    if a.dry_run:
        print(json.dumps(new, indent=2))
        return 0
    if config.AI_FILE.exists():
        shutil.copy2(config.AI_FILE, config.AI_FILE.with_suffix(".json.bak"))
    config.write_json_private(config.AI_FILE, new)
    print(f"Wrote {config.AI_FILE}: the TV now mirrors {', '.join(chosen)}.")
    return 0


def cmd_ai_sources(a, cfg):
    """List or switch the bar widgets the TV mirrors (the TV can switch them too)."""
    from .ai import sources
    if a.action in ("enable", "disable", "only"):
        if not a.ids:
            print(f"omarchy-link: ai sources {a.action} needs at least one id", file=sys.stderr)
            return 2
        on = sources.enabled()
        if a.action == "enable":
            on += [i for i in a.ids if i not in on]
        elif a.action == "disable":
            on = [i for i in on if i not in a.ids]
        else:
            on = list(a.ids)
        try:
            on = sources.set_enabled(on)
        except sources.SourceError as e:
            print(f"omarchy-link: {e}", file=sys.stderr)
            return 1
        print(f"Mirroring: {', '.join(on) or '(nothing)'} (sent with the next AI refresh; `omarchy-link push-ai` sends now)")
    lst = sources.listing()
    if a.json:
        print(json.dumps(lst, indent=2))
    elif a.action == "list":
        if not lst:
            print("No mirror sources found (see `omarchy-link ai setup`).")
        for s in lst:
            note = "" if s["available"] else "  (not found on this PC)"
            print(f" [{'x' if s['enabled'] else ' '}] {s['id']:<16} {s['name']}{note}")
    return 0


def cmd_ai(a, cfg):
    """Try the assistant locally (no TV needed) and see which AIs it found."""
    if a.ai_cmd == "setup":
        return cmd_ai_setup(a, cfg)
    if a.ai_cmd == "sources":
        return cmd_ai_sources(a, cfg)
    asst = assistant.Assistant()
    if a.ai_cmd == "providers":
        lst = asst.listing()
        if a.json:
            print(json.dumps(lst, indent=2, ensure_ascii=False))
        elif not lst["providers"]:
            print("No signed-in AI found. Sign in to claude / codex / grok / gemini, start ollama,\n"
                  f"or add an API provider to {assistant.ASSISTANT_FILE}.")
        else:
            for p in lst["providers"]:
                star = "*" if p["id"] == lst["default"] else " "
                print(f"{star} {p['id']:<16} {p['name']:<20} {p['kind']:<6} {p.get('model') or ''}")
        return 0
    if a.ai_cmd == "providers-push":
        lst = asst.listing()
        _client(cfg).put_ai_providers(lst)
        print(f"Sent {len(lst['providers'])} assistant providers to the TV.")
        return 0
    printed = False

    def _on_delta(t):
        nonlocal printed
        if t:
            printed = True
            sys.stdout.write(t)
            sys.stdout.flush()

    try:
        res = asst.ask(" ".join(a.text), provider=a.provider, lang=a.lang, on_delta=_on_delta)
    except (ValueError, assistant.NoProvider, assistant.RateLimited, ai.ProviderError) as e:
        print(f"omarchy-link: {e}", file=sys.stderr)
        return 1
    if not printed and res.get("text"):
        sys.stdout.write(res["text"])
        sys.stdout.flush()
    print(f"\n[{res['provider']}{' / ' + res['model'] if res.get('model') else ''}]")
    return 0


def cmd_office(a, cfg):
    """GrokBot Office (OmarchyTV 2.20): Claude / ChatGPT bots on this PC, and their real spend."""
    from . import office
    if a.office_cmd == "hire":
        try:
            bot = office.hire(a.name, a.provider, a.role or "", a.description or "", model=a.model)
        except office.HireError as e:
            print(f"omarchy-link: {e}", file=sys.stderr)
            return 1
        print(f"Hired {bot['name']} ({bot['provider']}) in {assistant.ASSISTANT_FILE}.")
    elif a.office_cmd == "fire":
        if not office.fire(a.name):
            print(f"omarchy-link: no hired bot called {a.name}", file=sys.stderr)
            return 1
        print(f"{a.name} left the office.")
    elif a.office_cmd == "usage":
        u = office.usage()
        if a.json:
            print(json.dumps(u, indent=2, ensure_ascii=False))
        elif not u:
            print("No usage numbers: set an admin key (ANTHROPIC_ADMIN_KEY / OPENAI_ADMIN_KEY, or an anthropic / openai\n"
                  f"entry in {config.AI_FILE}). Without one the TV shows no usage for that provider.")
        for x in ([] if a.json else u):
            extra = f" of {x['budget']} ({x['pct']}%)" if x.get("budget") else ""
            print(f"{x['provider']:<8} {x['unit']}{x['spent']}{extra} this month")
        return 0
    else:
        d = office.tv_payload()
        if a.json or a.office_cmd == "show":
            print(json.dumps(d, indent=2, ensure_ascii=False))
        if a.office_cmd == "push":
            _client(cfg).request("PUT", "/v1/office", d)
            print(f"Sent {len(d['bots'])} bots to the TV.")
        return 0
    if a.office_cmd in ("hire", "fire"):
        try:
            c = _client(cfg)
            c.put_ai_providers(assistant.Assistant().listing())
            c.request("PUT", "/v1/office", office.tv_payload())
            print("The TV has the new office.")
        except (SystemExit, Exception) as e:   # not paired / TV off: the next connection sends it
            print(f"(the TV gets it when it connects: {str(e)[:80]})")
    return 0


HOOK_NAME = "omarchy-link"


def cmd_hook(a, cfg):
    """v2.21 Omarchy hooks: add [theme-set post-boot post-update battery-low font-set | all], remove [...], list."""
    from . import hookpack
    if a.action == "list":
        on = hookpack.installed()
        for ev in hookpack.EVENTS:
            print(f"{'on ' if ev in on else 'off'}  {ev}")
        return 0
    try:
        events = hookpack.parse(a.events) if (a.action == "add" or a.events) else hookpack.EVENTS
    except ValueError as e:
        print(f"omarchy-link hook: {e}", file=sys.stderr)
        return 2
    if a.action == "add":
        for f in hookpack.add(events, _exe()):
            print(f"{f.parent.name[:-2]} hook written to {f}")
    else:
        gone = hookpack.remove(events)
        print(f"Removed: {', '.join(f.parent.name[:-2] for f in gone)}" if gone else "No omarchy-link hooks to remove.")
    return 0


def cmd_remind(a, cfg):
    """v2.21 a spoken reminder on the TV at a time (systemd user timer): remind 10m TEXT | list | cancel ID."""
    from . import remind
    try:
        if a.when == "list":
            rows = remind.listing()
            if not rows:
                print("No reminders.")
            for r in rows:
                print(f"{r['id']}\t{r.get('left') or ''}")
            return 0
        if a.when == "cancel":
            ok = bool(a.text) and remind.cancel(a.text[0])
            print("cancelled" if ok else "no such reminder")
            return 0 if ok else 1
        if not a.when or not a.text:
            print('omarchy-link remind 10m "Pizza in the oven"   (90s, 10m, 1h30m, 45, HH:MM) | list | cancel ID',
                  file=sys.stderr)
            return 2
        text = a.text[1:] if a.text[:1] == ["--"] else a.text
        r = remind.schedule(_exe(), a.when, " ".join(text))
        print(f"Reminder {r['id']} at {r['at']}: {r['text']}")
        return 0
    except remind.RemindError as e:
        print(f"omarchy-link remind: {e}", file=sys.stderr)
        return 2


def cmd_room(a, cfg):
    """v2.21 rooms on the TV Home: room post NAME TEXT [--from WHO] | clear NAME | list."""
    from . import rooms
    try:
        if a.action == "post":
            if len(a.args) < 2:
                print('omarchy-link room post hermes "Backup done"', file=sys.stderr)
                return 2
            rooms.post(a.args[0], " ".join(a.args[1:]), a.source or "")
        elif a.action == "clear":
            if not a.args or not rooms.clear(a.args[0]):
                print("no such room", file=sys.stderr)
                return 1
        else:
            for name, v in rooms.load().items():
                print(f"{name}\t{len(v.get('msgs', []))} messages")
            return 0
    except ValueError as e:
        print(f"omarchy-link room: {e}", file=sys.stderr)
        return 2
    try:
        _client(cfg).put_widgets(panes.home_widgets(cfg))
    except (SystemExit, Exception) as e:   # TV off or not paired: the Home gets it with the next pane push
        if not a.quiet:
            print(f"(the TV gets it when it connects: {str(e)[:80]})", file=sys.stderr)
    return 0


def cmd_console(a, cfg):
    """v2.21 a tmux pane or a log file of this PC on the TV, read-only, until Ctrl+C."""
    from . import console
    if not cast.plaintext_allowed(cfg, a.serve):
        print("omarchy-link console: the page is served as plain HTTP on the LAN (" + cast.UNENCRYPTED + "), so it is "
              "off. Allow it with --serve or \"castServe\": true in config.json", file=sys.stderr)
        return 2
    if a.file:
        title, source = Path(a.file).name, (lambda: console.file_text(a.file))
        try:
            source()
        except OSError as e:
            print(f"omarchy-link console: {e}", file=sys.stderr)
            return 1
    else:
        if not shutil.which("tmux"):
            print("omarchy-link console: needs tmux (or --file PATH)", file=sys.stderr)
            return 1
        target = a.tmux or (None if os.environ.get("TMUX") else "")
        if target == "":
            print("omarchy-link console: run it inside tmux, or give --tmux SESSION[:WINDOW.PANE] / --file PATH",
                  file=sys.stderr)
            return 2
        title, source = f"tmux {target or 'pane'}", (lambda: console.tmux_text(target))
        try:
            source()
        except RuntimeError as e:
            print(f"omarchy-link console: {e}", file=sys.stderr)
            return 1
    p = config.Pairing.load()
    if not p.paired:
        return EXIT_NOT_PAIRED
    tv_host = str(p.tv["address"]).strip("[]")
    srv, url = console.serve(console.lan_ip(tv_host), source, title, allow={tv_host}, opt_in=True)   # checked above
    import signal

    def _stop(*_):
        raise KeyboardInterrupt
    for sig in (signal.SIGTERM, signal.SIGHUP):   # systemd, a closed terminal: close the page too
        try:
            signal.signal(sig, _stop)
        except (ValueError, OSError):
            pass
    try:
        _call(cfg, "POST", "/v1/page", {"url": url})
        print(f"On the TV (read-only): {url}  ·  Ctrl+C to stop  ·  plain HTTP on the LAN, unencrypted")
        import time as _t
        while True:
            _t.sleep(3600)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            _call(cfg, "DELETE", "/v1/page")
        except Exception:
            pass
        srv.shutdown()
    return 0


def cmd_action(a, cfg):
    if not a.confirmed:
        print("omarchy-link: action needs --confirmed", file=sys.stderr)
        return 2
    Session(out=open(os.devnull, "w")).run_action(a.id, confirmed=True)
    return 0


# ------------------------------------------------------------------ cast ("Share to TV")
def _ufw_hint(state, served: bool, tv_ip: str | None = None, run=subprocess.run, which=shutil.which) -> str:
    """#82: stock Omarchy turns ufw on (deny incoming), so the TV can't fetch a stream the PC serves on a random
    port and the cast just ends as "disconnected"/"error". When that happens with ufw active, say so and how to fix it."""
    if not served or state not in ("error", "disconnected", "timeout") or not which("ufw"):
        return ""
    try:
        if run(["systemctl", "is-active", "--quiet", "ufw"], timeout=3).returncode != 0:
            return ""
    except Exception:
        return ""
    who = tv_ip or "<tv-ip>"
    return (f"ufw is on and probably blocked the TV from fetching the stream. Allow the TV once with:\n"
            f"  sudo ufw allow from {who} proto tcp comment 'OmarchyTV'")


def _notify(text: str, title: str = "OmarchyTV") -> None:
    cmds = [["omarchy-notification-send", "-g", "󰔂", title, text], ["notify-send", "-a", "omarchy-link", title, text]]
    if sys.platform == "darwin":  # title and text go in as arguments, so quotes in them can't break the AppleScript
        cmds.append(["osascript", "-e", "on run argv", "-e", "display notification (item 2 of argv) with title (item 1 of argv)",
                     "-e", "end run", title, text])
    for argv in cmds:
        if shutil.which(argv[0]):
            subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
            return


FALLBACK = {"no_catt", "no_device", "capability_missing", "unsupported_kind", "not_paired", "unreachable",
            "serve_needed", "not_target"}


def _link_client(cfg, to):
    p = config.Pairing.load()
    if not p.paired:
        raise cast.CastError("no OmarchyTV launcher paired (omarchy-link pair)", "not_paired")
    if to and to.lower() not in (str(p.tv.get("name", "")).lower(), str(p.tv.get("address", ""))) \
            and to.lower() not in str(p.tv.get("name", "")).lower():
        raise cast.CastError(f"{to!r} is not the paired OmarchyTV ({p.tv.get('name')})", "not_target")
    try:
        return link.Client(p.tv, p.pc_id, not cfg.get("allowOtherSubnets"))
    except ValueError as e:
        raise cast.CastError(str(e), "not_lan") from e


def _warn_relay(cfg, item, say) -> None:
    p = config.Pairing.load()
    addr = (p.tv or {}).get("address", "") if p.paired else ""
    if cfg.get("tailscale") is not True or not netcheck.is_tailnet(addr):
        return
    if item.get("kind") in ("video", "audio", "image", "file") or item.get("screen") or item.get("path"):
        if tailnet.relayed(tailnet.status(), addr):
            say("Tailscale reaches the TV through a relay (DERP), not directly: a file or the screen may stutter. "
                "`tailscale ping <tv>` shows when the direct path is up.")


def cmd_camera(a, cfg):
    """v2.23 the PC's camera and microphone in an OmarchyTV screen (docs/PROTOCOL.md "Camera from the PC")."""
    from . import camera
    c = _client(cfg)
    if a.stop:
        camera.Bridge(c).hangup()
        print("hung up")
        return 0
    if "media:camera-in" not in (c.status().get("capabilities") or []):
        print("omarchy-link: this TV has no camera screen (OmarchyTV 2.23 on Android 8 or later)", file=sys.stderr)
        return 1
    return camera.serve(c, open_page=not a.no_browser)


def cmd_cast(a, cfg):
    """Send a link, a file, the clipboard, text or (experimental) the screen to the TV."""
    say = (lambda m: None) if a.json else print
    try:
        if a.devices:
            devs = cast.cast_devices(refresh=True) if cast.catt() else []
            p = config.Pairing.load()
            linked = None
            if p.paired:
                try:
                    caps = cast.link_caps(_link_client(cfg, None).status())
                    linked = {"name": p.tv.get("name"), "address": p.tv.get("address"), "cast": caps["cast"],
                              "kinds": caps["kinds"] if caps["cast"] else [], "upload": caps["upload"]}
                except (cast.CastError, link.LinkError) as e:
                    linked = {"name": p.tv.get("name"), "address": p.tv.get("address"), "cast": False, "error": str(e)}
            if a.json:
                print(json.dumps({"catt": bool(cast.catt()), "cast": devs, "link": linked}, indent=2))
                return 0
            print("Google Cast (catt): " + ("" if cast.catt() else "catt not installed (pipx install catt)"))
            for d in devs:
                print(f"  {d['name']:<28} {d['address']:<16} {d['model']}")
            if cast.catt() and not devs:
                print("  none found")
            print("OmarchyTV Link: " + ("not paired" if not linked else
                  f"{linked['name']} ({linked['address']}) - " + (", ".join(linked["kinds"]) if linked.get("cast")
                                                                   else "no cast support in this launcher yet")))
            return 0
        if a.stop or a.control:
            done = []
            action = "stop" if a.stop else a.control
            if a.via in ("auto", "link"):
                try:
                    c = _link_client(cfg, a.to)
                    if cast.link_caps(c.status())["cast"]:
                        cast.link_control(c, action, a.at)
                        done.append("OmarchyTV")
                except (cast.CastError, link.LinkError):
                    pass
            if a.via in ("auto", "cast") and action == "stop" and cast.catt():
                if cast.cast_stop(cast.pick_device(a.to, cfg)):
                    done.append("Google Cast")
            say(f"{action}: " + (", ".join(done) if done else "nothing to control"))
            return 0 if done else 1
        if a.screen:
            item = cast.screen_item(cfg)
        elif a.text is not None:
            item = cast.text_item(a.text, a.title)
        elif a.clipboard:
            item = cast.from_clipboard(a.title)
        elif a.target:
            item = cast.classify(a.target, a.kind, a.title, a.at)
        else:
            print("omarchy-link: what to send? a link, a file, --clipboard, --text or --screen", file=sys.stderr)
            return 2
        if a.at and "position" not in item and item["kind"] in ("youtube", "video", "audio"):
            item["position"] = cast.seconds(a.at)
        _warn_relay(cfg, item, say)   # v2.21: a tailnet TV reached only through DERP: big files and screens crawl
        serve_ok = cast.plaintext_allowed(cfg, a.serve)   # the PC user's one switch for unencrypted serving (screen included)
        errors, result = [], None
        for route in cast.choose(item, a.via, cfg, serve_ok):
            try:
                if route == "cast":
                    tv_name = config.Pairing.load().tv.get("name") if config.Pairing.load().paired else None
                    result = cast.via_cast(item, cast.pick_device(a.to, cfg, tv_name), serve_ok, say)
                else:
                    try:
                        result = cast.via_link(_link_client(cfg, a.to), item, serve_ok, a.wait, say)
                    except link.LinkError as e:
                        code = "unreachable" if not e.status else ("capability_missing" if e.code == "not_found" else e.code or "link_error")
                        raise cast.CastError(str(e), code) from e
                break
            except cast.CastError as e:
                errors.append((route, e))
                if e.code not in FALLBACK:
                    break
        if not result:
            # the most useful error: not "not installed / not paired" when the other route got further
            e = next((x for _, x in errors if x.code not in ("not_paired", "no_catt")), errors[0][1])
            msg = "; ".join(f"{'Google Cast' if r == 'cast' else 'OmarchyTV'}: {x}" for r, x in errors)
            if a.json:
                print(json.dumps({"ok": False, "error": e.code, "message": msg}))
            else:
                print(f"omarchy-link: {msg}", file=sys.stderr)
            if a.notify:
                _notify(msg[:200], "Send to TV failed")
            return 1
        where = "Google Cast" + (f" ({result['device']})" if result.get("device") else "") if result["via"] == "cast" \
            else "OmarchyTV" + (f" ({result['app']})" if result.get("app") else "")
        if a.json:
            print(json.dumps({"ok": True, "kind": item["kind"], "title": item.get("title"), **result}))
        else:
            print(f"Sent {item['kind']} \u201c{item.get('title', '')}\u201d to the TV via {where}."
                  + (f" Last state: {result['state']}." if result.get("state") not in (None, "opening") else ""))
            hint = _ufw_hint(result.get("state"), result["via"] == "link" and bool(result.get("served")), result.get("tvIp"))
            if hint:
                print(hint, file=sys.stderr)
        if a.notify:
            _notify(f"{item.get('title', item['kind'])} → TV via {where}", "Sent to TV")
        return 0 if result.get("state") != "error" else 1
    except cast.CastError as e:
        print(f"omarchy-link: {e}", file=sys.stderr)
        if a.notify:
            _notify(str(e)[:200], "Send to TV failed")
        return 1


DESKTOP_MIME = ("video/mp4;video/x-matroska;video/webm;video/quicktime;video/x-msvideo;video/mp2t;video/mpeg;"
                "audio/mpeg;audio/flac;audio/ogg;audio/mp4;audio/x-wav;audio/aac;image/jpeg;image/png;image/gif;"
                "image/webp;image/avif;image/heic;text/plain;text/markdown;x-scheme-handler/http;x-scheme-handler/https;")


def desktop_entries(exe: str) -> dict:
    head = "[Desktop Entry]\nType=Application\nCategories=AudioVideo;Network;\nIcon=video-display\nTerminal=false\n"
    return {
        "omarchy-link-share.desktop": head + f"Name=Send to TV\nComment=Play this on the TV (OmarchyTV / Google Cast)\n"
            f"Exec={exe} cast --notify %u\nMimeType={DESKTOP_MIME}\nNoDisplay=true\n",
        "omarchy-link-share-clipboard.desktop": head + "Name=Send clipboard to TV\n"
            "Comment=Send the copied link, file path or text to the TV\nKeywords=cast;tv;share;youtube;airplay;\n"
            f"Exec={exe} cast --clipboard --notify\n",
        "omarchy-link-stop-cast.desktop": head + "Name=Stop casting to TV\nKeywords=cast;tv;stop;\n"
            f"Exec={exe} cast --stop --notify\n",
        "omarchy-link-mirror.desktop": head + "Name=Mirror screen to TV (experimental)\nKeywords=cast;tv;mirror;screen;\n"
            f"Exec={exe} cast --screen --notify\n",
    }


def cmd_desktop(a, cfg):
    """Launcher entries (Super+Space) and file-manager "Open with → Send to TV"."""
    apps = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "applications"
    exe = os.environ.get("OMARCHY_LINK_BIN") or str(ROOT / "bin" / "omarchy-link")
    entries = desktop_entries(exe)
    if a.remove:
        for n in entries:
            (apps / n).unlink(missing_ok=True)
        print("Removed the Send to TV entries.")
        return 0
    apps.mkdir(parents=True, exist_ok=True)
    for n, text in entries.items():
        (apps / n).write_text(text)
    if shutil.which("update-desktop-database"):
        subprocess.run(["update-desktop-database", str(apps)], capture_output=True)
    print(f"Installed {len(entries)} entries in {apps}: \"Send clipboard to TV\", \"Stop casting to TV\", "
          "\"Mirror screen to TV\" in the launcher, and \"Send to TV\" under Open with in file managers.")
    return 0


# ------------------------------------------------------------------ agents (live monitor on the TV)
def _exe() -> str:
    return os.environ.get("OMARCHY_LINK_BIN") or str(ROOT / "bin" / "omarchy-link")


def cmd_agents(a, cfg):
    from . import agents
    from .agents import ask as agent_ask
    act = a.action
    if act == "hook":  # called by Claude Code hooks: never print, never fail the agent
        try:
            payload = json.loads(sys.stdin.read(1 << 20) or "{}")
            rec = agents.hook_record(payload) if isinstance(payload, dict) else None
            if rec:
                f = config.STATE_DIR / agents.HOOK_EVENTS
                config.STATE_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
                if f.exists() and f.stat().st_size > 256 * 1024:
                    keep = f.read_bytes()[-64 * 1024:]
                    f.write_bytes(keep[keep.find(b"\n") + 1:])
                fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
                with os.fdopen(fd, "a") as fh:
                    fh.write(json.dumps(rec, separators=(",", ":")) + "\n")
        except (OSError, ValueError):
            pass
        return 0
    if act == "permission":   # Claude Code's PermissionRequest hook: never fail it, print only a decision
        from .agents import permission
        try:
            payload = json.loads(sys.stdin.read(1 << 20) or "{}")
            p = config.Pairing.load()
            if p.paired:
                c = link.Client(p.tv, p.pc_id, not cfg.get("allowOtherSubnets"))
                out = permission.decide(payload, permission.tv_ask(c, speak=bool(a.speak)))
                if out:
                    print(json.dumps(out))
        except Exception:
            pass
        return 0
    if act == "approvals":   # v2.21 approve Claude Code's permission prompts on the TV
        from .agents import permission
        if (a.args or ["status"])[0] == "on":
            f = permission.install(_exe(), speak=bool(a.speak))
            print(f"Claude Code asks the TV before its own prompt ({f}; backup next to it). "
                  "Allow / Deny / On the PC; no answer = the usual prompt."
                  + (" The TV reads each request aloud first." if a.speak else ""))
        elif a.args and a.args[0] == "off":
            print("Removed." if permission.remove() else "Was not on.")
        else:
            txt = agent_ask.claude_settings().read_text() if agent_ask.claude_settings().exists() else ""
            print(("on, read aloud" if permission.MARK + " --speak" in txt else "on") if permission.MARK in txt else "off")
        return 0
    if act == "approve":
        ok = bool(a.args) and agent_ask.approve(a.args[0])
        print("Approved: the agent runs now." if ok else "Nothing to approve (expired?).")
        return 0 if ok else 1
    if act in ("enable", "disable"):
        m = dict(agents.settings(cfg), enabled=act == "enable")
        if a.args:
            m["agents"] = [x for x in a.args if x in agents.READERS] or None
        changes = {"agentMonitor": {k: v for k, v in m.items() if k in ("enabled", "agents", "projects", "hideProjects",
                                                                         "steps", "activeMinutes", "maxAgents")}}
        config.save_config(changes)
        print(f"Agent monitor {'on' if m['enabled'] else 'off'}"
              + (f" for {', '.join(m['agents'])}" if m.get("agents") else "") + ". Instructions from the TV: "
              + ("on" if cfg.get("agentControlFromTv") else "off (\"agentControlFromTv\": true in config.json)"))
        return 0
    if act == "hooks":
        sub_ = (a.args or ["install"])[0]
        try:
            if sub_ == "remove":
                print("Removed omarchy-link hooks from Claude Code." if agent_ask.hooks_remove() else "No hooks to remove.")
            else:
                f = agent_ask.hooks_install(_exe())
                print(f"Claude Code hooks added to {f} (backup: {f.name}.omarchy-link.bak). They only record the "
                      "event, tool name and a sanitized target, for a sharper 'needs your input' on the TV.")
        except agent_ask.AskError as e:
            print(f"omarchy-link: {e}", file=sys.stderr)
            return 1
        return 0
    snap = agents.snapshot({**cfg, "agentMonitor": {**agents.settings(cfg), "enabled": True}} if act == "preview" else cfg)
    if a.json:
        print(json.dumps(agents.public(snap), indent=2))
        return 0
    if not snap.get("enabled"):
        print("Agent monitor is off. Preview with `omarchy-link agents preview`, turn on with `omarchy-link agents enable`.")
        return 0
    if not snap["agents"]:
        print("No agent active in the last "
              f"{agents.settings(cfg)['activeMinutes']} minutes.")
    for x in snap["agents"]:
        flag = "  ⚠ " + (x.get("question") or "needs input") if x["needsInput"] else ""
        print(f"{x['agentName']:<9} {x.get('project') or '-':<22} {x['status']:<9} {x.get('step') or ''}{flag}")
        for s in x["steps"][-3:]:
            print(f"{'':<9}   {s['status']:<7} {s['text']}")
    return 0


PROMPT_HELP = "lowercase a-z 0-9 . _ -, at most 16 characters"


def cmd_prompt(a, cfg):
    """The TV's home prompt "<user>@<host>:~$" (sent with the theme)."""
    if a.action == "show":
        print(json.dumps(sync.prompt_of(cfg) or {}))
        return 0
    if a.action == "clear":
        config.save_config({"prompt": None})
        print("The TV prompt is no longer sent (the TV keeps its last value).")
        return 0
    if not a.user:
        print("omarchy-link: prompt set <user> [host]", file=sys.stderr)
        return 2
    vals = {"user": a.user, **({"host": a.host} if a.host else {})}
    bad = [v for v in vals.values() if not sync.PROMPT_RE.match(v)]
    if bad:
        print(f"omarchy-link: {', '.join(bad)}: {PROMPT_HELP}", file=sys.stderr)
        return 1
    config.save_config({"prompt": vals})
    print(f"TV prompt: {vals['user']}@{vals.get('host', '<tv default>')}:~$ (sent with the next theme sync)")
    if a.now:
        cfg = config.load_config()
        sync.sync_theme(_client(cfg), cfg, force=True)
        print("Sent.")
    return 0


def cmd_liftoff(a, cfg):
    from . import liftoff   # noqa: PLC0415
    argv = list(a.command)
    if argv[:1] == ["--"]:
        argv = argv[1:]
    if not argv:
        print("usage: omarchy-link liftoff [--name NAME] -- <command> [args…]", file=sys.stderr)
        return 2
    return liftoff.run(argv, a.name)


def cmd_x(a, cfg):
    """X API for the Living screensaver: setup (bearer token + username, stored 0600), status, forget."""
    from . import living   # noqa: PLC0415
    if a.action == "setup":
        import getpass   # noqa: PLC0415
        user = (a.username or input("X username (without @): ")).strip().lstrip("@")
        if not re.match(r"^[A-Za-z0-9_]{1,15}$", user):
            print("not an X username", file=sys.stderr)
            return 2
        token = getpass.getpass("X API bearer token (developer.x.com, not shown): ").strip()
        if not token:
            return 2
        living.x_save({"bearer": token, "username": user})
        print(f"Saved in {living.X_FILE} (mode 0600). The TV uses it only with Living screensaver > X: API, "
              f"while the screensaver runs, up to about {cfg.get('xMonthlyUsd', 1.0)} USD a month (xMonthlyUsd).")
        return 0
    if a.action == "forget":
        try:
            living.X_FILE.unlink()
        except OSError:
            pass
        print("X API token removed.")
        return 0
    d = living.x_load()
    print(json.dumps({"configured": bool(d.get("bearer")), "username": d.get("username"),
                      "spentThisMonthUsd": living.x_spent(d), "limitUsd": cfg.get("xMonthlyUsd", 1.0),
                      "enabled": cfg.get("xApi", True) is not False}, indent=2))
    return 0


def cmd_session(a, cfg):
    return Session().run(daemon=getattr(a, "daemon", False))


def cmd_tailscale(a, cfg):
    """v2.21: on | off | status. On lets this PC talk to TVs on its tailnet; the TV has its own switch."""
    if a.action == "acl":   # a tailnet policy that lets only tagged PCs reach the TVs' Omarchy Link port
        print(json.dumps(tailnet.acl_example(), indent=2))
        return 0
    if a.action in ("on", "off"):
        config.save_config({"tailscale": a.action == "on"})
        if a.action == "on":
            print("Tailscale on for this PC. On the TV: Settings > Connect Omarchy Linux > Allow Tailscale (tailnet).")
            print("Then: omarchy-link discover   (or: omarchy-link pair <tv-name>)   See docs/TAILSCALE.md.")
        else:
            print("Tailscale off: Omarchy Link talks to the local network only.")
        return 0
    st = tailnet.status()
    on = cfg.get("tailscale") is True
    out = {"enabled": on, "tailscale": st is not None, "self": tailnet.self_address(st),
           "tvs": tailnet.discover(st, lambda h, p: link.probe(h, p, 1.5)) if on and st else []}
    if a.json:
        print(json.dumps(out, indent=2))
        return 0
    print(f"Omarchy Link over Tailscale: {'on' if on else 'off'}")
    if st is None:
        print("tailscale: not installed or not running (sudo tailscale up)")
        return 1
    print(f"this PC: {out['self'] or '-'}")
    if not on:
        print("turn it on: omarchy-link tailscale on")
    for d in out["tvs"]:
        path = "relay (DERP)" if tailnet.relayed(st, d["address"]) else "direct"   # probing just woke the path
        print(f"TV: {d['name']}\t{hostport(d['address'], d['port'])}\t{d['dns']}\t{path}\t{'pairing open' if d['txt']['pair'] == '1' else ''}")
    if on and not out["tvs"]:
        print("no OmarchyTV answered on the tailnet (is Tailscale allowed on the TV, and the TV on the tailnet?)")
    return 0


def _client_or_none(cfg):
    """The paired TV's client, or None (commands that also work on the PC alone)."""
    p = config.Pairing.load()
    return link.Client(p.tv, p.pc_id, not cfg.get("allowOtherSubnets")) if p.paired else None


def cmd_wireguard(a, cfg):
    """v2.24: on | off | add NET | status. On: a TV on a private address off this PC's subnets is reached through
    a WireGuard tunnel that is up, and the tunnel's own networks go to the TV (which has its own switch)."""
    from . import netpolicy
    if a.action in ("on", "add"):
        nets = []
        if a.action == "add":
            n = netpolicy.parse_net(a.net or "")
            if n is None:
                print("a private network: 10.x / 172.16-31.x / 192.168.x with /16 or narrower, or fdxx::/48 or narrower")
                return 2
            nets = [str(n)]
        else:
            for w in netpolicy.wg_interfaces():
                nets += [str(n) for n in w["nets"]]
            if not nets:
                print("no WireGuard interface is up on this PC (wg-quick up wg0, or connect it in NetworkManager),")
                print("or give the tunnel's network: omarchy-link wireguard add 10.6.0.0/24")
                return 1
        have = [x for x in cfg.get("wireguardNets", []) if netpolicy.parse_net(x)]
        nets = list(dict.fromkeys(have + nets))[:netpolicy.MAX_NETS]
        config.save_config({"wireguard": True, "wireguardNets": nets})
        try:
            c = _client_or_none(cfg)
            if c is None:
                raise RuntimeError("no TV paired yet")
            r = c.request("PUT", "/v1/link/wireguard", {"nets": nets})
            tv_on = bool(r.get("enabled")) if isinstance(r, dict) else False
        except Exception as e:   # an older TV (404) or no TV paired yet: the PC side still works
            hint = "pair a TV, then run this again" if "no TV paired" in str(e) else "update the launcher to 2.24"
            print(f"the TV did not take the networks ({str(e)[:80]}); {hint}")
            tv_on = None
        print("WireGuard on for this PC: " + ", ".join(nets))
        if tv_on is False:
            print("On the TV: Settings > Connect Omarchy Linux > Allow WireGuard networks > on. See docs/WIREGUARD.md.")
        return 0
    if a.action == "off":
        config.save_config({"wireguard": False, "wireguardNets": None})
        try:
            c = _client_or_none(cfg)
            if c is not None:
                c.request("PUT", "/v1/link/wireguard", {"nets": []})
        except Exception:
            pass
        print("WireGuard off: Omarchy Link talks to this PC's own subnets (and the tailnet, if on).")
        return 0
    up = netpolicy.wg_interfaces()
    out = {"enabled": cfg.get("wireguard") is True, "nets": cfg.get("wireguardNets", []),
           "interfaces": [{"name": w["name"], "nets": [str(n) for n in w["nets"]]} for w in up]}
    try:
        c = _client_or_none(cfg)
        out["tv"] = c.request("GET", "/v1/link/wireguard") if c is not None else None
    except Exception:
        out["tv"] = None
    if a.json:
        print(json.dumps(out, indent=2))
        return 0
    print(f"WireGuard: {'on' if out['enabled'] else 'off'}  nets: {', '.join(out['nets']) or '-'}")
    print("interfaces up: " + (", ".join(f"{w['name']} ({', '.join(w['nets']) or '-'})" for w in out["interfaces"]) or "none"))
    tv = out["tv"]
    print("TV: " + ("not reachable or older than 2.24" if not isinstance(tv, dict) else
                    f"{'on' if tv.get('enabled') else 'off (Settings > Connect Omarchy Linux)'}, nets {', '.join(tv.get('nets') or []) or '-'}"))
    return 0


def cmd_maker(a, cfg):
    """v2.24 build the TV by talking: on | off | status | widget TEXT | theme TEXT | photo FILE | undo | refresh."""
    import time
    from . import maker
    if a.action in ("on", "off"):
        config.save_config({"maker": a.action == "on"})
        if a.action == "on":
            print("AI maker on. On the TV, press the mic and say: \"make me a widget with the weather in Rome\",")
            print("\"a cyberpunk theme in the rain\", \"bigger\", \"undo\". Widgets that read the internet ask you on the TV")
            print("first (Settings > Agents: agent messages and questions on).")
        else:
            print("AI maker off. The widgets it made stay on the TV, but their data is no longer refreshed.")
        return 0
    mk = maker.Maker(lambda: _client(cfg),
                     lambda system, text, conv: assistant.Assistant().ask(text, system=system, conversation=conv,
                                                                          raw=True)["text"])
    text = " ".join(a.text or [])
    if a.action == "status":
        out = {"enabled": cfg.get("maker") is True, **mk.listing()}
        if a.json:
            print(json.dumps(out, indent=2))
            return 0
        print(f"AI maker: {'on' if out['enabled'] else 'off'}   undo steps: {out['undo']}")
        for w in out["widgets"]:
            print(f"  {w['id']}\t{w['title']}\t{w['type']}\tevery {w['refreshMin']} min\t{', '.join(w['hosts']) or '-'}")
        print("approved hosts: " + (", ".join(out["hosts"]) or "-"))
        return 0
    if a.action == "refresh":
        s = mk.load()
        for w in s["widgets"].values():
            w["at"] = 0
        mk.save(s)
        print(f"refreshed {mk.refresh_due()} widget(s)")
        return 0
    if a.action == "photo":
        p = Path(text).expanduser() if text else maker.latest_photo()
        if not p or not p.is_file():
            print("give a photo: omarchy-link maker photo ~/Downloads/sunset.jpg")
            return 2
        print(f"theme: {mk.photo_theme(p, 'cli')}")
        return 0
    kind = {"widget": "widget", "theme": "theme", "undo": "undo", "edit": "edit"}[a.action]
    if kind != "undo" and not text:
        print(f"say what you want: omarchy-link maker {a.action} \"...\"")
        return 2
    if kind == "edit":
        s = mk.load()
        last = max(s["widgets"].items(), key=lambda kv: kv[1].get("at", 0), default=(None, None))[0]
        if not last:
            print("no AI widget yet")
            return 1
        mk.recent["cli"] = {"widget": last, "at": time.time()}
    print(mk._run(text, "cli", a.lang, kind, None))
    return 0


def cmd_widgets(a, cfg):
    """v2.24 open widgets: community packs (install | list | remove | add) and shareable files (export | import | delete)."""
    from . import maker
    from .maker import packs
    mk = maker.Maker(lambda: _client(cfg), None)
    arg = a.arg
    try:
        if a.action == "list":
            ps = packs.installed()
            if a.json:
                print(json.dumps({"packs": ps, **mk.listing()}, indent=2))
                return 0
            print("widget packs:" if ps else "no widget packs (omarchy-link widgets install <folder | https git URL>)")
            for p in ps:
                kind = "+".join(k for k, on in (("source", p["has_source"]), ("widget", p["has_widget"])) if on) or "-"
                print(f"  {p['name']}\t{p['version'] or '-'}\t{kind}\t{p['description']}")
            for w in mk.listing()["widgets"]:
                print(f"widget on the TV: {w['id']}\t{w['title']}")
            return 0
        if a.action == "install":
            if not arg:
                print("omarchy-link widgets install <folder | https git URL>")
                return 2
            if not a.yes:
                print(f"A widget pack's source is a program that runs on this PC, as you, every few minutes.")
                print(f"Install only packs you trust; read its source first. Install {arg}? [y/N] ", end="", flush=True)
                if sys.stdin.readline().strip().lower() not in ("y", "yes", "s", "si", "sì"):
                    print("not installed")
                    return 1
            p = packs.install(arg)
            print(f"installed {p['name']} {p['version']}: {p['description']}")
            if p["has_widget"]:
                print(f"put its widget on the TV: omarchy-link widgets add {p['name']}")
            print("the AI maker can now use it by name (\"make me a widget with " + p["name"] + "\")")
            return 0
        if a.action == "remove":
            print("removed" if packs.remove(arg or "") else "no such pack")
            return 0
        if a.action == "add":
            print("on the TV: " + mk.place(packs.ready_widget(arg or ""), lang=a.lang))
            return 0
        if a.action == "import":
            rec = json.loads(Path(arg or "").expanduser().read_text(encoding="utf-8"))
            print("on the TV: " + mk.place(rec, lang=a.lang))
            return 0
        if a.action == "export":
            out = json.dumps(mk.export(arg or ""), indent=2, ensure_ascii=False)
            if a.file:
                Path(a.file).expanduser().write_text(out + "\n", encoding="utf-8")
                print(f"saved {a.file}")
            else:
                print(out)
            return 0
        if a.action == "delete":
            print("deleted" if mk.remove(arg or "") else "no such AI widget")
            return 0
    except (packs.PackError, maker.rc.RecipeError, KeyError, OSError, ValueError, RuntimeError, link.LinkError) as e:
        print(f"widgets: {e}")
        return 1
    return 2


def cmd_newyear(a, cfg):
    """v2.24 on | off | status | test [SECONDS]: the New Year countdown in the bar and on the TV."""
    from . import newyear
    if a.action in ("on", "off"):
        on = a.action == "on"
        config.save_config({"newYear": on})
        try:   # the TV's own 23:59 switch too (2.24 launcher); an older TV keeps working with the PC's call
            c = _client_or_none(cfg)
            if c is not None:
                c.request("PATCH", "/v1/settings", {"newYear": on})
        except Exception:
            pass
        print("New Year countdown " + ("on: in the bar from 26 December, on the TV at 23:59 on the 31st."
                                       " Try it now: omarchy-link newyear test" if on else "off"))
        return 0
    if a.action == "test":
        secs = max(5, min(int(a.seconds or 15), 3600))
        _client(cfg).request("POST", "/v1/newyear", {"inMs": secs * 1000})
        print(f"the TV counts down {secs} s, then fireworks (any key closes it)")
        return 0
    target, year = newyear.next_midnight(time.time())
    print(f"New Year countdown: {'on' if cfg.get('newYear') is True else 'off'}; {year} in "
          f"{int((target - time.time()) // 86400)} days")
    return 0


def cmd_wrapped(a, cfg):
    """v2.24 OmarchyTV Wrapped: print the TV's summary, show it on the TV, or save a share card (PNG)."""
    from . import wrapped
    c = _client(cfg)
    if a.action == "show":
        c.request("POST", "/v1/wrapped/show")
        print("Wrapped is on the TV (Right/OK: next, BACK: close)")
        return 0
    s = c.request("GET", "/v1/wrapped")
    if not s:
        print("this TV has no Wrapped yet (launcher 2.24)")
        return 1
    if a.action == "card":
        out = Path(a.file or f"~/Pictures/omarchytv-wrapped-{s.get('year', '')}.png").expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        print(f"saved {wrapped.card(s, theme.current_palette(), out)}")
        return 0
    if a.json:
        print(json.dumps(s, indent=2, ensure_ascii=False))
        return 0
    print("\n".join(wrapped.lines(s)))
    if not s.get("usage"):
        print("(no app hours: give OmarchyTV usage access on the TV)")
    if not s.get("recording"):
        print("(no Pulse, themes or casts: Wrapped's counters are off on the TV, or started only with 2.24)")
    return 0


def cmd_offline(a, cfg):
    """v2.24: on | off | status. On: omarchy-link reaches nothing outside the house; only local AI models answer."""
    if a.action in ("on", "off"):
        config.save_config({"offline": a.action == "on"})
        if a.action == "on":
            print("Offline mode on: omarchy-link uses no internet. The TV assistant and the AI maker answer only with a")
            print("local model (ollama, or an API on your LAN). For the TV itself: Settings > Connect Omarchy Linux > Offline mode.")
        else:
            print("Offline mode off.")
        return 0
    print(f"Offline mode: {'on' if cfg.get('offline') is True else 'off'}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="omarchy-link", description="Pair this Omarchy PC with an OmarchyTV launcher.")
    ap.add_argument("--version", action="version", version=f"omarchy-link {VERSION}")
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("discover", help="find OmarchyTV launchers on the LAN (mDNS)")
    s.add_argument("--json", action="store_true")
    s.add_argument("--timeout", type=float, default=2.5)
    s.set_defaults(fn=cmd_discover)
    s = sub.add_parser("pair", help="pair with the 6-digit code shown on the TV")
    s.add_argument("target", nargs="?", help="TV IP[:port] or, with Tailscale on, its tailnet name; discovered when omitted")
    s.add_argument("--code")
    s.set_defaults(fn=cmd_pair)
    s = sub.add_parser("notify", help="show a short message on the TV (agent hooks, scripts); text or stdin")
    s.add_argument("text", nargs="*")
    s.add_argument("--from", dest="source", help="who is talking, e.g. \"Claude Code\"")
    s.add_argument("--title")
    s.add_argument("--level", choices=["info", "warn", "alert"], default="info",
                   help="info waits while a film is on; warn and alert show at once")
    s.add_argument("--speak", action="store_true", help="also read it aloud on the TV")
    s.add_argument("--quiet", "-q", action="store_true", help="never fail (for hooks)")
    s.set_defaults(fn=cmd_notify)
    s = sub.add_parser("forget-tv", help="2.22: the TV is leaving: revoke its tokens, unpair, undo the agent setup on this PC")
    s.add_argument("--yes", action="store_true", help="do not ask")
    s.add_argument("--dry-run", action="store_true", help="only list what would change")
    s.set_defaults(fn=cmd_forget_tv)
    s = sub.add_parser("token", help="app tokens for dashboards and agents: list | add NAME --scope | revoke ID")
    s.add_argument("action", nargs="?", choices=["list", "add", "revoke", "level", "floor"], default="list")
    s.add_argument("name", nargs="*")
    s.add_argument("--scope", choices=["read", "notify", "control"], default="read")
    s.add_argument("--min-level", choices=["info", "warn", "alert"],
                   help="2.22: this app's own floor; the TV drops anything below it")
    s.add_argument("--expire-days", type=int, metavar="N",
                   help="2.22: the TV drops the token after N days without use (default 90; 0 = never)")
    s.add_argument("--max-level", choices=["info", "warn", "alert"],
                   help="2.22: the highest notification level this app may use; the TV lowers anything above it")
    s.add_argument("--remote", action="store_true", help="also print the setup for a machine on your tailnet")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_token)
    s = sub.add_parser("watch", help="run a command, then tell the TV how it went (✓ / ✗, time, last line)")
    s.add_argument("--from", dest="source")
    s.add_argument("--speak", action="store_true")
    s.add_argument("--only-fail", "--quiet-ok", dest="only_fail", action="store_true",
                   help="tell the TV only when the command fails")
    s.add_argument("argv", nargs=argparse.REMAINDER)
    s.set_defaults(fn=cmd_watch)
    s = sub.add_parser("ask", help="ask the person at the TV, print the answer (agent hooks, scripts)")
    s.add_argument("question", nargs="*")
    s.add_argument("--choice", action="append", help="an answer (up to 4; default Yes / No)")
    s.add_argument("--timeout", type=int, default=120)
    s.add_argument("--from", dest="source")
    s.add_argument("--speak", action="store_true", help="the TV reads the question aloud (2.22)")
    s.add_argument("--detail", help="full text shown under the question, e.g. the whole command (2.22, 2000 chars, 40 lines)")
    s.set_defaults(fn=cmd_ask)
    s = sub.add_parser("page", help="open a LAN / tailnet page full screen on the TV, or up to 4 tiled (or --close)")
    s.add_argument("url", nargs="*")
    s.add_argument("--close", action="store_true")
    s.set_defaults(fn=cmd_page)
    s = sub.add_parser("pages", help="agent pages as tiles on the TV's Home: list | add | badge | show | remove")
    s.add_argument("action", nargs="?", choices=["list", "add", "badge", "show", "remove"], default="list")
    s.add_argument("args", nargs="*")
    s.add_argument("--icon")
    s.add_argument("--badge", type=int, default=0)
    s.set_defaults(fn=cmd_pages)
    s = sub.add_parser("radio", help="Radiomarchy on the TV: now | play | pause | next | previous | stop")
    s.add_argument("action", nargs="?", choices=["now", "play", "pause", "next", "previous", "stop"], default="now")
    s.set_defaults(fn=cmd_radio)
    s = sub.add_parser("open", help="open home | radiomarchy | cinemarchy | arcade | office on the TV")
    s.add_argument("target", choices=["home", "radiomarchy", "cinemarchy", "arcade", "office"])
    s.set_defaults(fn=cmd_open)
    s = sub.add_parser("mcp", help="the TV's MCP tools on stdio for AI agents (claude mcp add omarchytv -- omarchy-link mcp)")
    s.add_argument("--scope", choices=["read", "notify", "control"], default="control")
    s.set_defaults(fn=cmd_mcp)
    s = sub.add_parser("tv", help="tv logs | diagnostics | backup [FILE] | restore FILE | "
                                  "keepalive [auto|on|off] | home | open [URL]")
    s.add_argument("what", nargs="?", choices=["logs", "diagnostics", "backup", "restore", "keepalive", "home", "open", "type", "screenshot", "lock-sync", "term", "config", "release"],
                   default="logs")
    s.add_argument("file", nargs="?")
    s.add_argument("extra", nargs="*")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_tv)
    s = sub.add_parser("scenes", help="v2.26 scenes as text files (~/.config/omarchy-tv/scenes): on | off | status | list | run NAME (off by default)")
    s.add_argument("action", nargs="?", choices=["on", "off", "status", "list", "run"], default="status")
    s.add_argument("name", nargs="?")
    s.add_argument("--dry-run", action="store_true", help="show what the scene would do, send nothing")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_scenes)
    s = sub.add_parser("monitor", help="v2.26 monitoring wall widget packs (Prometheus, HTTP checks, Zabbix): on | off | status | install | remove (off by default)")
    s.add_argument("action", nargs="?", choices=["on", "off", "status", "install", "remove"], default="status")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_monitor)
    s = sub.add_parser("pc-remote", help="v2.26 the TV remote controls the PC (mpv, Hyprland): on | off | status (off by default)")
    s.add_argument("action", nargs="?", choices=["on", "off", "status"], default="status")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_pc_remote)
    s = sub.add_parser("presence", help="v2.26 phone presence on the LAN (ARP / ping) runs scenes on arrive / leave: on | off | status | check | watch (off by default)")
    s.add_argument("action", nargs="?", choices=["on", "off", "status", "check", "watch"], default="status")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_presence)
    s = sub.add_parser("tailscale", help="reach the TV over Tailscale: on | off | status (off by default)")
    s.add_argument("action", nargs="?", choices=["on", "off", "status", "acl"], default="status")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_tailscale)
    s = sub.add_parser("wireguard", help="reach the TV through a WireGuard tunnel home: on | off | add NET | status (off by default)")
    s.add_argument("action", nargs="?", choices=["on", "off", "add", "status"], default="status")
    s.add_argument("net", nargs="?")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_wireguard)
    s = sub.add_parser("maker", help="AI widgets and themes from words (off by default): on | off | status | widget TEXT | "
                                     "edit TEXT | theme TEXT | photo [FILE] | undo | refresh")
    s.add_argument("action", nargs="?", choices=["on", "off", "status", "widget", "edit", "theme", "photo", "undo", "refresh"],
                   default="status")
    s.add_argument("text", nargs="*")
    s.add_argument("--lang", default=None)
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_maker)
    s = sub.add_parser("widgets", help="open widgets: list | install SRC | remove PACK | add PACK | import FILE | "
                                       "export ID [FILE] | delete ID")
    s.add_argument("action", nargs="?", choices=["list", "install", "remove", "add", "import", "export", "delete"],
                   default="list")
    s.add_argument("arg", nargs="?")
    s.add_argument("file", nargs="?")
    s.add_argument("--yes", action="store_true", help="install without asking")
    s.add_argument("--lang", default=None)
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_widgets)
    s = sub.add_parser("newyear", help="New Year countdown in the bar and on the TV: on | off | status | test [SECONDS]")
    s.add_argument("action", nargs="?", choices=["on", "off", "status", "test"], default="status")
    s.add_argument("seconds", nargs="?")
    s.set_defaults(fn=cmd_newyear)
    s = sub.add_parser("wrapped", help="OmarchyTV Wrapped: the year's summary (computed on the TV): print | show | card [FILE]")
    s.add_argument("action", nargs="?", choices=["print", "show", "card"], default="print")
    s.add_argument("file", nargs="?")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_wrapped)
    s = sub.add_parser("offline", help="offline mode: no internet for omarchy-link, local AI only: on | off | status")
    s.add_argument("action", nargs="?", choices=["on", "off", "status"], default="status")
    s.set_defaults(fn=cmd_offline)
    sub.add_parser("unpair", help="forget the TV (and tell it)").set_defaults(fn=cmd_unpair)
    s = sub.add_parser("status", help="TV status")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--json", action="store_true")
    g.add_argument("--waybar", action="store_true", help="Waybar / Omarchy custom-module JSON")
    s.set_defaults(fn=cmd_status)
    s = sub.add_parser("key", help="send a remote key: " + " ".join(sorted(KEYS)) + " (LG / Samsung: also input, info, channel_up/down, 0-9)")
    s.add_argument("key")
    s.add_argument("--quiet", action="store_true", help="never fail (keyboard shortcuts)")
    s.set_defaults(fn=cmd_key)
    s = sub.add_parser("macro", help="v2.23 one-click remote macros: list | run NAME | save NAME --steps JSON | remove NAME")
    s.add_argument("action", choices=["list", "run", "save", "remove"], nargs="?", default="list")
    s.add_argument("name", nargs="*")
    s.add_argument("--steps", help='JSON list, e.g. [{"ambilight":"cinema","brightness":25},{"launch":"netflix"}]')
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_macro)
    s = sub.add_parser("do", help='v2.23 tell the TV in plain words: omarchy-link do "metti Netflix e abbassa le luci"')
    s.add_argument("text", nargs="+")
    s.add_argument("--yes", action="store_true", help="run without asking")
    s.add_argument("--dry-run", action="store_true", help="only show the plan")
    s.add_argument("--ai", action="store_true", help="ask the PC's AI even when the plain words are understood")
    s.set_defaults(fn=cmd_do)
    s = sub.add_parser("tv-keys", help="v2.23 SUPER+ALT+T = TV mode: the keyboard drives the TV (Hyprland)")
    s.add_argument("action", choices=["install", "remove", "show"], nargs="?", default="show")
    s.add_argument("--apply", action="store_true", help="also add the source line to hyprland.conf and reload")
    s.set_defaults(fn=cmd_tv_keys)
    s = sub.add_parser("launch", help="open an app on the TV by package name")
    s.add_argument("package")
    s.set_defaults(fn=cmd_launch)
    s = sub.add_parser("apps", help="list the TV's apps")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_apps)
    s = sub.add_parser("sync-theme", help="send colours + wallpaper now")
    s.add_argument("--force", action="store_true")
    s.add_argument("--quiet", action="store_true")
    s.set_defaults(fn=cmd_sync)
    s = sub.add_parser("push-widgets", help="send panes/shortcuts from widgets.json")
    s.add_argument("file", nargs="?")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(fn=cmd_push_widgets)
    s = sub.add_parser("push-ai", help="collect AI credits (ai.json) and send them")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(fn=cmd_push_ai)
    s = sub.add_parser("ai", help="voice assistant: list signed-in AIs, ask a test question")
    aisub = s.add_subparsers(dest="ai_cmd", required=True)
    t = aisub.add_parser("providers", help="AIs the TV can use (signed-in CLIs first, then APIs)")
    t.add_argument("--json", action="store_true")
    aisub.add_parser("providers-push", help="send that list to the TV now")
    t = aisub.add_parser("setup", help="choose the AI-usage bar widget whose numbers the TV mirrors")
    t.add_argument("--list", action="store_true", help="only list the widgets found")
    t.add_argument("--json", action="store_true")
    t.add_argument("--use", help="preset(s) to mirror, e.g. omacash or omacash,omarchy-agents")
    t.add_argument("--include", help="only these rows, in this order (ids or names, comma separated)")
    t.add_argument("--keep-manual", action="store_true", help="keep manual entries already in ai.json")
    t.add_argument("--dry-run", action="store_true")
    t.add_argument("--yes", action="store_true", help="no prompt: take the default")
    t = aisub.add_parser("sources", help="list / enable / disable the bar widgets the TV mirrors")
    t.add_argument("action", nargs="?", default="list", choices=["list", "enable", "disable", "only"])
    t.add_argument("ids", nargs="*", help="source ids, e.g. omacash")
    t.add_argument("--json", action="store_true")
    t = aisub.add_parser("ask", help="ask like the TV would, answer streamed here")
    t.add_argument("text", nargs="+")
    t.add_argument("--provider")
    t.add_argument("--lang")
    s.set_defaults(fn=cmd_ai)
    s = sub.add_parser("office", help="GrokBot Office: hire Claude / ChatGPT bots, their spend (Admin API)",
                       description="OmarchyTV 2.20 GrokBot Office. Hired bots are assistant.json entries (mode 600): "
                                   "the key stays on this PC (env:ANTHROPIC_API_KEY / env:OPENAI_API_KEY by default) and is "
                                   "checked with the provider before the bot is saved. Usage needs an admin key.")
    osub = s.add_subparsers(dest="office_cmd", required=True)
    t = osub.add_parser("hire", help="hire a bot: name, --provider claude|chatgpt|gemini|hermes|ollama, --role, --description, --model")
    t.add_argument("name")
    t.add_argument("--provider", required=True, choices=["claude", "chatgpt", "gemini", "hermes", "ollama"])
    t.add_argument("--role")
    t.add_argument("--description")
    t.add_argument("--model")
    t = osub.add_parser("fire", help="remove a hired bot")
    t.add_argument("name")
    t = osub.add_parser("usage", help="this month's spend per provider (Admin API keys only)")
    t.add_argument("--json", action="store_true")
    t = osub.add_parser("show", help="the office JSON the TV gets from this PC")
    t.add_argument("--json", action="store_true")
    t = osub.add_parser("push", help="send it to the paired Android TV now")
    t.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_office)
    s = sub.add_parser("hook", help="Omarchy hooks: add [theme-set post-boot post-update battery-low font-set | all] | "
                                    "remove | list")
    s.add_argument("action", choices=["add", "remove", "list"])
    s.add_argument("events", nargs="*")
    s.set_defaults(fn=cmd_hook)
    s = sub.add_parser("remind", help="a spoken reminder on the TV: remind 10m TEXT | list | cancel ID")
    s.add_argument("when", nargs="?")
    s.add_argument("text", nargs=argparse.REMAINDER)   # the text may look like an option ("--level")
    s.set_defaults(fn=cmd_remind)
    s = sub.add_parser("room", help="a room pane on the TV Home: room post NAME TEXT | clear NAME | list")
    s.add_argument("action", nargs="?", choices=["post", "clear", "list"], default="list")
    s.add_argument("args", nargs="*")
    s.add_argument("--from", dest="source")
    s.add_argument("--quiet", action="store_true")
    s.set_defaults(fn=cmd_room)
    s = sub.add_parser("console", help="a tmux pane or a log of this PC on the TV, read-only (Ctrl+C stops; unencrypted, needs --serve or castServe)")
    s.add_argument("--tmux", help="tmux target, e.g. agents:0.1 (default: this pane)")
    s.add_argument("--file", help="show the end of this log file instead")
    s.add_argument("--serve", action="store_true",
                   help="allow it: the page is plain HTTP on the LAN (unencrypted); \"castServe\": true in config.json does the same")
    s.set_defaults(fn=cmd_console)
    s = sub.add_parser("action", help=argparse.SUPPRESS)
    s.add_argument("id")
    s.add_argument("--confirmed", action="store_true")
    s.set_defaults(fn=cmd_action)
    s = sub.add_parser("session", help="JSON-lines session for the bar widget (also runs as a service)",
                       description="Read JSON lines on stdin, write state on stdout. The bar widget's process "
                                   "owns stdin: when it closes the session ends. For a service (systemd, "
                                   "/dev/null) use --daemon, which ignores EOF and keeps the session up.")
    s.add_argument("--daemon", action="store_true",
                   help="ignore stdin EOF: run until SIGTERM (for systemd, or stdin from /dev/null)")
    s.set_defaults(fn=cmd_session)
    s = sub.add_parser("camera", help="v2.23: this PC's camera and microphone on the TV (an OmarchyTV screen, asked on the TV)")
    s.add_argument("--stop", action="store_true", help="hang up")
    s.add_argument("--no-browser", action="store_true", help="print the page's address instead of opening it")
    s.set_defaults(fn=cmd_camera)
    s = sub.add_parser("cast", help="send a link, file, clipboard, text or the screen to the TV",
                       description="Send to the TV. Routes: Google Cast via catt (any Cast TV) first, the OmarchyTV "
                                   "Link channel for text, screen and as fallback. See docs/CAST.md.")
    s.add_argument("target", nargs="?", help="http(s) link (YouTube too) or a local file")
    s.add_argument("--to", help="Cast device name (catt) or the paired TV's name")
    s.add_argument("--via", choices=["auto", "cast", "link"], default="auto")
    s.add_argument("--kind", choices=list(cast.KINDS), help="override the detected kind")
    s.add_argument("--title")
    s.add_argument("--at", help="start position: 90, 1m30s, 1:30 (also the --seek target)")
    s.add_argument("--clipboard", action="store_true", help="send what is on the clipboard")
    s.add_argument("--text", help="show this text on the TV (OmarchyTV only)")
    s.add_argument("--screen", action="store_true", help="EXPERIMENTAL: mirror the screen (OmarchyTV only, 1-3 s latency; "
                                                        "an unencrypted stream: needs --serve or castServe)")
    s.add_argument("--serve", action="store_true",
                   help="allow UNENCRYPTED serving from this PC (plain HTTP, TV-only, one-time URL): files too big to upload, "
                        "and --screen. Off by default; \"castServe\": true in config.json does the same")
    s.add_argument("--wait", action="store_true", help="follow playback state until it ends")
    s.add_argument("--stop", action="store_true", help="stop what is playing")
    s.add_argument("--control", choices=["play", "pause", "seek"], help="control OmarchyTV playback")
    s.add_argument("--devices", action="store_true", help="list Cast devices and the OmarchyTV cast support")
    s.add_argument("--notify", action="store_true", help="desktop notification with the result")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_cast)
    s = sub.add_parser("agents", help="live AI agent activity for the TV (off by default)",
                       description="list | preview | enable [agent…] | disable | hooks [install|remove]")
    s.add_argument("action", nargs="?", default="list",
                   choices=["list", "preview", "enable", "disable", "hooks", "hook", "approve", "approvals", "permission"])
    s.add_argument("args", nargs="*")
    s.add_argument("--json", action="store_true")
    s.add_argument("--speak", action="store_true", help="approvals on --speak: the TV reads each request aloud (2.22)")
    s.set_defaults(fn=cmd_agents)
    s = sub.add_parser("prompt", help="the TV home prompt user@host (sent with the theme)")
    s.add_argument("action", choices=["set", "show", "clear"])
    s.add_argument("user", nargs="?")
    s.add_argument("host", nargs="?")
    s.add_argument("--now", action="store_true", help="send the theme now")
    s.set_defaults(fn=cmd_prompt)
    s = sub.add_parser("x", help="X API for the TV's Living screensaver (mentions): setup | status | forget")
    s.add_argument("action", choices=["setup", "status", "forget"])
    s.add_argument("--username")
    s.set_defaults(fn=cmd_x)
    s = sub.add_parser("liftoff", help="run a build with a rocket countdown on the TV (alarm if it fails)",
                       description="omarchy-link liftoff -- make release   (no shell; exit code passed through)")
    s.add_argument("--name", help="what the TV shows (default: the command)")
    s.add_argument("command", nargs=argparse.REMAINDER)
    s.set_defaults(fn=cmd_liftoff)
    s = sub.add_parser("desktop", help="install \"Send to TV\" launcher / Open-with entries")
    s.add_argument("--remove", action="store_true")
    s.set_defaults(fn=cmd_desktop)
    s = sub.add_parser("doctor", help="read-only check of pairing, Hyprland config style and TV mode keys")
    s.set_defaults(fn=cmd_doctor)
    s = sub.add_parser("briefing", help="prepare a morning briefing on this PC and push it to the TV's v2.22 Studio")
    s.add_argument("--wake", default="07:30", help="wake time HH:MM (default 07:30)")
    s.add_argument("--title", default="Morning briefing")
    s.add_argument("--note", action="append", default=[], help="add a line under Today (repeatable)")
    s.add_argument("--ai", action="store_true", help="include an AI summary via the configured PC assistant")
    s.add_argument("--show", action="store_true", help="put the briefing on AI LIVE immediately")
    s.add_argument("--dry-run", action="store_true", help="print the JSON payload without sending")
    s.set_defaults(fn=cmd_briefing)
    a = ap.parse_args(argv)
    if not getattr(a, "fn", None):
        ap.print_help()
        return 2
    try:
        cfg = config.load_config()
        return a.fn(a, cfg)
    except link.LinkError as e:
        print(f"omarchy-link: {e}", file=sys.stderr)
        return 1
    except (ValueError, config.UnsafeRuntimeDir, crypto.CryptoUnavailable) as e:   # a refusal, not a crash
        print(f"omarchy-link: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
