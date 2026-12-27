"""What changed since the last export, in at most five lines."""

from __future__ import annotations

from math import log

from . import measure, playbook, records
from .analysis import times
from .merge import match_report
from .model import LIFETIME, Platform

MAX_LINES = 5


def build(library: dict, platform: Platform, report: dict) -> dict:
    """Compare dated results, so growth on an older post is never mistaken for a new post."""
    scope = measure.choose(library)[1]
    dates = sorted({s["exported"] for p in library["posts"].values() for s in p["snapshots"]
                    if s["scope"] == scope and s["exported"]})
    lines: list[dict] = []
    if not dates:
        return {"since": None, "exported": None, "lines": lines}
    latest, before = dates[-1], dates[-2] if len(dates) > 1 else None
    if before:
        lines.append(_new_posts(library, before, latest, scope))
        if line := _surprise(library, platform, before, latest):
            lines.append(line)
    else:
        lines.append({"kind": "first", "posts": [],
                      "text": "This is your first export. The next one will show what changed."})
    counted = [g for g in library["guesses"]
               if g["status"] == records.SETTLED and g["settled_from"] == latest]
    if counted:
        text = records.describe(counted[0]) if len(counted) == 1 else (
            f"{len(counted)} guesses settled, {sum(g['right'] for g in counted)} right.")
        lines.append({"kind": "guesses", "text": text, "posts": [g["post"] for g in counted]})
    found = playbook.suggestions(library, report, latest)
    if found:
        first = playbook.describe(found[0]).rstrip(".")
        more = f" And {len(found) - 1} more." if len(found) > 1 else ""
        lines.append({"kind": "playbook", "text": f"Playbook suggestion: {first}.{more}", "posts": found[0]["posts"]})
    if line := _missing(library, report):
        lines.append(line)
    return {"since": before, "exported": latest, "lines": lines[:MAX_LINES]}


def _new_posts(library: dict, before: str, latest: str, scope: str | None) -> dict:
    fresh, older = [], []
    for pid, post in sorted(library["posts"].items()):
        seen = [s["exported"] for s in post["snapshots"] if s["scope"] == scope]
        if seen and min(seen) == latest:
            (fresh if (post["day"] or "") >= before else older).append(pid)
    text = f"{len(fresh)} new {'post' if len(fresh) == 1 else 'posts'} since {before}."
    if older:
        text += f" {len(older)} older ones were listed for the first time."
    return {"kind": "new", "text": text, "posts": fresh}


def _surprise(library: dict, platform: Platform, before: str, latest: str) -> dict | None:
    """The new post furthest from typical, or the older post that grew the most."""
    measured = measure.build(library, platform)
    new = [r for r in measured.rows if (r.post["day"] or "") >= before and r.relative]
    if new and len(measured.rows) >= records.MIN_TYPICAL:
        top = max(new, key=lambda r: (abs(log(r.relative)), r.id))
        if abs(log(top.relative)) >= log(1.25):
            return {"kind": "surprise", "posts": [top.id], "text": (
                f"Biggest surprise: the post from {top.post['day']} got {times(top.relative)} "
                f"your typical {measured.name}.")}
    grown = []
    for pid, post in library["posts"].items():
        seen = {s["exported"]: s["metrics"].get("impressions") for s in post["snapshots"] if s["scope"] == LIFETIME}
        if seen.get(before) is not None and seen.get(latest) is not None:
            grown.append((seen[latest] - seen[before], pid))
    if not grown or max(grown)[0] <= 0:
        return None
    rise, pid = max(grown)
    return {"kind": "rise", "posts": [pid], "text": (
        f"Biggest rise: the post from {library['posts'][pid]['day']} gained {rise:,.0f} impressions "
        f"since {before}.")}


def _missing(library: dict, report: dict) -> dict | None:
    match = match_report(library)
    if not match["text_loaded"]:
        text = "Post text isn't loaded, so topics, openings and similar posts are missing."
    elif match["uncertain"]:
        text = f"{match['uncertain']} uncertain matches are waiting for you. Review them with: socialdebrief match"
    elif match["rate"] is not None and match["rate"] < 0.9:
        text = f"{1 - match['rate']:.0%} of your posts have no text yet. A newer archive may fix that."
    elif report["too_new"]:
        count = len(report["too_new"])
        text = f"{count} {'post is' if count == 1 else 'posts are'} under 7 days old, so not compared yet."
    else:
        return None
    return {"kind": "missing", "text": text, "posts": report["too_new"] if "under 7 days" in text else []}
