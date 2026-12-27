"""Made-up histories for the analysis tests, built directly instead of through files."""

import random
from datetime import date, timedelta
from math import exp

from socialdebrief.core import store

START = date(2025, 1, 6)


def history(count=80, seed=1, growth=0.0, spread=0.8, text=None, boost=None, kind=None, every=3, exported=None):
    """Posts whose impressions vary at random. boost(i) multiplies the reactions of post i."""
    pick = random.Random(seed)
    library = store.empty("linkedin", "default")
    last = START + timedelta(days=every * (count - 1))
    exported = exported or (last + timedelta(days=30)).isoformat()
    library["loads"]["one"] = {"label": "Made up", "exported": exported, "scope": "lifetime", "top_only": False,
                               "has_text": True, "has_metrics": True, "posts": count}
    for i in range(count):
        seen = round(5000 * exp(pick.gauss(0, spread) + growth * i / count))
        reactions = round(seen * 0.05 * exp(pick.gauss(0, spread * 0.7)) * (boost(i) if boost else 1))
        pid = f"linkedin:post:{i + 1:06d}"
        library["posts"][pid] = {
            "aliases": [f"linkedin:activity:{7100000000000000000 + i}"], "created": None,
            "day": (START + timedelta(days=every * i)).isoformat(),
            "text": text(i) if text else f"Plain words for post number {i}", "text_from": "Made up",
            "link": f"https://www.linkedin.com/feed/update/urn:li:activity:{7100000000000000000 + i}",
            "format": kind(i) if kind else None, "repost": False, "slug": [], "loads": ["one"], "matched_by": [],
            "former_ids": [], "snapshots": [snapshot(exported, seen, reactions)]}
    library["next_id"] = count + 1
    return library


def snapshot(exported, seen, reactions, load="one"):
    return {"exported": exported, "scope": "lifetime", "load": load,
            "metrics": {"impressions": seen, "reactions": reactions, "comments": round(reactions * 0.2)}}


def linked(i, step=3):
    return f"Words about work {i}" + (" https://example.com/a" if i % step == 0 else "")


def exported_monthly(count=80, caught=50):
    """The first posts also have a result from when they were 28 days old. The rest were never caught at that age."""
    library = history(count, every=2)
    for post in list(library["posts"].values())[:caught]:
        day, now = date.fromisoformat(post["day"]), post["snapshots"][0]["metrics"]
        post["snapshots"].insert(0, snapshot((day + timedelta(days=28)).isoformat(),
                                             max(1, now["impressions"] // 2), now["reactions"] // 2, "older"))
    return library
