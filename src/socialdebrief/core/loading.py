"""The load command, from path to saved history."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from . import spreadsheet
from .errors import NeedAnswer, NotRecognised, SocialDebriefError
from .files import SourceFile, collect
from .merge import add_batch, link
from .model import Batch, LoadOptions, Platform
from .tables import read_book

FEW_POSTS = 5


def load_path(library: dict, path: Path, platform: Platform, options: LoadOptions,
              columns: list[str] | None = None) -> dict:
    files, names = collect(path, platform.may_open)
    if not files:
        raise SocialDebriefError(platform.explain_empty(names))
    return load_files(library, files, platform, options, columns)


def load_files(library: dict, files: list[SourceFile], platform: Platform, options: LoadOptions,
               columns: list[str] | None = None) -> dict:
    """Read every file before changing anything, so a problem never leaves a partial import."""
    batches: dict[str, Batch] = {}
    learned, unknown = {}, []
    several = len({f.digest for f in files}) > 1
    for file in files:
        if file.digest not in batches:
            try:
                batches[file.digest] = _read(library, file, platform, options, columns, learned, several)
            except NotRecognised as question:
                unknown.append((file.name, question))
    if unknown and not batches:
        raise unknown[0][1]
    _check_one_date(library, list(batches.values()), options)
    for batch in batches.values():
        _check_date(library, batch, options, several)

    library["columns"].update(learned)
    order = sorted(batches.values(), key=lambda b: (b.has_text and not b.has_metrics,
                                                    b.exported or date.min, b.digest))
    results = [add_batch(library, batch) for batch in order]
    joined = link(library, platform)
    notes = [note for batch in order for note in batch.notes]
    notes += [f"{name} isn't a file SocialDebrief knows, so it was left out. To use it, load it on its own."
              for name, _ in unknown]
    for batch in order:
        if batch.has_metrics and not batch.top_only and 0 < len(batch.records) <= FEW_POSTS:
            notes.append(
                f"{batch.label} has only {len(batch.records)} posts. If you have published more, "
                "export again after pressing Load more until every post is listed.")
    return {"files": results, "joined": joined, "notes": notes}


def _read(library, file, platform, options, columns, learned, several) -> Batch:
    book = read_book(file)
    if platform.is_private(book):
        raise SocialDebriefError("This file holds messages or contacts. SocialDebrief never loads those.")
    if several or not columns:  # confirmed columns are for the spreadsheet, not for an export beside it
        batch = platform.load(file, book, options)
        if batch is not None:
            return batch
    _, header = spreadsheet.table(book)
    key = spreadsheet.signature(header)
    if columns:
        chosen = spreadsheet.parse_columns(columns, header, platform)
        learned[key] = chosen
    elif key in library["columns"]:
        chosen = library["columns"][key]
    else:
        raise spreadsheet.ask(book)
    return spreadsheet.load(file, book, chosen, platform, options)


def _check_one_date(library: dict, batches: list[Batch], options: LoadOptions) -> None:
    """One --exported date can't be right for two exports of the same kind."""
    new = [b.label for b in batches if b.has_metrics and b.records and b.digest not in library["loads"]]
    if options.exported and len(new) > len(set(new)):
        raise SocialDebriefError("There are several new exports here, made on different days. "
                                 "Load each file on its own, with its own --exported date.")


def _check_date(library: dict, batch: Batch, options: LoadOptions, several: bool) -> None:
    if not batch.has_metrics or not batch.records:
        return
    saved = library["loads"].get(batch.digest, {}).get("exported")
    if saved and (several or not options.exported):
        # In a folder, --exported is for the new file. An older one keeps the date it was given.
        batch.exported = date.fromisoformat(saved)
    elif options.exported:
        batch.exported = options.exported
    if batch.exported and batch.exported > date.today() + timedelta(days=1):  # a day of slack for time zones
        raise SocialDebriefError(f"The export date {batch.exported} is in the future.")
    newest = max((r.day for r in batch.records if r.day), default=None)
    if batch.exported is None:
        hint = batch.suggested_date
        example = hint.isoformat() if hint else "YYYY-MM-DD"
        message = f"When did you export this file ({batch.label})? It doesn't say, and post age depends on it."
        if hint:
            message += f" The file was created on {example}."
        raise NeedAnswer(f"{message} Load it again with --exported {example}")
    if newest and batch.exported.isoformat() < newest:
        raise SocialDebriefError(
            f"The export date {batch.exported} is before the newest post in the file, {newest}.")
