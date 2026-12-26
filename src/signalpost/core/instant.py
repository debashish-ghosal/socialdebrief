"""Instant start: best, weakest and quiet winner posts from one metrics file."""

from __future__ import annotations

from datetime import date
from statistics import median, quantiles

from .model import LIFETIME, Platform

SETTLED_DAYS = 7
SHOW = 3
MIN_FOR_QUIET = 8
REQUIRED = ("reactions", "comments")


def _choose(library: dict) -> tuple[dict[str, dict], str | None, dict]:
    """One result per post, all of the same kind. Lifetime and date-range totals never mix."""
    chosen = {}
    for pid, post in library["posts"].items():
        lifetime = [s for s in post["snapshots"] if s["scope"] == LIFETIME]
        if lifetime:
            chosen[pid] = lifetime[-1]
    if chosen:
        return chosen, LIFETIME, {}
    ranges = [(v["exported"], k) for k, v in library["loads"].items() if v["has_metrics"] and v["posts"]]
    if not ranges:
        return {}, None, {}
    newest = max(ranges)[1]  # two date ranges can't be compared either
    for pid, post in library["posts"].items():
        for snapshot in post["snapshots"]:
            if snapshot["load"] == newest:
                chosen[pid] = snapshot
    return chosen, library["loads"][newest]["scope"], library["loads"][newest]


def _rate_parts(chosen: dict[str, dict], platform: Platform) -> tuple[str, ...]:
    """Use only the parts every rated post has, so posts are compared like for like."""
    rated = [s["metrics"] for s in chosen.values() if all(m in s["metrics"] for m in REQUIRED)]
    if rated:
        return REQUIRED + tuple(
            m for m in platform.response_metrics if m not in REQUIRED and all(m in r for r in rated))
    if any("engagements" in s["metrics"] for s in chosen.values()):
        return ("engagements",)
    return ()


def build(library: dict, platform: Platform) -> dict:
    chosen, scope, load = _choose(library)
    parts = _rate_parts(chosen, platform)
    rows, too_new = [], []
    for pid, snapshot in sorted(chosen.items()):
        post, metrics = library["posts"][pid], snapshot["metrics"]
        impressions = metrics.get("impressions")
        age = None
        if post["day"] and snapshot["exported"]:
            age = (date.fromisoformat(snapshot["exported"]) - date.fromisoformat(post["day"])).days
        rate = None
        if parts and impressions and all(p in metrics for p in parts):
            rate = sum(metrics[p] for p in parts) / impressions
        opening = next((line.strip() for line in (post["text"] or "").splitlines() if line.strip()), None)
        row = {
            "id": pid, "day": post["day"],
            # Demo links are made up, but could still lead to a stranger's real post.
            "link": None if library["demo"] else post["link"],
            "opening": opening[:90] if opening else None, "impressions": impressions,
            "engagement_rate": round(rate, 5) if rate is not None else None, "age_days": age,
        }
        (too_new if age is not None and age < SETTLED_DAYS else rows).append(row)

    ranked = sorted((r for r in rows if r["impressions"] is not None),
                    key=lambda r: (-r["impressions"], r["id"]))
    rated = [r for r in ranked if r["engagement_rate"] is not None]
    top_only = bool(load.get("top_only"))
    show = min(SHOW, len(ranked) if top_only else len(ranked) // 2)
    typical = median(r["impressions"] for r in ranked) if ranked else None
    typical_rate = median(r["engagement_rate"] for r in rated) if rated else None
    quiet = []
    if len(rated) >= MIN_FOR_QUIET:
        high = quantiles((r["engagement_rate"] for r in rated), n=4, method="inclusive")[2]
        quiet = [r for r in rated if r["impressions"] < typical and r["engagement_rate"] >= high
                 and r["engagement_rate"] > typical_rate]
        quiet.sort(key=lambda r: (-r["engagement_rate"], r["id"]))
    labels = platform.metric_labels
    return {
        "scope": scope, "top_only": top_only,
        "posts_compared": len(ranked), "too_new": len(too_new),
        "posts_without_impressions": len(rows) - len(ranked),
        "typical_impressions": typical,
        "typical_engagement_rate": typical_rate, "posts_with_rate": len(rated),
        "engagement_rate_formula":
            f"({' + '.join(labels.get(p, p) for p in parts)}) / impressions" if parts else None,
        "best": ranked[:show],
        "weakest": None if top_only else ranked[::-1][:show],
        "quiet_winners": quiet[:SHOW],
    }
