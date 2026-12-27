"""The dashboard's tiles and trends. Each tile leads to the posts or patterns behind it."""

from __future__ import annotations

from collections import defaultdict
from statistics import median

from . import playbook, view
from .analysis import range_text, times, value_text
from .features import format_name
from .measure import Measured, Row
from .merge import match_report
from .model import Platform


def _number(pid: str) -> str:
    return str(int(pid.rsplit(":", 1)[1]))


def _tile(key: str, title: str, value: str, note: str, to: str, query: dict | None = None,
          visual: dict | None = None) -> dict:
    return {"key": key, "title": title, "value": value, "note": note, "view": to, "query": query or {},
            "visual": visual}


def _name(row: Row) -> str:
    return view.opening(row.post["text"], 60) or f"The post from {row.post['day']}"


def months(rows: list[Row]) -> list[dict]:
    """Posts and typical impressions by month. Months without a post are listed with none."""
    groups = defaultdict(list)
    for row in rows:
        if row.post["day"] and row.impressions is not None:
            groups[row.post["day"][:7]].append(row.impressions)
    if not groups:
        return []
    found, now, last = [], min(groups), max(groups)
    while now <= last:
        seen = groups.get(now, [])
        found.append({"month": now, "posts": len(seen), "impressions": sum(seen),
                      "typical_impressions": median(seen) if seen else None})
        year, month = map(int, now.split("-"))
        now = f"{year + month // 12}-{month % 12 + 1:02d}"
    return found


def formats(measured: Measured, platform: Platform) -> list[dict]:
    groups = defaultdict(list)
    for row in measured.rows:
        if row.post["format"] and row.value is not None:
            groups[row.post["format"]].append(row.value)
    return [{"format": kind, "name": format_name(kind, platform), "posts": len(v), "typical_value": median(v),
             "value_text": value_text(median(v), measured.goal)}
            for kind, v in sorted(groups.items(), key=lambda g: (-len(g[1]), g[0]))]


def typical_metrics(rows: list[Row]) -> dict[str, dict]:
    """The user's typical count for each metric, to set beside a single post."""
    groups = defaultdict(list)
    for row in rows:
        for name, count in row.metrics.items():
            groups[name].append(count)
    return {name: {"typical": median(v), "posts": len(v)} for name, v in sorted(groups.items())}


def tiles(library: dict, platform: Platform, measured: Measured, report: dict, summary: dict,
          suggestions: list[dict]) -> list[dict]:
    rows = [*measured.totals, *measured.too_new]
    listed = "top posts in your file" if measured.top_only else "posts"
    found = []
    seen = [r for r in rows if r.impressions is not None]
    if seen:
        found.append(_tile("impressions", "Total impressions", f"{sum(r.impressions for r in seen):,.0f}",
                           f"Across {len(seen)} {listed}", "trends", None,
                           {"kind": "columns", "values": [m["impressions"] for m in months(rows)]}))
    gained = [r for r in rows if "followers_gained" in r.metrics]
    if gained:
        found.append(_tile("followers", "Followers gained", f"{sum(r.metrics['followers_gained'] for r in gained):,.0f}",
                           f"From {len(gained)} {listed}. See which brought them", "posts",
                           {"sort": "followers_gained"}))
    top = next((p for p in report["patterns"] if p["key"] in report["findings"][:1]), None)
    if top:
        found.append(_tile("working", "What's working" if top["effect"] > 1 else "What's holding back", top["effect_text"],
                           f"{top['label']}: posts {top['with']['which']}. Plausibly {range_text(top)}",
                           "patterns", {"pattern": top["key"]},
                           {"kind": "range", "effect": top["effect"], "low": top["low"], "high": top["high"]}))
    else:
        found.append(_tile("working", "What's working", "Nothing clear yet",
                           report["patterns_off"] or "See what was tested", "patterns"))
    ranked = sorted((r for r in measured.rows if r.relative is not None), key=lambda r: (-r.relative, r.id))
    if ranked:
        best = ranked[0]
        found.append(_tile("best", "Best post", times(best.relative),
                           f"your typical {measured.name}. {_name(best)}", "posts", {"posts": _number(best.id)}))
    if summary["quiet_winners"]:
        winner = summary["quiet_winners"][0]  # always by engagement rate, whatever the goal
        quiet = measured.find(winner["id"])
        found.append(_tile("quiet", "Quiet winner", winner["engagement_rate_text"],
                           f"engagement rate from only {winner['impressions']:,.0f} impressions. {_name(quiet)}",
                           "posts", {"posts": _number(quiet.id)}))
    talked = max((r for r in rows if r.metrics.get("comments")), key=lambda r: (r.metrics["comments"], r.id), default=None)
    if talked:
        found.append(_tile("discussed", "Most discussed", f"{talked.metrics['comments']:,.0f} comments",
                           _name(talked), "posts", {"posts": _number(talked.id)}))
    mix = formats(measured, platform)
    if len(mix) > 1:
        found.append(_tile("formats", "Format you use most", mix[0]["name"].capitalize(),
                           f"{mix[0]['posts']} of {sum(m['posts'] for m in mix)} posts", "patterns", {"pattern": "format"},
                           {"kind": "mix", "parts": [{"name": m["name"], "posts": m["posts"]} for m in mix]}))
    waiting = match_report(library)["uncertain"]
    if suggestions:
        found.append(_tile("playbook", "Playbook ideas waiting", str(len(suggestions)),
                           f"{suggestions[0]['title']}: {suggestions[0]['to']}", "playbook"))
    elif waiting:
        found.append(_tile("matches", "Matches to check", str(waiting), "Run socialdebrief match to settle them", "posts"))
    return found
