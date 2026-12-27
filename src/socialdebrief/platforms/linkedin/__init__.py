"""Everything SocialDebrief knows about LinkedIn's exports."""

from __future__ import annotations

import fnmatch
import re
from datetime import date
from pathlib import Path

from ...core.dates import day_of, parse_days
from ...core.errors import SocialDebriefError, UnknownLayout
from ...core.files import SourceFile
from ...core.model import LIFETIME, RANGE, Batch, LoadOptions, Myth, Record
from ...core.tables import Book, Sheet, cell, clean_name, find_header, is_missing, to_count
from . import demo
from .ids import aliases_from_link, created_from_alias, link_words

# Files we may open inside a folder or ZIP. Everything else stays shut.
_OPEN = ("*shares*.csv", "*post*.csv", "*content*.csv", "*analytics*.csv", "*.xlsx")
_NEVER = ("*message*", "*connection*", "*contact*", "*invitation*", "~$*", ".*")
_PRIVATE_COLUMNS = (
    {"conversation id"}, {"first name", "last name", "connected on"}, {"from", "to", "content"},
    {"emails", "phonenumbers"}, {"inviteeprofileurl"},
)

_ARCHIVE = {"date", "sharelink", "sharecommentary"}
_POST_URL, _POST_DATE = "post url", "post publish date"
_METRICS = {
    "impressions": "impressions", "members reached": "reach", "engagements": "engagements",
    "reactions": "reactions", "comments": "comments", "reposts": "shares", "saves": "saves",
    "sends": "linkedin.sends", "followers gained": "followers_gained",
    "profile viewers": "linkedin.profile_viewers", "views": "linkedin.video_views",
    "visits to links": "linkedin.link_visits",
}
_FORMATS = {"document": "linkedin.document", "carousel": "linkedin.document"}
_KNOWN = frozenset({
    *_ARCHIVE, *_METRICS, "sharedurl", "mediaurl", "visibility", _POST_URL, _POST_DATE, "post type",
    "impressions (in-network)", "impressions (out-of-network)", "watch time", "avg watch time",
    "custom button engagements", "discovery", "engagement", "top posts", "followers", "demographics",
    "post performance", "overall performance", "value", "time period", "top demographics", "percentage",
})


class LinkedIn:
    key = "linkedin"
    name = "LinkedIn"
    response_metrics = ("reactions", "comments", "shares", "saves", "linkedin.sends")
    metric_labels = {
        "shares": "reposts", "linkedin.sends": "sends", "linkedin.profile_viewers": "profile viewers",
        "linkedin.video_views": "video views", "linkedin.link_visits": "visits to links",
        "engagements": "engagements, as counted by LinkedIn",
    }
    save_metrics = ("saves", "linkedin.sends")
    formats = {"linkedin.document": "document"}
    known_names = _KNOWN
    myths = (
        Myth("Links in the text hurt your reach", "links"),
        Myth("Ending with a question gets more response", "question"),
        Myth("Longer posts do better", "length"),
        Myth("Use at least three hashtags", "hashtags"),
        Myth("Never post on a weekend", "weekend"),
        Myth("The first hour decides everything", why_not="They hold totals, not results by the hour."),
        Myth("There is a best hour to post", why_not="They give the day a post went out, not its results by hour."),
        Myth("A save is worth a fixed number of likes",
             why_not="Nobody outside LinkedIn can see how it weighs them, and we found no LinkedIn source."),
        Myth("Editing a post cuts its reach", why_not="They don't say which posts were edited."),
        Myth("Time spent reading matters", why_not="LinkedIn's engineers do say so, but exports leave it out."),
    )
    # One real pair of exports put 48 of 52 posts within 2 seconds, with the next post over
    # 6 hours away. Three more were 8 to 10 seconds off and unclear, so the user decides those.
    same_moment = 5.0
    maybe_moment = 60.0

    def may_open(self, name: str) -> bool:
        lowered = name.lower()
        return (any(fnmatch.fnmatch(lowered, p) for p in _OPEN)
                and not any(fnmatch.fnmatch(lowered, p) for p in _NEVER))

    def is_private(self, book: Book) -> bool:
        return any(find_header(sheet, columns) is not None
                   for sheet in book.sheets for columns in _PRIVATE_COLUMNS)

    def aliases_from_link(self, link: str) -> tuple[str, ...]:
        return aliases_from_link(link)

    @property
    def notes(self) -> str:
        return (Path(__file__).parent / "notes.md").read_text(encoding="utf-8")

    def link_without_words(self, link: str) -> str | None:
        alias = next(iter(aliases_from_link(link)), None)
        if alias is None:
            return None
        _, kind, number = alias.split(":")
        return f"https://www.linkedin.com/feed/update/urn:li:{kind}:{number}"

    def created_from_alias(self, alias: str) -> float | None:
        return created_from_alias(alias)

    def load(self, file: SourceFile, book: Book, options: LoadOptions) -> Batch | None:
        for sheet in book.sheets:
            if (at := find_header(sheet, _ARCHIVE)) is not None:
                return _archive(file, sheet, at)
        for sheet in book.sheets:
            at = find_header(sheet, {_POST_URL, _POST_DATE, "impressions"})
            if at is not None:
                top = clean_name(sheet.name) == "top posts" or _tables(sheet.rows[at])[1:]
                read = _top_posts if top else _performance
                return read(file, book, sheet, at, options)
        names = {clean_name(s.name) for s in book.sheets}
        if names & {"discovery", "demographics"}:
            return Batch("LinkedIn analytics", file.digest, [], notes=[
                "This analytics file has no list of posts, so there is nothing to rank in it."])
        return None

    def explain_empty(self, names: list[str]) -> str:
        bases = {n.replace("\\", "/").rsplit("/", 1)[-1].lower() for n in names}
        if "profile.csv" in bases:
            return ("This is a LinkedIn archive without your posts. LinkedIn's Basic archive leaves "
                    "them out.\nAsk for the larger one: Settings, Data privacy, Get a copy of your "
                    "data, then choose the larger data archive. If that has no posts either, "
                    "load your own spreadsheet of posts instead.")
        return "There is no LinkedIn export here.\n\n" + self.export_steps()

    def export_steps(self) -> str:
        return (
            "To get your metrics (on a computer, not the app):\n"
            "  1. Open your LinkedIn content analytics.\n"
            '  2. Under "Most recent posts performance", choose Show all posts.\n'
            "  3. Press Load more until every post is listed. Only listed posts are exported.\n"
            "  4. Press Export, then Confirm. If you don't see Show all posts, use the main Export button.\n\n"
            "To get your post text:\n"
            "  1. Open Settings, Data privacy, Get a copy of your data.\n"
            "  2. Choose the larger data archive. It can take about 24 hours.\n"
            "  3. If it comes as several ZIP files, keep them all in one folder and load the folder.\n"
            "  LinkedIn changed its archive on December 20, 2026, and we haven't seen a larger one since.\n"
            "  If yours has no posts file, load your own spreadsheet of posts instead.\n\n"
            "You can start with the metrics file and add the archive later.")

    def demo_files(self) -> dict[str, bytes]:
        return demo.files()


def clean_text(text: str) -> str:
    """Undo the quote marks LinkedIn's archive puts around each paragraph."""
    lines = text.replace("\r\n", "\n").split("\n")
    wrapped = len(lines) > 1 and all(
        a.endswith('"') and b.startswith('"') for a, b in zip(lines, lines[1:], strict=False))
    if wrapped:
        last = len(lines) - 1
        lines = [line[(i > 0):(len(line) - (i < last))] for i, line in enumerate(lines)]
        lines = [line.replace('""', '"') for line in lines]
    return "\n".join(lines).strip()


def _archive(file: SourceFile, sheet: Sheet, at: int) -> Batch:
    names = [clean_name(c) for c in sheet.rows[at]]
    link_at, text_at, date_at = (names.index(n) for n in ("sharelink", "sharecommentary", "date"))
    rows = [r for r in sheet.rows[at + 1:] if any(not is_missing(c) for c in r)]
    links = [str(cell(r, link_at) or "").strip() for r in rows]
    days = parse_days([cell(r, date_at) for r in rows])  # these dates are in UTC
    records: dict[tuple, Record] = {}
    skipped = 0
    for row, link, day in zip(rows, links, days, strict=True):
        aliases = aliases_from_link(link)
        if not aliases:
            skipped += 1
            continue
        records.setdefault(aliases, Record(
            aliases=aliases, created=_created(aliases), day=day.isoformat() if day else None,
            text=clean_text(str(cell(row, text_at) or "")), link=_safe_link(link)))
    if rows and not records:
        raise UnknownLayout("None of the links in this archive could be read.")
    notes = [f"{skipped} rows in the archive had no readable post link and were left out."] if skipped else []
    return Batch("LinkedIn archive", file.digest, list(records.values()), has_text=True, notes=notes)


def _tables(header: list) -> list[int]:
    """Where each table starts. The Top posts sheet has two side by side."""
    return [i for i, c in enumerate(header) if clean_name(c) == _POST_URL]


def _performance(file, book: Book, sheet: Sheet, at: int, options: LoadOptions) -> Batch:
    records = _posts(sheet, at, 0, len(sheet.rows[at]), options)
    return Batch("LinkedIn post performance", file.digest, list(records.values()), has_metrics=True,
                 scope=LIFETIME, exported=options.exported, suggested_date=book.created)


def _top_posts(file, book: Book, sheet: Sheet, at: int, options: LoadOptions) -> Batch:
    header = sheet.rows[at]
    starts = _tables(header)
    records: dict[tuple, Record] = {}
    for start, end in zip(starts, [*starts[1:], len(header)], strict=True):
        for aliases, record in _posts(sheet, at, start, end, options).items():
            if aliases in records:
                records[aliases].metrics.update(record.metrics)
            else:
                records[aliases] = record
    return Batch(
        "LinkedIn top posts", file.digest, list(records.values()), has_metrics=True, scope=RANGE,
        exported=options.exported or _period_end(book, records, options), top_only=True,
        suggested_date=book.created,
        notes=["This file lists only your top posts, so SocialDebrief won't show your weakest ones "
               "or compare types of post."])


def _posts(sheet: Sheet, at: int, start: int, end: int, options: LoadOptions) -> dict[tuple, Record]:
    header = [clean_name(c) for c in sheet.rows[at][start:end]]
    columns = {_METRICS[n]: start + i for i, n in enumerate(header) if n in _METRICS}
    if _POST_DATE not in header:
        raise UnknownLayout("The table of posts has no publish date.")
    date_at = start + header.index(_POST_DATE)
    type_at = start + header.index("post type") if "post type" in header else None
    rows = [r for r in sheet.rows[at + 1:] if not is_missing(cell(r, start))]
    links = [str(cell(r, start)).strip() for r in rows]
    aliases = [aliases_from_link(link) for link in links]
    if not all(aliases):
        raise UnknownLayout("A post link in this file has a form SocialDebrief doesn't know.")
    created = [_created(a) for a in aliases]
    days = parse_days([cell(r, date_at) for r in rows], created, options.date_order)
    records = {}
    for row, link, names, moment, day in zip(rows, links, aliases, created, days, strict=True):
        if names in records:
            raise UnknownLayout("This file lists the same post twice.")
        kind = clean_name(cell(row, type_at))
        kind = None if is_missing(kind) else _FORMATS.get(kind, kind)
        day = day or (day_of(moment) if moment else None)
        records[names] = Record(
            aliases=names, created=moment, day=day.isoformat() if day else None,
            link=_safe_link(link), format=kind, repost=kind == "repost", slug=link_words(link),
            metrics={m: count for m, column in columns.items()
                     if (count := to_count(cell(row, column), m)) is not None})
    return records


def _period_end(book: Book, records: dict, options: LoadOptions) -> date | None:
    """The analytics file states the period it covers, such as 6/12/2025 - 6/11/2026."""
    for sheet in book.sheets:
        if clean_name(sheet.name) != "discovery":
            continue
        for row in sheet.rows[:10]:
            for value in row:
                match = re.fullmatch(r"\s*(\S+)\s+[-–]\s+(\S+)\s*", str(value or ""))
                if match:
                    # The posts' own IDs can settle the date order, so read them together.
                    known = [(r.day, r.created) for r in records.values() if r.day and r.created]
                    try:
                        return parse_days([match[1], match[2]], order=options.date_order)[1]
                    except SocialDebriefError:
                        return _period_from_posts(match[1], match[2], known)
    return None


def _period_from_posts(start: str, end: str, known: list) -> date | None:
    """Keep the date order only if every post falls inside the period one way and not the other."""
    fits = []
    for order in ("mdy", "dmy"):
        try:
            first, last = parse_days([start, end], order=order)
        except SocialDebriefError:
            continue
        if known and last and all(day <= last.isoformat() for day, _ in known) and first <= last:
            fits.append(last)
    return fits[0] if len(set(fits)) == 1 else None


def _created(aliases: tuple[str, ...]) -> float | None:
    return next((t for a in aliases if (t := created_from_alias(a)) is not None), None)


def _safe_link(link: str) -> str | None:
    return link if re.match(r"https://([a-z0-9-]+\.)*linkedin\.com/", link) else None
