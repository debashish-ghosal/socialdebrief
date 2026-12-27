"""What every platform loader produces."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Protocol

from .files import SourceFile
from .tables import Book

LIFETIME = "lifetime"
RANGE = "range"

# Names shared by all platforms. Anything else must be "<platform>.<metric>".
SHARED_METRICS = (
    "impressions", "reach", "engagements", "reactions", "comments", "shares", "saves",
    "followers_gained",
)


@dataclass
class Record:
    """One post as it appears in one file."""

    aliases: tuple[str, ...]
    created: float | None = None  # exact time in UTC, when the platform reveals it
    day: str | None = None  # ISO date
    text: str | None = None  # None: this file has no text. "": the post has no words
    link: str | None = None
    format: str | None = None
    repost: bool = False
    slug: tuple[str, ...] = ()  # opening words found in the post's link
    metrics: dict[str, float] = field(default_factory=dict)


@dataclass
class Batch:
    """The posts from one file."""

    label: str
    digest: str
    records: list[Record]
    has_text: bool = False
    has_metrics: bool = False
    scope: str = LIFETIME
    exported: date | None = None
    top_only: bool = False
    notes: list[str] = field(default_factory=list)
    suggested_date: date | None = None  # offered to the user, never used on its own


@dataclass
class LoadOptions:
    exported: date | None = None
    date_order: str | None = None  # "mdy" or "dmy"


@dataclass(frozen=True)
class Myth:
    """Popular advice, and the pattern that tests it. No pattern means exports can't test it."""

    claim: str
    pattern: str | None = None
    why_not: str | None = None


class Platform(Protocol):
    key: str
    name: str
    response_metrics: tuple[str, ...]  # optional parts of the engagement rate
    save_metrics: tuple[str, ...]  # what counts as saving or sending a post on
    metric_labels: dict[str, str]
    formats: dict[str, str]  # readable names for "<platform>.<format>"
    myths: tuple[Myth, ...]
    notes: str  # what is publicly known, with a grade for each claim
    known_names: frozenset[str]  # sheet and column names that are safe to show
    same_moment: float  # seconds within which two records are the same post
    maybe_moment: float  # seconds within which they might be

    def may_open(self, name: str) -> bool: ...
    def is_private(self, book: Book) -> bool: ...
    def load(self, file: SourceFile, book: Book, options: LoadOptions) -> Batch | None: ...
    def aliases_from_link(self, link: str) -> tuple[str, ...]: ...
    def created_from_alias(self, alias: str) -> float | None: ...
    def link_without_words(self, link: str) -> str | None: ...
    def explain_empty(self, names: list[str]) -> str: ...
    def export_steps(self) -> str: ...
    def demo_files(self) -> dict[str, bytes]: ...
