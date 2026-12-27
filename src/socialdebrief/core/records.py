"""Guesses made before posting, and real results the user connects to a post."""

from __future__ import annotations

import re
from collections import Counter
from datetime import UTC, date, datetime
from difflib import SequenceMatcher

from . import measure, tags
from .analysis import times
from .errors import SocialDebriefError
from .measure import GOALS, RESPONSE, SETTLED_DAYS
from .merge import MIN_SAME_TEXT, resolve, words
from .model import Platform

OPEN, SETTLED, DROPPED = "open", "settled", "dropped"
MIN_JUDGE = 20
MIN_TYPICAL = 8
MAYBE_SAME = 0.6
RESULT_KINDS = ("lead", "sale", "invitation", "message", "other")
OWN_VIEW = "You made the link between these results and your posts. SocialDebrief can't check it."
NAMES_WARNING = "Leave out names of customers and contacts. A short note such as 'asked for a demo' is enough."


def now() -> datetime:
    return datetime.now(UTC)


def _next(entries: list[dict], letter: str) -> str:
    return f"{letter}{max((int(e['id'][1:]) for e in entries), default=0) + 1}"


# Call your shot

def guess(library: dict, text: str, above: bool) -> dict:
    plain = " ".join(words(text))
    if len(plain) < MIN_SAME_TEXT:
        raise SocialDebriefError("Paste the full draft, so the guess can be matched to the post later.")
    if any(" ".join(words(g["text"])) == plain for g in library["guesses"]):
        raise SocialDebriefError("You already made a guess for this draft. Guesses can't be changed.")
    if any(" ".join(words(p["text"] or "")) == plain for p in library["posts"].values()):
        raise SocialDebriefError("This post is already published, so it's too late to guess.")
    entry = {"id": _next(library["guesses"], "g"), "made": now().isoformat(timespec="seconds"),
             "goal": library["settings"]["goal"] or RESPONSE, "above": above, "text": text.strip(),
             "status": OPEN, "reason": None, "post": None, "maybe": [], "not": [], "times_typical": None,
             "right": None, "settled_from": None}
    library["guesses"].append(entry)
    return entry


def _day_made(entry: dict) -> date:
    """The day on the user's own calendar. The saved time is in UTC."""
    return datetime.fromisoformat(entry["made"]).astimezone().date()


def _too_late(entry: dict, post: dict) -> bool:
    if post["created"] is None and post["day"]:
        # Only the day is known, so a guess made that same day gets the benefit of the doubt.
        return _day_made(entry) > date.fromisoformat(post["day"])
    published = _published(post)
    return published is not None and datetime.fromisoformat(entry["made"]) >= published


def _published(post: dict) -> datetime | None:
    if not post["day"]:
        return None
    day = datetime.combine(date.fromisoformat(post["day"]), datetime.min.time(), UTC)
    if post["created"]:
        made = datetime.fromtimestamp(post["created"], UTC)
        # A scheduled post can get its ID before the day it goes out.
        return max(made, day)
    return day


def settle(library: dict, platform: Platform) -> list[dict]:
    """Match open guesses to published posts, then settle those with results old enough."""
    taken = {g["post"] for g in library["guesses"] if g["post"]}
    built: dict[str, measure.Measured] = {}
    done = []
    for entry in library["guesses"]:
        if entry["status"] != OPEN:
            continue
        if entry["post"] is None:
            _find_post(library, entry, taken)
        if entry["post"] is None:
            continue
        taken.add(entry["post"])
        if _too_late(entry, library["posts"][entry["post"]]):
            entry.update(status=DROPPED, reason="It was made after the post was published.")
            done.append(entry)
            continue
        goal = entry["goal"]
        measured = built.setdefault(goal, measure.build(library, platform, goal))
        row = next((r for r in measured.rows if r.id == entry["post"]), None)
        compared = sum(r.relative is not None for r in measured.rows)
        if (row is None or row.relative is None or row.age is None or row.age < SETTLED_DAYS
                or measured.top_only or compared < MIN_TYPICAL):
            continue
        entry.update(times_typical=round(row.relative, 3), settled_from=row.exported)
        if row.relative == 1:
            entry.update(status=DROPPED, reason="The post did exactly as well as your typical post.")
        else:
            entry.update(status=SETTLED, right=(row.relative > 1) == entry["above"])
        done.append(entry)
    return done


def _find_post(library: dict, entry: dict, taken: set[str]) -> None:
    plain = " ".join(words(entry["text"]))
    same, maybe = [], []
    for pid, post in library["posts"].items():
        if not post["text"] or pid in taken or pid in entry["not"]:
            continue
        theirs = " ".join(words(post["text"]))
        if theirs == plain:
            same.append(pid)
            continue
        matcher = SequenceMatcher(None, plain.split(), theirs.split(), autojunk=False)
        if matcher.real_quick_ratio() >= MAYBE_SAME and matcher.ratio() >= MAYBE_SAME:
            maybe.append(pid)
    if len(same) == 1:
        entry["post"], entry["maybe"] = same[0], []
    else:
        entry["maybe"] = sorted(same or maybe)


def answer(library: dict, guess_id: str, post: str, same: bool) -> None:
    entry = next((g for g in library["guesses"] if g["id"] == guess_id), None)
    if entry is None:
        raise SocialDebriefError(f"There is no guess called {guess_id}.")
    if post not in entry["maybe"]:
        raise SocialDebriefError("That post isn't one of the possible matches for this guess.")
    if same:
        entry["post"], entry["maybe"] = post, []
    else:
        entry["not"] = sorted({*entry["not"], post})
        entry["maybe"].remove(post)


def score(library: dict) -> dict:
    settled = [g for g in library["guesses"] if g["status"] == SETTLED]
    right = sum(g["right"] for g in settled)
    if not settled:
        verdict = "No guess is settled yet."
    elif len(settled) < MIN_JUDGE:
        verdict = f"{right} of {len(settled)} right. That's too early to judge, until you have {MIN_JUDGE}."
    else:
        verdict = f"{right} of {len(settled)} right ({right / len(settled):.0%}). Pure chance would give about half."
    return {"settled": len(settled), "right": right, "open": sum(g["status"] == OPEN for g in library["guesses"]),
            "verdict": verdict}


def describe(entry: dict) -> str:
    side = "above" if entry["above"] else "below"
    if entry["status"] == SETTLED:
        return (f"{'Right' if entry['right'] else 'Wrong'}: you guessed {side} typical, and it got "
                f"{times(entry['times_typical'])} your typical {GOALS[entry['goal']]}.")
    if entry["status"] == DROPPED:
        return f"Not counted. {entry['reason']}"
    if entry["maybe"]:
        return f"Guessed {side} typical. It might match a published post, so please check."
    if entry["post"]:
        return f"Guessed {side} typical. Waiting for results at least {SETTLED_DAYS} days old."
    return f"Guessed {side} typical. The post isn't in your files yet."


def public_guess(entry: dict, text: bool) -> dict:
    """A guess without the draft's words, unless they may be shown."""
    shown = {k: entry[k] for k in ("id", "made", "goal", "above", "status", "post", "maybe",
                                   "times_typical", "right")}
    return shown | {"day": _day_made(entry).isoformat(), "result": describe(entry)} | ({"untrusted_text": entry["text"]} if text else {})


# Real results

def log_result(library: dict, kind: str, post: str, day: date, value: str | None, note: str | None) -> dict:
    if kind not in RESULT_KINDS:
        raise SocialDebriefError(f"Results are: {', '.join(RESULT_KINDS)}.")
    published = library["posts"][post]["day"]
    if published and day.isoformat() < published:
        raise SocialDebriefError(f"That is before the post went out on {published}.")
    if day > date.today():
        raise SocialDebriefError("That date is in the future.")

    def tidy(words_: str | None) -> str | None:
        return re.sub(r"\s+", " ", words_).strip()[:200] or None if words_ else None
    entry = {"id": _next(library["results"], "r"), "kind": kind, "post": post, "day": day.isoformat(),
             "value": tidy(value), "note": tidy(note)}
    library["results"].append(entry)
    return entry


def remove_result(library: dict, result_id: str) -> None:
    kept = [r for r in library["results"] if r["id"] != result_id]
    if len(kept) == len(library["results"]):
        raise SocialDebriefError(f"There is no result called {result_id}.")
    library["results"] = kept


def result_counts(library: dict) -> dict:
    """Counts only. Notes and values stay out unless the user asks for them."""
    by_post: dict[str, Counter] = {}
    for r in library["results"]:
        by_post.setdefault(r["post"], Counter())[r["kind"]] += 1
    return {"total": dict(sorted(Counter(r["kind"] for r in library["results"]).items())),
            "by_post": [{"post": p, "counts": dict(sorted(c.items()))} for p, c in sorted(by_post.items())],
            "about": OWN_VIEW}


def follow_merges(library: dict) -> None:
    """After two entries for one post are joined, every saved record points at the one that's left."""
    tags.follow_merges(library)
    for entry in library["guesses"]:
        entry["post"] = resolve(library, entry["post"]) if entry["post"] else None
        for name in ("maybe", "not"):
            entry[name] = sorted({resolve(library, p) for p in entry[name]})
    for entry in library["results"]:
        entry["post"] = resolve(library, entry["post"])

