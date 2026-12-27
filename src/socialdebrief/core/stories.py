"""What the user's posts say about them, one plain sentence each.

Most stories are facts about past posts, so they need no test. Any story that says something works
comes from a tested pattern, and carries its label and range.
"""

from __future__ import annotations

from statistics import quantiles

from .analysis import NOT_SUPPORTED, range_text, times
from .measure import Measured, Row
from .view import opening

MIN_POSTS = 20  # shares and top tens mean little below this
TOP = 10
LAST = 10


def _numbers(rows: list[Row]) -> str:
    return ",".join(str(int(r.id.rsplit(":", 1)[1])) for r in rows)


def _story(key: str, big: str, headline: str, detail: str, action: str, to: str = "posts",
           query: dict | None = None, visual: dict | None = None) -> dict:
    return {"key": key, "big": big, "headline": headline, "detail": detail, "action": action, "view": to,
            "query": query or {}, "visual": visual}


def _title(row: Row, text: bool) -> str:
    words = opening(row.post["text"], 70) if text else None
    return f'"{words}"' if words else f"Your post from {row.post['day']}"


def _half(rows: list[Row], amount) -> list[Row]:
    """The fewest posts that together hold half of the total."""
    ranked, total, kept, seen = sorted(rows, key=lambda r: (-amount(r), r.id)), sum(map(amount, rows)), [], 0
    for row in ranked:
        kept.append(row)
        seen += amount(row)
        if seen * 2 >= total:
            break
    return kept


def _habit(report: dict, measured: Measured) -> dict | None:
    """The strongest finding, set beside how often the user does it."""
    entry = next((p for p in report["patterns"] if p["key"] in report["findings"][:1]), None)
    if not entry or entry["effect"] is None:
        return None
    a, b = entry["with"], entry["without"]
    helps, does = entry["effect"] > 1, set(a["ids"])
    dated = sorted((r for r in measured.rows if r.post["day"] and r.id in does | set(b["ids"])),
                   key=lambda r: (r.post["day"], r.id))
    recent = sum(r.id in does for r in dated[-LAST:])
    total = a["posts"] + b["posts"]
    missed = b["posts"] if helps else a["posts"]
    advice = "Try it in your next one." if helps else "Try leaving it out of your next one."
    reach = entry["reach"] or {}
    low, high = reach.get("low"), reach.get("high")
    # Never tell people to drop what gets them seen, or to add what hides them, without saying so.
    if (helps and high and high < 1) or (not helps and low and low > 1):
        advice = f"But they get {times(reach['effect'])} the reach, so choose by what you want: views or responses."
    return _story(
        "habit", entry["effect_text"],
        f"Your posts {a['which']} get {entry['effect_text']} the {measured.name} of the rest.",
        (f"You left it out of {missed} of {total} posts. " if helps else f"You did it in {missed} of {total} posts. ")
        + f"{entry['label']}, and plausibly {range_text(entry)}. A pattern in your past posts, not proof.",
        f"{recent} of your last {min(LAST, len(dated))} posts did this. {advice}",
        "patterns", {"pattern": entry["key"]},
        {"kind": "pair", "label": entry["label"], "bars": [
            {"name": a["which"], "value": a["typical_value"], "text": a["value_text"], "posts": a["posts"]},
            {"name": b["which"], "value": b["typical_value"], "text": b["value_text"], "posts": b["posts"]}]})


def build(measured: Measured, report: dict, summary: dict, text: bool) -> list[dict]:
    """Strongest and most useful first. An empty list means there is honestly nothing to say yet."""
    rows = [r for r in measured.rows if r.impressions]
    found = [_habit(report, measured)]
    if summary["quiet_winners"]:
        winner = summary["quiet_winners"][0]
        rate, seen, row = winner["engagement_rate_text"], winner["impressions"], measured.find(winner["id"])
        found.append(_story(
            "gem", rate, f"One of your best-received posts was shown only {seen:,.0f} times.",
            f"{_title(row, text)} got a {rate} engagement rate. Your typical post gets "
            f"{summary['typical_engagement_rate_text']}.",
            "The idea landed and few people saw it. Consider telling it again.", query={"posts": _numbers([row])}))
    # "Half of all your impressions" is about every post at its newest total, not only those compared.
    totals = [r for r in measured.totals if r.impressions]
    if len(totals) >= MIN_POSTS and not measured.top_only:
        found += [_few(totals), _followers(totals), _mismatch(rows, measured), _ordinary(totals)]
    calm = [p for p in report["patterns"] if p["status"] == NOT_SUPPORTED and not p["key"].startswith("format")]
    tested = sum(p["p"] is not None and not p["key"].startswith("format") for p in report["patterns"])
    if len(calm) > 1:
        names = ", ".join(p["name"] for p in calm)
        found.append(_story(
            "calm", f"{len(calm)} of {tested}", f"{len(calm)} common writing choices make no big difference for you.",
            f"{names}. For each one, a gap as large as 1.5x in {measured.name} is unlikely.",
            "Stop worrying about these.", "patterns"))
    # When a tiny share of posts carries everything, that matters more than any single post.
    found.sort(key=lambda s: 0 if s and s["key"] == "habit" else 1 if s and s["key"] == "few"
               and s["visual"]["part"] * 10 < s["visual"]["whole"] else 2)
    return [s for s in found if s]


def _few(rows: list[Row]) -> dict | None:
    half = _half(rows, lambda r: r.impressions)
    if len(half) * 3 > len(rows):
        return None
    return _story(
        "few", f"{len(half)} of {len(rows)}", f"Just {len(half)} of your {len(rows)} posts brought half of all your impressions.",
        f"The biggest one alone brought {half[0].impressions / sum(r.impressions for r in rows):.0%}. "
        "A few posts carry the rest, so one quiet post is normal.",
        "See the posts that carried you.", query={"posts": _numbers(half)},
        visual={"kind": "share", "part": len(half), "whole": len(rows)})


def _followers(totals: list[Row]) -> dict | None:
    rows = [r for r in totals if "followers_gained" in r.metrics]
    total = sum(r.metrics["followers_gained"] for r in rows)
    if len(rows) < MIN_POSTS or total < MIN_POSTS:
        return None
    half = _half(rows, lambda r: r.metrics["followers_gained"])
    if len(half) < 3 or len(half) * 3 > len(rows):
        return None
    seen = {r.id for r in sorted(rows, key=lambda r: (-r.impressions, r.id))[:len(half)]}
    both = sum(r.id in seen for r in half)
    return _story(
        "followers", f"{len(half)} posts", f"{len(half)} posts brought half of your {total:,.0f} new followers.",
        f"{f'Only {both}' if both else 'None'} of them are also among your {len(half)} most seen posts. Being seen and being followed "
        "aren't the same thing." if both * 2 <= len(half) else
        f"{both} of them are also among your {len(half)} most seen posts, so reach and followers mostly came together.",
        "See what made people follow you.", query={"posts": _numbers(half)},
        visual={"kind": "share", "part": len(half), "whole": len(rows)})


def _mismatch(rows: list[Row], measured: Measured) -> dict | None:
    rated = [r for r in rows if r.value is not None]
    if measured.goal == "reach" or len(rated) < 3 * TOP:
        return None
    seen = sorted(rated, key=lambda r: (-r.impressions, r.id))[:TOP]
    liked = {r.id for r in sorted(rated, key=lambda r: (-r.value, r.id))[:TOP]}
    both = sum(r.id in liked for r in seen)
    if both > 3:
        return None
    count = "None" if not both else f"Only {both}"
    return _story(
        "mismatch", f"{both} of {TOP}", f"{count} of your {TOP} most seen posts {'is' if both == 1 else 'are'} "
        f"among your {TOP} best by {measured.name}.",
        "The posts that travel and the posts that land are mostly different ones. Judging by impressions alone "
        "would hide your best work.",
        "See your most seen posts.", query={"posts": _numbers(seen)})


def _ordinary(rows: list[Row]) -> dict:
    low, _, high = quantiles((r.impressions for r in rows), n=4, method="inclusive")
    great = quantiles((r.impressions for r in rows), n=10, method="inclusive")[8]
    return _story(
        "ordinary", f"{low:,.0f} to {high:,.0f}", f"An ordinary post of yours gets {low:,.0f} to {high:,.0f} impressions.",
        f"Half of your posts land in that range, so a number inside it is not a flop. About 1 in 10 passes {great:,.0f}.",
        "See every month.", "trends")
