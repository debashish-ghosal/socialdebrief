"""Traits of a post that the program can measure, and the patterns built from them."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from statistics import median

from .measure import Row
from .merge import words
from .model import Platform

LINK = re.compile(r"https?://\S+|\bwww\.\S+|\blnkd\.in/\S+", re.I)
# Some copies of a post write a hashtag as "hashtag#topic".
HASHTAG = re.compile(r"(?:(?<!\w)|(?<=hashtag))#\w+")
MANY_HASHTAGS = 3
MAX_TAGS = 4


@dataclass(frozen=True)
class Traits:
    words: int
    link: bool
    question: bool
    hashtags: int


@dataclass
class Pattern:
    key: str
    name: str
    has: str  # finishes the sentence "Posts ..."
    lacks: str
    member: dict[str, bool]


def ends_with_question(text: str) -> bool:
    text = HASHTAG.sub("", LINK.sub("", text.replace("hashtag#", "#")))
    lines = [line for line in text.splitlines() if re.search(r"[\w?]", line)]
    return bool(lines) and re.sub(r"[^\w?]+$", "", lines[-1]).endswith("?")


def traits(text: str) -> Traits:
    return Traits(len(words(LINK.sub("", text))), bool(LINK.search(text)), ends_with_question(text),
                  len(HASHTAG.findall(text)))


def is_weekend(day: str) -> bool:
    return date.fromisoformat(day).weekday() >= 5


def format_name(kind: str, platform: Platform) -> str:
    return platform.formats.get(kind, kind)


def patterns(rows: list[Row], library: dict, platform: Platform) -> list[Pattern]:
    """The fixed list, plus tags the user confirmed. None of this looks at results."""
    found = []
    kinds = {r.id: r.post["format"] for r in rows if r.post["format"]}
    counts = Counter(kinds.values())
    common = sorted(counts, key=lambda k: (counts[k], k))
    if len(common) == 2:
        common = common[:1]  # A against B is the same question as B against A
    if len(counts) > 1:
        for kind in common:
            name = format_name(kind, platform)
            found.append(Pattern(f"format:{kind}", f"Format: {name}", f"in the {name} format",
                                 "in other formats", {p: k == kind for p, k in kinds.items()}))

    read = {r.id: traits(r.post["text"]) for r in rows if r.post["text"]}
    if read:
        middle = median(t.words for t in read.values())
        found += [
            Pattern("length", "Length", f"longer than {middle:g} words", "that are shorter",
                    {p: t.words > middle for p, t in read.items()}),
            Pattern("links", "Links in the text", "with a link in the text", "without one",
                    {p: t.link for p, t in read.items()}),
            Pattern("question", "A question at the end", "that end with a question", "that don't",
                    {p: t.question for p, t in read.items()}),
            Pattern("hashtags", "Hashtags", f"with {MANY_HASHTAGS} or more hashtags", "with fewer",
                    {p: t.hashtags >= MANY_HASHTAGS for p, t in read.items()}),
        ]
    dated = {r.id: is_weekend(r.post["day"]) for r in rows if r.post["day"]}
    if dated:
        found.append(Pattern("weekend", "Weekend or weekday", "published on a weekend", "published on a weekday",
                             dated))
    here = {r.id for r in rows}
    for name, tag in sorted(library["tags"].items()):
        if tag["reviewed"]:
            member = {p: p in tag["posts"] for p in tag["reviewed"] if p in here}
            found.append(Pattern(f"tag:{name}", f"Tag: {name}", f'tagged "{name}"', "without that tag", member))
    return found
