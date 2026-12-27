"""Read CSV and Excel files into plain rows, using only the standard library."""

from __future__ import annotations

import csv
import io
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime
from itertools import islice
from xml.etree import ElementTree

from .errors import SocialDebriefError
from .files import MAX_FILE, SourceFile, is_workbook, is_zip, open_zip, read_member

Cell = str | int | float | None

MAX_ROWS = 200_000
MAX_COLUMNS = 500
HEADER_SEARCH = 20
MISSING = {"", "-", "–", "—", "n/a", "na", "null", "none"}


@dataclass
class Sheet:
    name: str
    rows: list[list[Cell]]


@dataclass
class Book:
    kind: str  # "CSV" or "Excel"
    sheets: list[Sheet]
    created: date | None = None


def read_book(file: SourceFile) -> Book:
    if is_zip(file.data):
        archive = open_zip(file.data)
        if is_workbook(archive):
            return _read_excel(archive)
        raise SocialDebriefError("This is a ZIP file inside another file. Point to it directly.")
    if file.data[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        raise SocialDebriefError("This is an old .xls or password-protected file. Save it as .xlsx first.")
    return Book("CSV", [Sheet("CSV", _read_csv(file.data))])


# CSV

def _read_csv(data: bytes) -> list[list[Cell]]:
    encoding = "utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    try:
        text = data.decode(encoding)
    except UnicodeDecodeError as error:
        raise SocialDebriefError("This file isn't readable text. Save it as CSV in UTF-8.") from error
    if "\0" in text:
        raise SocialDebriefError("This file isn't a CSV or Excel file.")
    csv.field_size_limit(MAX_FILE)
    delimiter = max(",;\t", key=lambda d: _fit(text, d))
    rows: list[list[Cell]] = []
    try:
        for row in csv.reader(io.StringIO(text, newline=""), delimiter=delimiter):
            if len(rows) >= MAX_ROWS:
                raise SocialDebriefError("This file has too many rows to load.")
            rows.append(list(row[:MAX_COLUMNS]))
    except csv.Error as error:
        raise SocialDebriefError("This CSV file is damaged.") from error
    return rows


def _fit(text: str, delimiter: str) -> tuple[int, int]:
    """How many of the first rows get the same number of columns. Counting marks alone fails when
    the posts themselves are full of commas."""
    try:
        widths = [len(r) for r in islice(csv.reader(io.StringIO(text, newline=""), delimiter=delimiter), HEADER_SEARCH)]
    except csv.Error:
        return 0, 0
    counts = Counter(w for w in widths if w > 1)
    return max(((n, w) for w, n in counts.items()), default=(0, 0))


# Excel

_MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def _xml(data: bytes) -> ElementTree.Element:
    # Excel never writes a DOCTYPE. Refusing one blocks entity-expansion attacks.
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data or data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        raise SocialDebriefError("This Excel file contains something unsafe, so it wasn't opened.")
    try:
        return ElementTree.fromstring(data)
    except ElementTree.ParseError as error:
        raise SocialDebriefError("This Excel file is damaged.") from error


def _text(node: ElementTree.Element) -> str:
    # Direct text and rich-text runs only, so phonetic hints aren't mixed in.
    parts = [t.text or "" for t in node.findall(f"{_MAIN}t")]
    parts += [t.text or "" for t in node.findall(f"{_MAIN}r/{_MAIN}t")]
    return "".join(parts)


def _column(reference: str) -> int:
    index = 0
    for letter in re.match(r"[A-Z]*", reference).group():
        index = index * 26 + ord(letter) - 64
    return index - 1


def _number(value: str) -> Cell:
    try:
        number = float(value)
    except ValueError:
        return value
    return int(number) if number.is_integer() and abs(number) < 1e15 else number


def _read_excel(archive) -> Book:
    names = set(archive.namelist())
    shared: list[str] = []
    if "xl/sharedStrings.xml" in names:
        shared = [_text(n) for n in _xml(read_member(archive, "xl/sharedStrings.xml")).iter(f"{_MAIN}si")]
    targets = {}
    if "xl/_rels/workbook.xml.rels" in names:
        for rel in _xml(read_member(archive, "xl/_rels/workbook.xml.rels")):
            target = rel.get("Target", "")
            targets[rel.get("Id")] = target.lstrip("/") if target.startswith("/") else f"xl/{target}"
    sheets = []
    for node in _xml(read_member(archive, "xl/workbook.xml")).iter(f"{_MAIN}sheet"):
        target = targets.get(node.get(_REL))
        if target in names:
            root = _xml(read_member(archive, target))
            sheets.append(Sheet(node.get("name", ""), _excel_rows(root, shared)))
    created = None
    if "docProps/core.xml" in names:
        for node in _xml(read_member(archive, "docProps/core.xml")):
            if node.tag.endswith("}created") and node.text:
                try:
                    created = datetime.fromisoformat(node.text.strip().replace("Z", "+00:00")).date()
                except ValueError:
                    pass
    return Book("Excel", sheets, created)


def _excel_rows(root: ElementTree.Element, shared: list[str]) -> list[list[Cell]]:
    rows: list[list[Cell]] = []
    for row in root.iter(f"{_MAIN}row"):
        if len(rows) >= MAX_ROWS:
            raise SocialDebriefError("This file has too many rows to load.")
        cells: list[Cell] = []
        for cell in row.findall(f"{_MAIN}c"):
            at = _column(cell.get("r", "")) if cell.get("r") else len(cells)
            if not 0 <= at < MAX_COLUMNS:
                continue
            cells += [None] * (at + 1 - len(cells))
            kind, value = cell.get("t"), cell.find(f"{_MAIN}v")
            if kind == "inlineStr":
                inline = cell.find(f"{_MAIN}is")
                cells[at] = _text(inline) if inline is not None else None
            elif value is None or value.text is None:
                cells[at] = None
            elif kind == "s":
                try:
                    cells[at] = shared[int(value.text)]
                except (ValueError, IndexError) as error:
                    raise SocialDebriefError("This Excel file is damaged.") from error
            elif kind == "e":
                cells[at] = None
            else:
                cells[at] = value.text if kind in ("str", "d") else _number(value.text)
        rows.append(cells)
    return rows


# Helpers for loaders

def clean_name(value: Cell) -> str:
    """Column and sheet names, ignoring case and spacing."""
    return re.sub(r"\s+", " ", str(value or "")).strip().lower()


def is_missing(value: Cell) -> bool:
    return value is None or (isinstance(value, str) and value.strip().lower() in MISSING)


def cell(row: list[Cell], at: int | None) -> Cell:
    return row[at] if at is not None and at < len(row) else None


def to_count(value: Cell, column: str) -> int | None:
    """A whole number, or None when missing. Missing is never turned into zero."""
    if is_missing(value):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        text = re.sub(r"[\s\u00a0\u202f']", "", value)
        if re.fullmatch(r"\d{1,3}([.,]\d{3})+", text):
            text = re.sub(r"[.,]", "", text)
        if not re.fullmatch(r"\d+(\.0+)?", text):
            raise SocialDebriefError(f'The "{column}" column has a value that isn\'t a whole number.')
        number = float(text)
    if number < 0 or not number.is_integer():
        raise SocialDebriefError(f'The "{column}" column has a value that isn\'t a whole number.')
    return int(number)


def find_header(sheet: Sheet, required: set[str]) -> int | None:
    """Row number of the first row holding every required column name."""
    for index, row in enumerate(sheet.rows[:HEADER_SEARCH]):
        if required <= {clean_name(c) for c in row}:
            return index
    return None
