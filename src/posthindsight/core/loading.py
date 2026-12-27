"""The load command, from path to saved history."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from . import spreadsheet
from .errors import NeedAnswer, PostHindsightError
from .files import SourceFile, collect
from .merge import add_batch, link
from .model import Batch, LoadOptions, Platform
from .tables import read_book

FEW_POSTS = 5


def load_path(library: dict, path: Path, platform: Platform, options: LoadOptions,
              columns: list[str] | None = None) -> dict:
    files, names = collect(path, platform.may_open)
    if not files:
        raise PostHindsightError(platform.explain_empty(names))
    return load_files(library, files, platform, options, columns)


def load_files(library: dict, files: list[SourceFile], platform: Platform, options: LoadOptions,
               columns: list[str] | None = None) -> dict:
    """Read every file before changing anything, so a problem never leaves a partial import."""
    batches: dict[str, Batch] = {}
    learned = {}
    for file in files:
        if file.digest not in batches:
            batches[file.digest] = _read(library, file, platform, options, columns, learned)
    for batch in batches.values():
        _check_date(library, batch, options)

    library["columns"].update(learned)
    order = sorted(batches.values(), key=lambda b: (b.has_text and not b.has_metrics,
                                                    b.exported or date.min, b.digest))
    results = [add_batch(library, batch) for batch in order]
    joined = link(library, platform)
    notes = [note for batch in order for note in batch.notes]
    for batch in order:
        if batch.has_metrics and not batch.top_only and 0 < len(batch.records) <= FEW_POSTS:
            notes.append(
                f"{batch.label} has only {len(batch.records)} posts. If you have published more, "
                "export again after pressing Load more until every post is listed.")
    return {"files": results, "joined": joined, "notes": notes}


def _read(library, file, platform, options, columns, learned) -> Batch:
    book = read_book(file)
    if platform.is_private(book):
        raise PostHindsightError("This file holds messages or contacts. PostHindsight never loads those.")
    if not columns:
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


def _check_date(library: dict, batch: Batch, options: LoadOptions) -> None:
    if not batch.has_metrics or not batch.records:
        return
    if options.exported:
        batch.exported = options.exported
    if batch.exported is None and batch.digest in library["loads"]:
        batch.exported = date.fromisoformat(library["loads"][batch.digest]["exported"])
    newest = max((r.day for r in batch.records if r.day), default=None)
    if batch.exported is None:
        hint = batch.suggested_date
        example = hint.isoformat() if hint else "YYYY-MM-DD"
        message = f"When did you export this file ({batch.label})? It doesn't say, and post age depends on it."
        if hint:
            message += f" The file was created on {example}."
        raise NeedAnswer(f"{message} Load it again with --exported {example}")
    if newest and batch.exported.isoformat() < newest:
        raise PostHindsightError(
            f"The export date {batch.exported} is before the newest post in the file, {newest}.")
