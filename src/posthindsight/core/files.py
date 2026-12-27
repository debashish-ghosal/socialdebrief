"""Open the user's files safely. Nothing is ever unpacked to disk."""

from __future__ import annotations

import hashlib
import io
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .errors import PostHindsightError

MAX_FILE = 100 * 1024 * 1024
MAX_TOTAL = 300 * 1024 * 1024
MAX_ENTRIES = 20_000


@dataclass
class SourceFile:
    name: str
    data: bytes

    @property
    def digest(self) -> str:
        return hashlib.sha256(self.data).hexdigest()


def is_zip(data: bytes) -> bool:
    return data[:4] in (b"PK\x03\x04", b"PK\x05\x06")


def is_workbook(archive: zipfile.ZipFile) -> bool:
    return "xl/workbook.xml" in archive.namelist()


def open_zip(source: bytes | Path) -> zipfile.ZipFile:
    try:
        archive = zipfile.ZipFile(io.BytesIO(source) if isinstance(source, bytes) else source)
    except zipfile.BadZipFile as error:
        raise PostHindsightError("This ZIP or Excel file is damaged. Try downloading it again.") from error
    if len(archive.infolist()) > MAX_ENTRIES:
        raise PostHindsightError("This ZIP holds too many files to be a normal export.")
    return archive


def read_member(archive: zipfile.ZipFile, name: str, limit: int = MAX_FILE) -> bytes:
    """Read one entry, trusting the bytes that come out and not the size it claims."""
    try:
        with archive.open(name) as stream:
            data = stream.read(limit + 1)
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError, OSError) as error:
        raise PostHindsightError("A file inside this ZIP is damaged or password protected.") from error
    if len(data) > limit:
        raise PostHindsightError("A file inside this ZIP is too large to load safely.")
    return data


def _safe(name: str) -> bool:
    parts = name.replace("\\", "/").split("/")
    return not (name.startswith(("/", "\\")) or ".." in parts or ":" in parts[0])


def _base(name: str) -> str:
    return name.replace("\\", "/").rsplit("/", 1)[-1]


def _read_path(path: Path) -> bytes:
    if path.stat().st_size > MAX_TOTAL:
        raise PostHindsightError("This file is too large to load safely.")
    return path.read_bytes()


def _from_zip(archive: zipfile.ZipFile, may_open: Callable[[str], bool]) -> tuple[list[SourceFile], list[str]]:
    names = [i.filename for i in archive.infolist() if not i.is_dir()]
    return [SourceFile(_base(n), read_member(archive, n)) for n in names if _safe(n) and may_open(_base(n))], names


def collect(path: Path, may_open: Callable[[str], bool]) -> tuple[list[SourceFile], list[str]]:
    """Return the files we may open, plus the names (only the names) of everything there.

    In a folder or ZIP, only names the platform allows are opened. A single file the user
    points at is opened whatever it is called, and recognised by its content.
    """
    if not path.exists():
        raise PostHindsightError(f"Nothing found at {path}.")

    if path.is_dir():
        names, files = [], []
        for item in sorted(path.rglob("*")):
            if len(names) > MAX_ENTRIES:
                raise PostHindsightError("This folder holds too many files. Point to the export itself.")
            if item.is_symlink() or not item.is_file():
                continue
            names.append(item.relative_to(path).as_posix())
            if may_open(item.name):
                files.append(SourceFile(item.name, _read_path(item)))
            elif item.suffix.lower() == ".zip":  # an export left as it was downloaded
                try:
                    with open_zip(item) as archive:
                        inside, listed = _from_zip(archive, may_open)
                except PostHindsightError as error:
                    raise PostHindsightError(f"{item.name}: {error}") from error
                files += inside
                names += listed
        return _within_total(files), names

    data = _read_path(path)
    if is_zip(data):
        archive = open_zip(data)
        if not is_workbook(archive):
            files, names = _from_zip(archive, may_open)
            return _within_total(files), names
    return [SourceFile(path.name, data)], [path.name]


def _within_total(files: list[SourceFile]) -> list[SourceFile]:
    if sum(len(f.data) for f in files) > MAX_TOTAL:
        raise PostHindsightError("These files are too large to load together.")
    return files
