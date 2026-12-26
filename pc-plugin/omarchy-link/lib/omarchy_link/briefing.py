"""PC-side morning briefing builder for OmarchyTV's existing v2.22 Studio briefing (/v1/briefing)."""
from __future__ import annotations

import datetime as dt
import json
from typing import Any, Callable


def build_payload(
    *,
    title: str = "Morning briefing",
    wake: str = "07:30",
    notes: list[str] | None = None,
    pc_stats: dict[str, Any] | None = None,
    ai_summary: str | None = None,
    today: dt.date | None = None,
) -> dict[str, Any]:
    """Build a v2.22 Studio /v1/briefing payload with structured sections and a read-aloud script."""
    day = today or dt.date.today()
    sections: list[dict[str, Any]] = []
    spoken: list[str] = [f"Good morning. Here is your briefing for {day.strftime('%A, %B %d')}."]

    if ai_summary and ai_summary.strip():
        lines = [ln.strip()[:120] for ln in ai_summary.strip().splitlines() if ln.strip()][:6]
        if lines:
            sections.append({"heading": "Summary", "lines": lines})
            spoken.append(" ".join(lines[:3]))

    if pc_stats:
        sys_lines = []
        if "cpu" in pc_stats:
            sys_lines.append(f"PC CPU {pc_stats['cpu']}%")
        if "ram" in pc_stats:
            sys_lines.append(f"PC RAM {pc_stats['ram']}%")
        deploys = pc_stats.get("deploys") or []
        for d in deploys[:4]:
            if isinstance(d, dict) and d.get("name"):
                sys_lines.append(f"{d['name']}: {d.get('status', 'ok')}")
        if sys_lines:
            sections.append({"heading": "Overnight & PC", "lines": sys_lines[:6]})
            spoken.append("Overnight status: " + ", ".join(sys_lines[:3]) + ".")

    clean_notes = [n.strip()[:120] for n in (notes or []) if n and n.strip()][:6]
    if clean_notes:
        sections.append({"heading": "Today", "lines": clean_notes})
        spoken.append("On your list: " + "; ".join(clean_notes[:3]) + ".")

    if not sections:
        sections.append({"heading": "Today", "lines": [day.strftime("%A, %d %B %Y"), "All systems nominal."]})
        spoken.append("All systems nominal.")

    return {
        "title": title[:60],
        "wake": wake,
        "sections": sections,
        "speak": " ".join(spoken)[:1200],
    }


def push(
    client: Any,
    payload: dict[str, Any],
    *,
    show: bool = False,
) -> dict[str, Any]:
    """Push a prepared briefing to the TV's existing v2.22 /v1/briefing endpoint."""
    res = client.request("PUT", "/v1/briefing", payload)
    if show:
        client.request("POST", "/v1/briefing/show", {})
    return res if isinstance(res, dict) else {"ok": True}


def cmd_briefing(
    args: list[str],
    *,
    client_fn: Callable[[], Any],
    stats_fn: Callable[[], dict[str, Any]] | None = None,
    ai_fn: Callable[[str], str] | None = None,
) -> int:
    wake = "07:30"
    title = "Morning briefing"
    notes: list[str] = []
    show = False
    use_ai = False
    dry_run = False
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--wake" and i + 1 < len(args):
            wake = args[i + 1]; i += 2
        elif a == "--title" and i + 1 < len(args):
            title = args[i + 1]; i += 2
        elif a == "--note" and i + 1 < len(args):
            notes.append(args[i + 1]); i += 2
        elif a == "--show":
            show = True; i += 1
        elif a == "--ai":
            use_ai = True; i += 1
        elif a == "--dry-run":
            dry_run = True; i += 1
        else:
            notes.append(a); i += 1

    st = stats_fn() if stats_fn else None
    summary = None
    if use_ai and ai_fn:
        prompt = f"Write 3 short bullet lines (no markdown) for a morning TV briefing. Notes: {notes}. Stats: {st}."
        try:
            summary = ai_fn(prompt)
        except Exception:
            summary = None

    payload = build_payload(title=title, wake=wake, notes=notes, pc_stats=st, ai_summary=summary)
    if dry_run:
        print(json.dumps(payload, indent=2))
        return 0
    push(client_fn(), payload, show=show)
    print(f"Briefing scheduled for {wake}" + (" and shown on AI LIVE." if show else "."))
    return 0
