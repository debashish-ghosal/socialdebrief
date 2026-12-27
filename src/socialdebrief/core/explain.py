"""Why did this post stand out? Facts first, and every reason is marked as a guess."""

from __future__ import annotations

from collections import Counter
from statistics import quantiles

from . import measure, stats
from .analysis import numbers, times
from .features import MANY_HASHTAGS, format_name, is_weekend, traits
from .measure import Row
from .model import Platform

RARE = 0.2
MAX_GUESSES = 3
MIN_POSTS = 8


def explain(library: dict, platform: Platform, pid: str) -> dict:
    measured = measure.build(library, platform)
    row = measured.find(pid)
    result = {"measure": measured.name, "formula": measured.formula, "basis": measured.basis,
              "post": numbers(row, measured.goal) if row else None, "unusual": [], "guesses": [], "summary": None,
              "caution": "One post never proves a lesson. These are guesses, not causes."}
    if row is None:
        result["summary"] = "There are no results for this post yet."
        return result
    if row.too_new:
        result["summary"] = f"This post was only {row.age} days old at the last export. That is too new to compare."
        return result
    if any(r.id == pid for r in measured.others):
        result["summary"] = (f"Your posts are compared at about {measured.age} days old, and no export caught this one "
                             "at that age. So it can't be compared fairly.")
        return result
    others = [r for r in measured.rows if r.id != pid]
    compared = [r for r in others if r.relative is not None]
    if len(compared) < MIN_POSTS:
        result["summary"] = measured.problem or "There are too few posts to say what is typical for you."
        return result
    if row.relative is None:
        result["summary"] = f"The file doesn't have usable numbers for this post's {measured.name}, so it can't be compared."
        return result
    below = sum(r.relative < row.relative for r in compared)
    result["beats"] = {"posts": below, "of": len(compared)}
    result["summary"] = (
        f"Its {measured.name} was {times(row.relative)} your typical post, higher than {below} of your "
        f"{len(compared)} other posts.")
    if row.reach is not None and measured.goal != "reach":
        result["summary"] += f" It got {times(row.reach)} your typical impressions."
    result["unusual"] = _unusual(row, others, platform)
    result["guesses"] = [f"Possible reason, a guess: {u}" for u in result["unusual"][:MAX_GUESSES]]
    if not result["guesses"]:
        result["guesses_note"] = ("Nothing SocialDebrief can measure was unusual about it. The topic, the timing "
                                  "or chance could all explain it.")
    if not row.post["text"]:
        result["text_note"] = "Its text isn't loaded, so length, links, questions and hashtags weren't checked."
    return result


def _unusual(row: Row, others: list[Row], platform: Platform) -> list[str]:
    """Traits that few of the user's other posts share, rarest first."""
    found: list[tuple[float, str]] = []

    def rare(share: float, posts: int, words: str) -> None:
        if posts >= MIN_POSTS and share <= RARE:
            found.append((share, f"{words}. {round(share * posts)} of your {posts} other posts did that."))

    kinds = Counter(r.post["format"] for r in others if r.post["format"])
    if kind := row.post["format"]:
        total = sum(kinds.values())
        rare(kinds[kind] / total if total else 1, total, f"it is in the {format_name(kind, platform)} format")
    read = [traits(r.post["text"]) for r in others if r.post["text"]]
    if row.post["text"] and read:
        mine, count = traits(row.post["text"]), len(read)
        rare(sum(t.link == mine.link for t in read) / count, count,
             "it has a link in the text" if mine.link else "it has no link in the text")
        rare(sum(t.question == mine.question for t in read) / count, count,
             "it ends with a question" if mine.question else "it doesn't end with a question")
        many = mine.hashtags >= MANY_HASHTAGS
        rare(sum((t.hashtags >= MANY_HASHTAGS) == many for t in read) / count, count,
             f"it has {mine.hashtags} hashtags")
        longer, shorter = sum(t.words >= mine.words for t in read), sum(t.words <= mine.words for t in read)
        if longer < shorter:
            rare(longer / count, count, f"it is long for you, at {mine.words} words")
        else:
            rare(shorter / count, count, f"it is short for you, at {mine.words} words")
    days = [is_weekend(r.post["day"]) for r in others if r.post["day"]]
    if days and row.post["day"]:
        mine_day = is_weekend(row.post["day"])
        rare(sum(d == mine_day for d in days) / len(days), len(days),
             f"it went out on a {'weekend' if mine_day else 'weekday'}")
    if row.impressions:
        found += _mix(row, others, platform)
    return [text for _, text in sorted(found)]


def _mix(row: Row, others: list[Row], platform: Platform) -> list[tuple[float, str]]:
    """A post can stand out for one kind of response, such as comments."""
    found = []
    for name in platform.response_metrics:
        rates = [r.metrics[name] / r.impressions for r in others if name in r.metrics and r.impressions]
        if name not in row.metrics or len(rates) < MIN_POSTS or not stats.median(rates):
            continue
        rate = row.metrics[name] / row.impressions
        if rate > quantiles(rates, n=10, method="inclusive")[-1]:
            share = sum(r >= rate for r in rates) / len(rates)
            label = platform.metric_labels.get(name, name)
            found.append((share, f"it drew unusually many {label} for its reach, "
                                 f"{times(rate / stats.median(rates))} your typical post's share."))
    return found
