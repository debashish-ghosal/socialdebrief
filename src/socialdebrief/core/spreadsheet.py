"""Load a user's own spreadsheet, but only with columns they have confirmed."""

from __future__ import annotations

import hashlib
import re

from .dates import parse_days
from .errors import AskColumns, NotRecognised, SocialDebriefError
from .files import SourceFile
from .merge import words
from .model import SHARED_METRICS, Batch, LoadOptions, Platform, Record
from .tables import Book, Sheet, cell, clean_name, is_missing, to_count

SYNONYMS = {
    "date": ("date", "created date", "createdat", "created at", "post date", "published", "posted",
             "publish date", "post publish date", "posted on"),
    "text": ("text", "post text", "content", "post", "post title", "caption", "copy", "body"),
    "link": ("link", "url", "post link", "post url"),
    "format": ("format", "type", "post type", "content type", "media type"),
    "impressions": ("impressions", "numimpressions", "views"),
    "reach": ("reach", "members reached", "unique views"),
    "engagements": ("engagements", "total engagements"),
    "reactions": ("reactions", "numreactions", "likes"),
    "comments": ("comments", "numcomments"),
    "shares": ("shares", "numshares", "reposts"),
    "saves": ("saves", "bookmarks"),
    "followers_gained": ("followers gained", "new followers"),
}
FIELDS = ("date", "text", "link", "format")
ENGAGEMENT = ("engagements", "reactions", "comments", "shares", "saves")


def table(book: Book) -> tuple[Sheet, list[str]]:
    sheets = [s for s in book.sheets if len(s.rows) > 1]
    if len(sheets) != 1:
        raise NotRecognised("Your spreadsheet should have one sheet with data in it.")
    return sheets[0], [str(c or "").strip() for c in sheets[0].rows[0]]


def signature(header: list[str]) -> str:
    return hashlib.sha256("\x1f".join(map(clean_name, header)).encode()).hexdigest()[:16]


def suggest(header: list[str]) -> dict[str, str]:
    found = {}
    for name, options in SYNONYMS.items():
        for option in options:
            match = [h for h in header if re.sub(r" ?\(.*\)$", "", clean_name(h)) == option]
            if len(match) == 1 and match[0] not in found.values():
                found[name] = match[0]
                break
    return found


def parse_columns(entries: list[str], header: list[str], platform: Platform) -> dict[str, str]:
    allowed = {*FIELDS, *SHARED_METRICS, *(m for m in platform.metric_labels if "." in m)}
    columns = {}
    for entry in entries:
        name, _, column = entry.partition("=")
        name, column = name.strip(), column.strip()
        if name not in allowed:
            raise SocialDebriefError(f'"{name}" isn\'t something SocialDebrief reads. Use: {", ".join(sorted(allowed))}.')
        match = [h for h in header if clean_name(h) == clean_name(column)]
        if len(match) != 1:
            raise SocialDebriefError(f'There isn\'t exactly one column called "{column}" in this file.')
        columns[name] = match[0]
    check(columns)
    return columns


def check(columns: dict[str, str]) -> None:
    if "date" not in columns or "impressions" not in columns:
        raise SocialDebriefError("A spreadsheet needs a date column and an impressions column.")
    if not any(m in columns for m in ENGAGEMENT):
        raise SocialDebriefError("A spreadsheet needs at least one engagement column, such as reactions.")
    if len(set(columns.values())) != len(columns):
        raise SocialDebriefError("One column can't be used for two things.")


def ask(book: Book) -> AskColumns:
    _, header = table(book)
    found = suggest(header)
    lines = ["This isn't a file SocialDebrief knows. If it's your own spreadsheet, check these columns:"]
    lines += [f"  {name} = {column}" for name, column in found.items()] or ["  (no familiar columns found)"]
    lines.append("If they are right, or once you have corrected them, load the file again with:")
    lines.append("  " + " ".join(f'--column "{n}={c}"' for n, c in found.items()))
    return AskColumns("\n".join(lines))


def load(file: SourceFile, book: Book, columns: dict[str, str], platform: Platform,
         options: LoadOptions) -> Batch:
    check(columns)
    sheet, header = table(book)
    names_here = [clean_name(h) for h in header]  # a later file may differ in capitals or spacing
    at = {name: names_here.index(clean_name(column)) for name, column in columns.items()}
    rows = [r for r in sheet.rows[1:] if any(not is_missing(c) for c in r)]
    links = [str(cell(r, at.get("link")) or "").strip() for r in rows]
    aliases = [platform.aliases_from_link(link) for link in links]
    created = [next((t for a in group if (t := platform.created_from_alias(a))), None) for group in aliases]
    days = parse_days([cell(r, at["date"]) for r in rows], created, options.date_order)
    records, seen = {}, {}
    for row, link, names, moment, day in zip(rows, links, aliases, created, days, strict=True):
        if day is None:
            raise SocialDebriefError("Every row in your spreadsheet needs a date.")
        text = None
        if "text" in at:
            value = cell(row, at["text"])
            text = "" if is_missing(value) else str(value).strip()
        if not names:
            # No platform ID, so identify the row by its date and words, or its order that day.
            base = f"{day}|{' '.join(words(text or ''))}"
            seen[base] = seen.get(base, 0) + 1
            key = hashlib.sha256(f"{base}|{seen[base]}".encode()).hexdigest()[:20]
            names = (f"{platform.key}:row:{key}",)
        metrics = {}
        for name, column in at.items():
            if name not in FIELDS and (count := to_count(cell(row, column), columns[name])) is not None:
                metrics[name] = count
        if names in records:
            raise SocialDebriefError("Two rows in your spreadsheet have the same post link.")
        kind = cell(row, at.get("format"))
        records[names] = Record(
            aliases=names, created=moment, day=day.isoformat(), text=text,
            link=link if link.startswith("https://") else None,
            format=None if is_missing(kind) else clean_name(kind),
            repost=clean_name(kind) in ("repost", "reshare"), metrics=metrics)
    return Batch("Your spreadsheet", file.digest, list(records.values()), has_text="text" in at,
                 has_metrics=True, exported=options.exported)
