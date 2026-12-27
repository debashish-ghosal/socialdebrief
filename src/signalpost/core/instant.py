"""Instant start: best, weakest and quiet winner posts from one metrics file."""

from __future__ import annotations

from statistics import median, quantiles

from .measure import SETTLED_DAYS, age_of, choose, rate_parts
from .model import Platform

SHOW = 3
MIN_FOR_QUIET = 8


def build(library: dict, platform: Platform) -> dict:
    chosen, scope, load = choose(library)
    parts = rate_parts(chosen, platform)
    rows, too_new = [], []
    for pid, snapshot in sorted(chosen.items()):
        post, metrics = library["posts"][pid], snapshot["metrics"]
        impressions = metrics.get("impressions")
        age = age_of(post, snapshot["exported"])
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
