"""Describe a file's layout without revealing anything in it."""

from __future__ import annotations

import re
from pathlib import Path

from .errors import NeedAnswer, PostHindsightError
from .files import collect
from .model import LoadOptions, Platform
from .spreadsheet import SYNONYMS
from .tables import HEADER_SEARCH, Cell, Sheet, clean_name, is_missing, read_book

_COMMON = frozenset(n for names in SYNONYMS.values() for n in names) | {"csv", ""}


def _shape(value: Cell) -> str | None:
    if isinstance(value, str) and re.match(r"\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}", value.strip()):
        return re.sub(r"[^9:/. -]", "x", re.sub(r"\d", "9", value.strip()))[:20]
    return None


def report(path: Path, platform: Platform, show_names: bool = False) -> str:
    known = platform.known_names | _COMMON

    def name(value: Cell) -> str:
        text = clean_name(value)
        if text in known:
            return text or "(blank)"
        # An unknown first row might be somebody's data, so it stays hidden by default.
        return f'"{text[:60]}"' if show_names else f"[unknown name, {len(text)} characters]"

    lines = ["PostHindsight doctor report", f"Platform: {platform.name}"]
    try:
        files, names = collect(path, platform.may_open)
    except PostHindsightError as error:
        # The message may contain the path, so only say which step failed.
        return "\n".join([*lines, f"Failed at: opening the file ({type(error).__name__})"])
    lines += [f"Files there: {len(names)}", f"Files we may open: {len(files)}"]
    for number, file in enumerate(files, 1):
        lines.append(f"\nFile {number}: {len(file.data)} bytes")
        try:
            book = read_book(file)
        except PostHindsightError as error:
            lines.append(f"  Failed at: reading. {error}")
            continue
        lines.append(f"  Type: {book.kind}")
        if platform.is_private(book):
            lines.append("  This looks like a private file that PostHindsight never loads.")
            continue
        for sheet in book.sheets:
            lines += _describe(sheet, name, known)
        try:
            batch = platform.load(file, book, LoadOptions())
            lines.append(f"  Recognised as: {batch.label}, {len(batch.records)} posts" if batch
                         else "  Failed at: recognising the layout")
        except NeedAnswer:
            lines.append("  Recognised, but it needs an answer about dates")
        except PostHindsightError as error:
            lines.append(f"  Failed at: reading posts ({type(error).__name__})")
    return "\n".join(lines)


def _describe(sheet: Sheet, name, known: frozenset[str]) -> list[str]:
    lines = [f"  Sheet {name(sheet.name)}: {len(sheet.rows)} rows"]
    head = sheet.rows[:HEADER_SEARCH]
    if not head:
        return lines
    best = max(range(len(head)), key=lambda i: sum(
        1 for c in head[i] if not is_missing(c) and clean_name(c) in known))
    lines.append(f"    Column names are probably in row {best + 1}: " + ", ".join(name(c) for c in head[best]))
    shapes = sorted({s for row in sheet.rows[best + 1:best + 200] for c in row if (s := _shape(c))})
    if shapes:
        lines.append("    Date styles: " + ", ".join(shapes[:5]))
    return lines
