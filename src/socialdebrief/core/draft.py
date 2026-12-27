"""Check a draft: structure and readability first, then similar past posts."""

from __future__ import annotations

import re
from collections import Counter
from math import log, sqrt
from statistics import median, quantiles

from . import measure, stats
from .analysis import numbers
from .errors import SocialDebriefError
from .features import HASHTAG, LINK, traits
from .measure import Row
from .merge import words
from .model import Platform

PHONE_CHARACTERS, PHONE_LINES = 140, 3
SIMILAR, ENOUGH_SIMILAR, MIN_SCORE = 5, 3, 0.1
MIN_HISTORY = 8
HIDDEN = 60
ABOUT = ("These checks cover structure and readability. They don't say what a platform's ranking wants, "
         "and they don't predict results.")
_ENGLISH = frozenset("the a an and or but of to in on for with is are was were be it that this i you we "
                     "my your our not as at from have has had do did so if".split())


def basic(text: str, rows: list[Row]) -> dict:
    text = text.strip()
    if not text:
        raise SocialDebriefError("The draft is empty.")
    found = traits(text)
    paragraphs = [p for p in re.split(r"\n\s*\n", text) if words(p)]
    longest = max(paragraphs, key=lambda p: len(words(p)), default="")
    first = next(line.strip() for line in text.splitlines() if line.strip())
    return {
        "about": ABOUT,
        "words": found.words,
        "your_usual_words": _usual([traits(r.post["text"]).words for r in rows if r.post["text"]]),
        "opening": {"first_line_characters": len(first), "shown_on_a_phone": _phone(text),
                    "note": "The cut-off is rough. It comes from outside sources, not the platform."},
        "links": _links(text),
        "paragraphs": len(paragraphs), "longest_paragraph_words": len(words(longest)),
        "questions": sum(1 for line in text.splitlines() if "?" in LINK.sub("", line)),
        "ends_with_question": found.question,
        "hashtags": found.hashtags,
        "reading_level": _reading_level(text),
    }


def _usual(values: list[int]) -> dict | None:
    if len(values) < MIN_HISTORY:
        return None
    cuts = quantiles(values, n=10, method="inclusive")
    return {"low": round(cuts[0]), "middle": round(median(values)), "high": round(cuts[-1]), "posts": len(values)}


def _phone(text: str) -> str:
    shown = "\n".join(text.splitlines()[:PHONE_LINES])
    if len(shown) > PHONE_CHARACTERS:
        shown = shown[:PHONE_CHARACTERS].rsplit(" ", 1)[0]
    return shown.rstrip() + ("" if shown.rstrip() == text else " ...more")


def _links(text: str) -> dict:
    places = [m.start() / max(1, len(text)) for m in LINK.finditer(text)]
    where = None
    if places:
        where = "near the start" if places[0] < 1 / 3 else "in the middle" if places[0] < 2 / 3 else "near the end"
    return {"count": len(places), "first_link": where}


def _syllables(word: str) -> int:
    count = len(re.findall(r"[aeiouy]+", word))
    if word.endswith("e") and not word.endswith("le") and count > 1:
        count -= 1
    return max(1, count)


def _reading_level(text: str) -> dict:
    """The Flesch-Kincaid school grade. It was made for English, so other text gets no score."""
    plain = HASHTAG.sub("", LINK.sub("", text))
    found = re.findall(r"[a-z']+", plain.lower())
    if len(found) < 30:
        return {"grade": None, "note": "Too short for a reading level."}
    if sum(w in _ENGLISH for w in found) / len(found) < 0.15:
        return {"grade": None, "note": "The reading level only works for English."}
    sentences = max(1, len([s for s in re.split(r"[.!?]+\s|\n+", plain) if words(s)]))
    grade = 0.39 * len(found) / sentences + 11.8 * sum(map(_syllables, found)) / len(found) - 15.59
    return {"grade": round(max(0.0, grade), 1), "note": "Flesch-Kincaid school grade, for English."}


class Shelf:
    """Finds past posts that share a draft's less common words."""

    def __init__(self, rows: list[Row], tags: dict[str, set[str]]):
        self.rows = [r for r in rows if r.post["text"]]
        self.tags = tags
        self.bags = [Counter(_content(r.post["text"])) for r in self.rows]
        seen = Counter(w for bag in self.bags for w in bag)
        self.weight = {w: log((1 + len(self.bags)) / (1 + n)) + 0.1 for w, n in seen.items()}
        self.vectors = [self._vector(bag) for bag in self.bags]

    def _vector(self, bag: Counter) -> dict[str, float]:
        raw = {w: (1 + log(n)) * self.weight[w] for w, n in bag.items() if w in self.weight}
        size = sqrt(sum(v * v for v in raw.values()))
        return {w: v / size for w, v in raw.items()} if size else {}

    def near(self, text: str, kind: str | None = None, tags: list[str] | None = None,
             before: int | None = None) -> list[tuple[float, Row, list[str]]]:
        draft = self._vector(Counter(_content(text)))
        found = []
        for row, vector in list(zip(self.rows, self.vectors, strict=True))[:before]:
            shared = draft.keys() & vector.keys()
            score = sum(draft[w] * vector[w] for w in shared)
            if len(shared) < 2 or score < MIN_SCORE:
                continue
            score += 0.05 * (kind is not None and row.post["format"] == kind)
            score += 0.1 * sum(row.id in self.tags.get(t, ()) for t in tags or [])
            best = sorted(shared, key=lambda w: (-draft[w] * vector[w], w))[:5]
            found.append((score, row, best))
        found.sort(key=lambda f: (-f[0], f[1].id))
        return found[:SIMILAR]


def _content(text: str) -> list[str]:
    return [w for w in words(LINK.sub("", text)) if len(w) > 3 and not w.isdigit()]


def tells_us_something(shelf: Shelf) -> dict:
    """Hide the latest posts and see if similar earlier ones say anything about how they did."""
    rows = shelf.rows
    guesses, results = [], []
    for at in range(max(len(rows) // 2, len(rows) - HIDDEN), len(rows)):
        near = [r.relative for _, r, _ in shelf.near(rows[at].post["text"], before=at) if r.relative is not None]
        if len(near) >= ENOUGH_SIMILAR and rows[at].relative is not None:
            guesses.append(median(near))
            results.append(rows[at].relative)
    if len(guesses) < 10:
        return {"useful": False, "posts_checked": len(guesses),
                "note": "There is too little history to tell if similar posts say anything about results. "
                        "Treat them as examples only."}
    useful = stats.correlation_test(guesses, results, "similar") < 0.05
    return {"useful": useful, "posts_checked": len(guesses), "note": (
        "For your past posts, similar earlier ones gave a weak hint of how a post did." if useful else
        "For your past posts, similar earlier ones said nothing clear about how a post did. "
        "Treat them as examples only.")}


def check(library: dict, platform: Platform, text: str, kind: str | None, tags: list[str]) -> dict:
    measured = measure.build(library, platform)
    confirmed = {name: set(t["posts"]) for name, t in library["tags"].items() if t["reviewed"]}
    for tag in tags:
        if tag not in confirmed:
            raise SocialDebriefError(f'There is no confirmed tag called "{tag}".')
    past = sorted([*measured.rows, *measured.others], key=lambda r: (r.post["day"] or "", r.id))
    result = {"basic": basic(text, past), "measure": measured.name, "formula": measured.formula,
              "similar": [], "similar_note": None, "backtest": None}
    shelf = Shelf(past, confirmed)
    if not shelf.rows:
        result["similar_note"] = "No past posts with text yet, so only the basic checks ran."
        return result
    if kind:
        kind = next((k for k, name in platform.formats.items() if name == kind.lower()), kind.lower())
    for score, row, shared in shelf.near(text, kind, tags):
        result["similar"].append(numbers(row, measured.goal) | {"similarity": round(score, 2), "shared_words": shared})
    if len(result["similar"]) < ENOUGH_SIMILAR:
        result["similar_note"] = f"Only {len(result['similar'])} similar past posts were found."
    result["backtest"] = tells_us_something(shelf)
    return result
