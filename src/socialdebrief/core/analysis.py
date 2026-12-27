"""What's working: compare groups of the user's own posts and label the evidence."""

from __future__ import annotations

from math import isfinite

from . import measure, stats
from .features import Pattern, patterns
from .measure import Measured, Row
from .model import Platform

CAUTION = "This is a pattern in your past posts, not proof of what caused it."
MAX_FINDINGS = 3
STATUS = {stats.LIKELY: "Supported", stats.WEAK: "Leaning"}
UNTESTED, NOT_SUPPORTED = "Untested", "Not supported so far"


def times(value: float) -> str:
    return f"{value:.2f}x" if value < 0.995 else f"{value:.1f}x"


def value_text(number: float | None, goal: str) -> str:
    if number is None:
        return "not available"
    return f"{number:,.0f}" if goal == "reach" else f"{number:.1%}" if number >= 0.01 else f"{number:.2%}"


def report(library: dict, platform: Platform, goal: str | None = None) -> dict:
    measured = measure.build(library, platform, goal)
    found, why_not = _patterns(measured, library, platform)
    order = {stats.LIKELY: 0, stats.WEAK: 1}
    findings = sorted((p for p in found if p["label"] in order),
                      key=lambda p: (order[p["label"]], p["p_adjusted"], p["key"]))
    return {
        "goal": measured.goal, "measure": measured.name, "formula": measured.formula,
        "typical_value": measured.typical_value(),
        "typical_value_text": value_text(measured.typical_value(), measured.goal),
        "typical_impressions": measured.typical_impressions(),
        "posts_compared": sum(r.relative is not None for r in measured.rows),
        "not_compared": [r.id for r in measured.others], "too_new": [r.id for r in measured.too_new], "basis": measured.basis,
        "comparison": "Each post is compared with your typical post from around the same time.",
        "findings": [p["key"] for p in findings[:MAX_FINDINGS]],
        "patterns": found, "patterns_off": why_not, "caution": CAUTION,
        "next_step": _next_step(found) if found and not findings else None,
        "allowance": f"The labels allow for testing {_tested(found)} patterns at once.",
    }


def _next_step(found: list[dict]) -> str:
    """Something to do when no pattern is clear, so the answer isn't a dead end."""
    short = []
    for entry in found:
        side = min(entry["with"], entry["without"], key=lambda s: s["posts"])
        if 0 < side["posts"] < stats.MIN_GROUP:
            short.append((stats.MIN_GROUP - side["posts"], entry["key"], side))
    if short:
        need, _, side = min(short, key=lambda s: s[:2])
        have = f"{side['posts']} post{'s' if side['posts'] != 1 else ''}"
        return f"Closest to an answer: you have {have} {side['which']}. Write {need} more and it can be tested."
    return ("None of these choices made a clear difference for you, so use the ones you like. "
            "A well-received post that few people saw is a good one to tell again.")


def _tested(found: list[dict]) -> int:
    return sum(p["p_adjusted"] is not None for p in found)


def _patterns(measured: Measured, library: dict, platform: Platform) -> tuple[list[dict], str | None]:
    if measured.top_only:
        return [], ("Your file lists only your top posts. Comparing those hides the posts that did badly, "
                    "so patterns are turned off. Export all your posts to turn them on.")
    if measured.problem:
        return [], measured.problem
    rows = [r for r in measured.rows if r.relative is not None]
    if not rows:
        return [], "There is no post at least 7 days old to compare yet."
    found = [_test(p, rows, measured) for p in patterns(rows, library, platform)]
    tested = [p for p in found if p["p"] is not None]
    for entry, corrected in zip(tested, stats.adjust([p["p"] for p in tested]), strict=True):
        entry["p_adjusted"] = round(corrected, 4)
    for entry in found:
        smaller = min(entry["with"]["posts"], entry["without"]["posts"])
        entry["label"] = stats.label(smaller, entry["effect"], entry["p_adjusted"], entry["low"], entry["high"])
        entry["status"] = _status(entry)
        entry["sentence"] = _sentence(entry, measured)
        entry["reach_sentence"] = reach_text(entry)
        entry["effect_text"] = times(entry["effect"]) if entry["effect"] is not None else None
        entry["range_text"] = range_text(entry)
        for side in ("with", "without"):
            entry[side]["value_text"] = value_text(entry[side]["typical_value"], measured.goal)
    return found, None


def _test(pattern: Pattern, rows: list[Row], measured: Measured) -> dict:
    rows = [r for r in rows if r.id in pattern.member]
    member = [pattern.member[r.id] for r in rows]
    a = [r for r, m in zip(rows, member, strict=True) if m]
    b = [r for r, m in zip(rows, member, strict=True) if not m]
    entry = {
        "key": pattern.key, "name": pattern.name, "measure": measured.name, "basis": measured.basis,
        "with": _group(pattern.has, a), "without": _group(pattern.lacks, b),
        "effect": None, "low": None, "high": None, "p": None, "p_adjusted": None, "reach": None,
        "examples": [], "caution": CAUTION,
    }
    if min(len(a), len(b)) < stats.MIN_GROUP:
        return entry
    entry["p"] = stats.shuffle_test([r.relative for r in rows], member, pattern.key)
    entry.update(_effect([r.relative for r in a], [r.relative for r in b], pattern.key))
    if measured.goal != "reach":
        entry["reach"] = _effect([r.reach for r in a if r.reach is not None],
                                 [r.reach for r in b if r.reach is not None], f"reach:{pattern.key}")
    ranked = sorted(a, key=lambda r: (-r.relative, r.id))
    entry["examples"] = [r.id for r in (ranked[0], ranked[1], ranked[-1])]  # two strongest, one weakest
    return entry


def _group(text: str, rows: list[Row]) -> dict:
    values = [r.value for r in rows]
    return {"which": text, "posts": len(rows), "typical_value": stats.median(values) if values else None,
            "ids": [r.id for r in rows]}


def _effect(a: list[float], b: list[float], seed: str) -> dict:
    effect = stats.ratio(a, b) if a and b else None
    if effect is None:
        return {"effect": None, "low": None, "high": None}
    low, high = stats.ratio_range(a, b, seed)
    return {"effect": round(effect, 3), "low": round(low, 3) if isfinite(low) else None,
            "high": round(high, 3) if isfinite(high) else None}


def _status(entry: dict) -> str:
    if entry["label"] in STATUS:
        return STATUS[entry["label"]]
    if entry["label"] == stats.NOTHING and entry["low"] is not None and entry["high"] is not None \
            and stats.rules_out_large(entry["low"], entry["high"]):
        return NOT_SUPPORTED
    return UNTESTED


def range_text(entry: dict) -> str:
    if entry["low"] is None:
        return "no range could be worked out"
    if entry["high"] is None:
        return f"at least {times(entry['low'])}"
    return f"{times(entry['low'])} to {times(entry['high'])}"


def reach_text(entry: dict) -> str | None:
    """Reach always sits beside the chosen measure, because the two often disagree."""
    reach = entry["reach"]
    if not reach or reach["effect"] is None:
        return None
    return f"Reach: about {times(reach['effect'])}, and plausibly {range_text(reach)}."


def _sentence(entry: dict, measured: Measured) -> str:
    a, b = entry["with"], entry["without"]
    counts = f"Based on {a['posts']} posts against {b['posts']}."
    if entry["label"] == stats.NOT_ENOUGH:
        return f"Not enough posts {a['which']}. {counts} Each side needs at least {stats.MIN_GROUP}."
    if entry["effect"] is None:
        return f"Nothing clear for posts {a['which']}. {counts}"
    about = f"About {times(entry['effect'])}, and plausibly {range_text(entry)}. {counts}"
    if entry["label"] == stats.NOTHING:
        return f"Nothing clear for posts {a['which']}. {about}"
    way = "higher" if entry["effect"] > 1 else "lower"
    return f"{entry['label']}: posts {a['which']} have a {way} {measured.name} than posts {b['which']}. {about}"


def rankings(library: dict, platform: Platform, goal: str | None = None, show: int = 3) -> dict:
    """Best and weakest posts by the user's goal, against their own typical post."""
    measured = measure.build(library, platform, goal)
    rows = sorted((r for r in measured.rows if r.relative is not None), key=lambda r: (-r.relative, r.id))
    count = min(show, len(rows) if measured.top_only else len(rows) // 2)
    return {
        "measure": measured.name, "formula": measured.formula, "posts_compared": len(rows),
        "typical_value": measured.typical_value(), "problem": measured.problem,
        "best": [numbers(r, measured.goal) for r in rows[:count]],
        "weakest": None if measured.top_only else [numbers(r, measured.goal) for r in rows[::-1][:count]],
    }


def numbers(row: Row, goal: str) -> dict:
    """One post's figures, raw and ready to show. Never includes its text."""
    def tidy(value: float | None, places: int) -> float | None:
        return None if value is None else round(value, places)
    return {"id": row.id, "day": row.post["day"], "age_days": row.age, "too_new": row.too_new,
            "impressions": row.impressions, "value": tidy(row.value, 6),
            "times_typical": tidy(row.relative, 3), "reach_times_typical": tidy(row.reach, 3),
            "value_text": value_text(row.value, goal),
            "times_text": times(row.relative) if row.relative is not None else None,
            "reach_times_text": times(row.reach) if row.reach is not None else None}


def myths(report_: dict, platform: Platform) -> list[dict]:
    """Popular advice, answered with the same tests and labels as the patterns."""
    known = {p["key"]: p for p in report_["patterns"]}
    answers = []
    for myth in platform.myths:
        entry = known.get(myth.pattern) if myth.pattern else None
        if not myth.pattern:
            answer = f"Your exports can't test this. {myth.why_not}"
        elif entry is None:
            answer = report_["patterns_off"] or "This needs your post text, which isn't loaded yet."
        else:
            answer = " ".join(filter(None, [entry["sentence"], reach_text(entry)]))
        answers.append({"claim": myth.claim, "testable": bool(myth.pattern), "pattern": myth.pattern,
                        "label": entry["label"] if entry else None, "answer": answer})
    return answers
