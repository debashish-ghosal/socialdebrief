"""My playbook: a plain file the user owns.

SocialDebrief writes only between its own markers, and only after a yes. Everything else in the
file belongs to the user and is copied through untouched.
"""

from __future__ import annotations

import hashlib
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

from . import analysis, store
from .errors import SocialDebriefError

OWN_RULE = "My own rule"
STARTERS = {
    "links": ("Links in the text", "Do links in the text change my results?"),
    "question": ("A question at the end", "Does ending with a question change my results?"),
    "length": ("Length", "Do longer posts do better or worse for me?"),
    "format": ("Format", "Does one format work better for me?"),
}
INTRO = """# My playbook

What works for me, from my own posts. Any AI tool can read this file.

- **Supported** and **Leaning** come from tests on my past posts. They are patterns, not proof.
- **Not supported so far** means no large effect was found. It doesn't mean proven false.
- **Untested** means there isn't enough evidence either way.
- **My own rule** is mine, and isn't tested.

SocialDebrief changes only the lines between its markers, and only when I say yes. Notes anywhere else are safe.
"""
_BLOCK = re.compile(
    r"<!-- socialdebrief:begin (?P<key>.+?) (?P<sum>[0-9a-f]{12}) -->\n(?P<body>.*?)<!-- socialdebrief:end -->\n?", re.S)


@dataclass
class Entry:
    key: str
    title: str
    lines: dict[str, str]
    edited: bool
    notes: str


def path(library: dict) -> Path:
    return store.folder(library["platform"], library["account"]) / store.PLAYBOOK


def _sum(body: str) -> str:
    return hashlib.sha256(body.strip().encode()).hexdigest()[:12]


def _block(key: str, lines: dict[str, str]) -> str:
    body = "".join(f"- **{name}:** {value}\n" for name, value in lines.items())
    return f"<!-- socialdebrief:begin {key} {_sum(body)} -->\n{body}<!-- socialdebrief:end -->\n"


def _section(key: str, title: str, lines: dict[str, str]) -> str:
    return f"\n## {title}\n\n{_block(key, lines)}\nNotes:\n"


def starter() -> str:
    return INTRO + "".join(
        _section(key, title, {"Lesson": question, "Status": analysis.UNTESTED})
        for key, (title, question) in STARTERS.items())


def read(library: dict) -> str:
    """The user's file, or the starter ideas if there isn't one yet."""
    file = path(library)
    if not file.exists():
        return starter()
    try:
        return file.read_text(encoding="utf-8").replace("\r\n", "\n")
    except UnicodeDecodeError as error:
        raise SocialDebriefError(f"Your playbook at {file} isn't readable text. Save it as UTF-8.") from error


def write(library: dict, text: str) -> None:
    target = path(library)
    handle, temporary = tempfile.mkstemp(dir=target.parent, prefix=".playbook-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
        os.replace(temporary, target)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def entries(text: str) -> list[Entry]:
    found = []
    for section in re.split(r"(?m)^(?=## )", text)[1:]:
        title = section.splitlines()[0][3:].strip()
        block = _BLOCK.search(section)
        lines = dict(re.findall(r"(?m)^- \*\*(.+?):\*\* (.*)$", block["body"])) if block else {}
        rest = _BLOCK.sub("", section.partition("\n")[2])
        notes = re.sub(r"\A\s*Notes:\s*", "", rest).strip()
        found.append(Entry(block["key"] if block else "", title, lines,
                           bool(block) and _sum(block["body"]) != block["sum"], notes))
    return found


def _evidence(patterns: list[dict]) -> dict[str, str]:
    """The program's lines for one entry. They hold no post text."""
    best = patterns[0]
    lines = {"Lesson": _lesson(best), "Status": best["status"],
             "Measure": f"{best['measure']}, using {best['basis']}",
             "Posts": f"{best['with']['posts']} {best['with']['which']}, {best['without']['posts']} {best['without']['which']}"}
    if best["effect"] is not None:
        lines["Effect"] = f"about {analysis.times(best['effect'])}, plausibly {analysis.range_text(best)}"
    return lines


def _lesson(pattern: dict) -> str:
    a, b = pattern["with"]["which"], pattern["without"]["which"]
    if pattern["status"] in analysis.STATUS.values():
        way = "higher" if pattern["effect"] > 1 else "lower"
        return f"My posts {a} get a {way} {pattern['measure']} than posts {b}."
    if pattern["status"] == analysis.NOT_SUPPORTED:
        return f"I found no large difference between posts {a} and posts {b}."
    return f"I can't tell yet whether posts {a} do better or worse than posts {b}."


def _for_key(key: str, report: dict) -> list[dict]:
    """The patterns behind an entry, strongest first. "format" covers every format."""
    order = {s: i for i, s in enumerate((*analysis.STATUS.values(), analysis.NOT_SUPPORTED, analysis.UNTESTED))}
    found = [p for p in report["patterns"] if p["key"] == key or (key == "format" and p["key"].startswith("format:"))]
    return sorted(found, key=lambda p: (order[p["status"]], p["p_adjusted"] is None, p["p_adjusted"] or 0, p["key"]))


def suggestions(library: dict, report: dict, checked: str | None) -> list[dict]:
    """What the latest results would change. Nothing is written until the user agrees."""
    if not checked:
        return []
    current = {e.key: e for e in entries(read(library)) if e.key}
    found = []
    for key, entry in current.items():
        patterns = _for_key(key, report)
        if not patterns or entry.lines.get("Status") == OWN_RULE:
            continue
        lines = _evidence(patterns)
        before = {k: v for k, v in entry.lines.items() if k not in ("Last checked", "See the posts")}
        if lines == before:
            continue
        kind = "status" if lines["Status"] != entry.lines.get("Status") else "refresh"
        if kind == "refresh" and lines["Status"] == analysis.UNTESTED:
            continue  # nothing was learned, so there is nothing to ask
        found.append(_suggestion(kind, key, entry.title, entry.lines.get("Status"), lines, patterns[0], checked)
                     | {"edited": entry.edited})
    for pattern in report["patterns"]:
        key = pattern["key"]
        covered = key in current or (key.startswith("format:") and "format" in current)
        if covered or pattern["status"] not in analysis.STATUS.values():
            continue
        found.append(_suggestion("add", key, pattern["name"], None, _evidence([pattern]), pattern, checked)
                     | {"edited": False})
    return [s for s in found if library["dismissed"].get(s["key"]) != s["to"]]


def _suggestion(kind: str, key: str, title: str, old: str | None, lines: dict, pattern: dict, checked: str) -> dict:
    full = lines | {"Last checked": checked, "See the posts": f"`socialdebrief page --pattern \"{pattern['key']}\"`"}
    return {"kind": kind, "key": key, "title": title, "from": old, "to": lines["Status"], "lines": full,
            "posts": pattern["with"]["ids"]}


def describe(suggestion: dict) -> str:
    if suggestion["kind"] == "add":
        return f"Add \"{suggestion['title']}\" as {suggestion['to']}: {suggestion['lines']['Lesson']}"
    if suggestion["kind"] == "status":
        return (f"Change \"{suggestion['title']}\" from {suggestion['from']} to {suggestion['to']}: "
                f"{suggestion['lines']['Lesson']}")
    return f"Update the numbers for \"{suggestion['title']}\". It stays {suggestion['to']}."


def accept(library: dict, suggestion: dict) -> None:
    text = read(library)
    block = _block(suggestion["key"], suggestion["lines"])
    if suggestion["kind"] == "add":
        text = text.rstrip("\n") + "\n" + _section(suggestion["key"], suggestion["title"], suggestion["lines"])
    else:
        def replace(match: re.Match) -> str:
            if match["key"] != suggestion["key"]:
                return match[0]
            if _sum(match["body"]) == match["sum"]:
                return block
            return f"{block}\nWhat I had written here before:\n\n{match['body']}"
        text = _BLOCK.sub(replace, text)
    write(library, text)
    library["dismissed"].pop(suggestion["key"], None)


def _plain(text: str, limit: int) -> str:
    text = re.sub(r"\s+", " ", text.replace("<!--", "").replace("-->", "")).strip(" #")
    if not text:
        raise SocialDebriefError("Write the lesson in a few words.")
    return text[:limit]


def add_own(library: dict, lesson: str, rule: bool) -> str:
    lesson = _plain(lesson, 300)
    title = lesson if len(lesson) <= 60 else lesson[:60].rsplit(" ", 1)[0] + "..."
    text = read(library)
    if title in [e.title for e in entries(text)]:
        raise SocialDebriefError("Your playbook already has that entry.")
    key = f"own:{hashlib.sha256(lesson.encode()).hexdigest()[:8]}"
    lines = {"Lesson": lesson, "Status": OWN_RULE if rule else analysis.UNTESTED}
    write(library, text.rstrip("\n") + "\n" + _section(key, title, lines))
    return title


def matching(library: dict, name: str) -> Entry:
    found = [e for e in entries(read(library)) if name.lower() in (e.key.lower(), e.title.lower())]
    if len(found) != 1:
        raise SocialDebriefError(f'There isn\'t exactly one playbook entry called "{name}".')
    return found[0]


def remove(library: dict, name: str) -> str:
    entry, text = matching(library, name), read(library)
    at = entries(text).index(entry) + 1  # by place, since a section of the user's own could share its title
    parts = re.split(r"(?m)^(?=## )", text)
    kept = parts[:at] + parts[at + 1:]
    write(library, "".join(kept).rstrip("\n") + "\n")
    if entry.key and entry.lines.get("Status"):
        library["dismissed"][entry.key] = entry.lines["Status"]
    return entry.title


def as_data(library: dict, report: dict) -> list[dict]:
    """The file's entries, each with the posts behind it."""
    shown = []
    for entry in entries(read(library)):
        patterns = _for_key(entry.key, report)
        shown.append({"key": entry.key, "title": entry.title, "lines": entry.lines, "notes": entry.notes,
                      "status": entry.lines.get("Status") or OWN_RULE, "edited_by_you": entry.edited,
                      "pattern": patterns[0]["key"] if patterns else None,
                      "posts": patterns[0]["with"]["ids"] if patterns else []})
    return shown
