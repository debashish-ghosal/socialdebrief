"""Keep the user's data in one folder that only they can read."""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from pathlib import Path

from .errors import SocialDebriefError

VERSION = 1
FILE_NAME = "library.json"
PLAYBOOK = "playbook.md"


def home() -> Path:
    if custom := os.environ.get("SOCIALDEBRIEF_HOME"):
        return Path(custom).expanduser()
    if sys.platform == "win32" and os.environ.get("APPDATA"):
        return Path(os.environ["APPDATA"]) / "SocialDebrief"
    return Path.home() / ".socialdebrief"


def folder(platform: str, account: str) -> Path:
    for part in (platform, account):
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,40}", part):
            raise SocialDebriefError("Account names can use small letters, numbers, - and _ only.")
    return home() / "data" / platform / account


def platforms_with_data(account: str) -> list[str]:
    root = home() / "data"
    return sorted(p.parent.parent.name for p in root.glob(f"*/{account}/{FILE_NAME}"))


def empty(platform: str, account: str) -> dict:
    return {
        "version": VERSION, "platform": platform, "account": account, "demo": False,
        "next_id": 1, "posts": {}, "loads": {}, "rejected": [], "uncertain": [], "columns": {},
        "settings": {"goal": None, "text": None}, "tags": {}, "shown": [], "guesses": [], "results": [],
        "dismissed": {},
    }


def read(platform: str, account: str) -> dict:
    path = folder(platform, account) / FILE_NAME
    if not path.exists():
        return empty(platform, account)
    try:
        library = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise SocialDebriefError(f"The saved data at {path} is damaged. Nothing was changed.") from error
    if library.get("version") != VERSION:
        raise SocialDebriefError("The saved data was made by a different version of SocialDebrief.")
    return empty(platform, account) | library


def write(library: dict) -> Path:
    """Replace the file in one step, so a crash can't leave half of it behind."""
    target = folder(library["platform"], library["account"])
    target.mkdir(parents=True, exist_ok=True)
    if os.name == "posix":
        for path in (target, target.parent, target.parent.parent, home()):
            path.chmod(0o700)
    # mkstemp creates a file that only the owner can read.
    handle, temporary = tempfile.mkstemp(dir=target, prefix=".library-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(library, stream, ensure_ascii=False, indent=1, sort_keys=True)
        os.replace(temporary, target / FILE_NAME)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    return target / FILE_NAME


def delete(platform: str, account: str) -> bool:
    target = folder(platform, account)
    found = (target / FILE_NAME).exists()
    for name in (FILE_NAME, PLAYBOOK):
        (target / name).unlink(missing_ok=True)
    if target.exists() and not any(target.iterdir()):
        target.rmdir()
    return found
