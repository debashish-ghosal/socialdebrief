"""Merge exports into one history and join metrics to text."""

from __future__ import annotations

import hashlib
import re
from collections import defaultdict
from datetime import date, timedelta
from itertools import combinations

from .errors import SocialDebriefError
from .model import Batch, Platform, Record

MIN_SLUG_WORDS = 3
MIN_SAME_TEXT = 20
BY_TIME = "created time"


def words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def add_batch(library: dict, batch: Batch) -> dict:
    """Add one file. Loading the same file again changes nothing."""
    exported = batch.exported.isoformat() if batch.exported else None
    reading = _reading(batch)
    known = library["loads"].get(batch.digest)
    if known and known["exported"] == exported and known.get("reading", reading) == reading:
        return {"label": batch.label, "new": 0, "updated": 0, "already_loaded": True}
    if known:  # same file with a corrected export date, date order or column
        for post in library["posts"].values():
            post["snapshots"] = [s for s in post["snapshots"] if s["load"] != batch.digest]
    library["loads"][batch.digest] = {
        "label": batch.label, "exported": exported, "scope": batch.scope,
        "top_only": batch.top_only, "has_text": batch.has_text,
        "has_metrics": batch.has_metrics, "posts": len(batch.records), "reading": reading, "rows": [],
    }
    before = known.get("rows", []) if known and known.get("reading") != reading else []
    corrected = len(before) == len(batch.records)
    index = {alias: pid for pid, post in library["posts"].items() for alias in post["aliases"]}
    new = updated = 0
    for at, record in enumerate(batch.records):
        if corrected and before:
            pid = resolve(library, before[at])
            _correct(library["posts"][pid], record)
            index |= dict.fromkeys(record.aliases, pid)
        found = sorted({index[a] for a in record.aliases if a in index})
        if found:
            pid = found[0]
            for other in found[1:]:
                merge_posts(library, pid, other, "id")
            updated += 1
        else:
            pid = f"{library['platform']}:post:{library['next_id']:06d}"
            library["next_id"] += 1
            library["posts"][pid] = {
                "aliases": [], "created": None, "day": None, "text": None, "text_from": None,
                "link": None, "format": None, "repost": False, "slug": [], "loads": [],
                "matched_by": [], "former_ids": [], "snapshots": [],
            }
            new += 1
        _update(library["posts"][pid], record, batch, exported)
        for alias in library["posts"][pid]["aliases"]:
            index[alias] = pid
        library["loads"][batch.digest]["rows"].append(pid)
    return {"label": batch.label, "new": new, "updated": updated, "already_loaded": False}


def _reading(batch: Batch) -> str:
    """What the file was read as. It changes when the user corrects a column or the date order."""
    return hashlib.sha256(repr([(r.aliases, r.day, r.text, r.format, sorted(r.metrics.items()))
                                for r in batch.records]).encode()).hexdigest()[:16]


def _correct(post: dict, record: Record) -> None:
    """Read again after a correction, so the new reading replaces the old one instead of adding a post."""
    post["aliases"] = [a for a in post["aliases"] if ":row:" not in a]
    for name in ("day", "format"):
        if getattr(record, name) is not None:
            post[name] = getattr(record, name)


def _update(post: dict, record: Record, batch: Batch, exported: str | None) -> None:
    post["aliases"] = sorted({*post["aliases"], *record.aliases})
    post["loads"] = sorted({*post["loads"], batch.digest})
    for name in ("created", "day", "link", "format"):
        if post[name] is None:
            post[name] = getattr(record, name)
    post["repost"] = post["repost"] or record.repost
    post["slug"] = post["slug"] or list(record.slug)
    if record.text is not None and (post["text"] is None or record.text):
        post["text"], post["text_from"] = record.text, batch.label
    if record.metrics:
        post["snapshots"] = [s for s in post["snapshots"] if s["load"] != batch.digest]
        post["snapshots"].append({
            "exported": exported, "scope": batch.scope, "load": batch.digest,
            "metrics": dict(record.metrics),
        })
        _sort_snapshots(post)


def _sort_snapshots(post: dict) -> None:
    post["snapshots"].sort(key=lambda s: (s["exported"] or "", s["load"]))


def merge_posts(library: dict, keep: str, drop: str, method: str) -> str:
    """Join two entries for the same post. The older permanent ID always survives."""
    keep, drop = sorted((keep, drop))
    posts = library["posts"]
    a, b = posts[keep], posts.pop(drop)
    for name in ("aliases", "loads", "matched_by"):
        a[name] = sorted({*a[name], *b[name]})
    a["matched_by"] = sorted({*a["matched_by"], method})
    a["former_ids"] = sorted({*a["former_ids"], *b["former_ids"], drop})
    for name in ("created", "day", "link", "format"):
        a[name] = a[name] if a[name] is not None else b[name]
    if a["text"] is None or (not a["text"] and b["text"]):
        a["text"], a["text_from"] = b["text"], b["text_from"]
    a["repost"] = a["repost"] or b["repost"]
    a["slug"] = a["slug"] or b["slug"]
    a["snapshots"] += b["snapshots"]
    _sort_snapshots(a)
    pairs = {tuple(sorted(keep if i == drop else i for i in pair)) for pair in library["rejected"]}
    library["rejected"] = sorted(list(p) for p in pairs if p[0] != p[1])
    return keep


def resolve(library: dict, pid: str) -> str:
    if pid in library["posts"]:
        return pid
    for current, post in library["posts"].items():
        if pid in post["former_ids"]:
            return current
    raise SocialDebriefError(f"There is no post called {pid}.")


def _kinds(post: dict) -> dict[str, set[str]]:
    kinds = defaultdict(set)
    for alias in post["aliases"]:
        kinds[alias.split(":")[1]].add(alias)
    return kinds


def _could_be_same(a: dict, b: dict) -> bool:
    if set(a["loads"]) & set(b["loads"]):
        return False  # one file lists them as two posts
    first, second = _kinds(a), _kinds(b)
    # Two different IDs of the same kind are two different posts.
    return not any(first[k] and second[k] and not first[k] & second[k] for k in first.keys() & second.keys())


def _compare(a: dict, b: dict, platform: Platform) -> tuple[str | None, bool]:
    """Return how two posts match, and whether we can be sure."""
    if a["created"] is not None and b["created"] is not None:
        gap = abs(a["created"] - b["created"])
        if gap <= platform.same_moment:
            return BY_TIME, True
        if gap <= platform.maybe_moment:
            return "close created time", False
    for one, two in ((a, b), (b, a)):
        slug = one["slug"]
        if len(slug) >= MIN_SLUG_WORDS and two["text"] and words(two["text"])[: len(slug)] == slug:
            return "date and opening words", True
    timed = a["created"] is not None and b["created"] is not None
    if a["text"] and b["text"] and not timed:
        first, second = " ".join(words(a["text"])), " ".join(words(b["text"]))
        if first == second and len(first) >= MIN_SAME_TEXT:
            return "date and text", True
        return None, False
    return None, False


def link(library: dict, platform: Platform) -> int:
    """Join entries that are the same post. Anything unsure is listed for the user."""
    posts = library["posts"]
    by_day = defaultdict(list)
    for pid, post in posts.items():
        if post["day"]:
            by_day[post["day"]].append(pid)

    rejected = {tuple(p) for p in library["rejected"]}
    sure, unsure = [], []
    for day, here in sorted(by_day.items()):
        following = by_day.get((date.fromisoformat(day) + timedelta(days=1)).isoformat(), [])
        pairs = list(combinations(sorted(here), 2)) + [(a, b) for a in here for b in following]
        for a, b in pairs:
            pair = tuple(sorted((a, b)))
            if pair in rejected or not _could_be_same(posts[a], posts[b]):
                continue
            method, certain = _compare(posts[a], posts[b], platform)
            if method:
                (sure if certain else unsure).append((*pair, method))

    # A match counts only if neither post has a second candidate. The exact time goes first, so two
    # posts that open with the same words on one day don't block each other.
    joined = 0
    done, unclear = set(), set()
    for by_time in (True, False):
        step = [s for s in sure if (s[2] == BY_TIME) == by_time and not {s[0], s[1]} & (done | unclear)]
        count = defaultdict(int)
        for a, b, _ in step:
            count[a] += 1
            count[b] += 1
        for a, b, method in step:
            if count[a] == count[b] == 1:
                merge_posts(library, a, b, method)
                done |= {a, b}
                joined += 1
            else:
                unclear |= {a, b}
                unsure.append((a, b, f"{method}, more than one candidate"))

    # The only post left on each side for a date is a hint, never an answer.
    for day, here in by_day.items():
        left = [p for p in here if p in posts and p not in done]
        no_text = [p for p in left if posts[p]["text"] is None and posts[p]["snapshots"]]
        no_metrics = [p for p in left if posts[p]["text"] and not posts[p]["snapshots"]]
        if len(no_text) == len(no_metrics) == 1:
            a, b = sorted((no_text[0], no_metrics[0]))
            timed = posts[a]["created"] is not None and posts[b]["created"] is not None
            if not timed and (a, b) not in rejected and _could_be_same(posts[a], posts[b]):
                unsure.append((a, b, "only post left on that date"))

    library["uncertain"] = [
        {"posts": [a, b], "reason": reason}
        for a, b, reason in sorted(set(unsure)) if a not in done and b not in done
    ]
    return joined


def decide(library: dict, platform: Platform, first: str, second: str, same: bool) -> None:
    a, b = sorted((resolve(library, first), resolve(library, second)))
    if a == b:
        raise SocialDebriefError("Those are already the same post.")
    if [a, b] not in [u["posts"] for u in library["uncertain"]]:
        raise SocialDebriefError("Those two posts aren't in the list of uncertain matches.")
    if same:
        merge_posts(library, a, b, "you confirmed")
    else:
        library["rejected"] = sorted([*library["rejected"], [a, b]])
    link(library, platform)


UNCONFIRMED = ("Matching posts to their text hasn't been confirmed on current exports. "
               "Open a few posts and check that the text and the numbers belong together.")


def match_report(library: dict) -> dict:
    """How many posts with metrics also have their text."""
    measured = [p for p in library["posts"].values() if p["snapshots"]]
    has_text_source = any(load["has_text"] for load in library["loads"].values())
    wordless = [p for p in measured if not p["text"] and (p["text"] == "" or p["repost"])]
    matched = [p for p in measured if p["text"]]
    total = len(measured) - len(wordless)
    # Joined means the text and the numbers came from different files, so a match could be wrong.
    counted = {s["load"] for p in measured for s in p["snapshots"]}
    joined = any(load["has_text"] and key not in counted for key, load in library["loads"].items())
    return {
        "posts_with_metrics": len(measured),
        "matched_to_text": len(matched),
        "without_words": len(wordless),
        "text_only": sum(1 for p in library["posts"].values() if not p["snapshots"]),
        "uncertain": len(library["uncertain"]),
        "rate": round(len(matched) / total, 3) if has_text_source and total else None,
        "text_loaded": has_text_source,
        "note": UNCONFIRMED if joined and matched and not library["demo"] else None,
    }
