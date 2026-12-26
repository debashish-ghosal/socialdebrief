"""The signalpost command."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from . import __version__
from .core import doctor, instant, store
from .core.errors import NeedAnswer, SignalPostError
from .core.files import SourceFile
from .core.loading import load_files, load_path
from .core.merge import decide, match_report
from .core.model import LIFETIME, LoadOptions, Platform
from .platforms import PLATFORMS

OK, FAILED, QUESTION = 0, 1, 3
DEMO = "demo"


def _day(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError("use a date like 2026-12-26") from error


def _parser() -> argparse.ArgumentParser:
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--platform", choices=sorted(PLATFORMS))
    shared.add_argument("--account", default="default", help="keep separate accounts apart")
    shared.add_argument("--json", action="store_true", help="print results for an AI tool to read")
    parser = argparse.ArgumentParser(
        prog="signalpost", description="Learn what works in your own posts, on your own computer.")
    parser.add_argument("--version", action="version", version=f"signalpost {__version__}")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    def add(name: str, text: str) -> argparse.ArgumentParser:
        return commands.add_parser(name, help=text, description=text, parents=[shared])

    add("guide", "Show how to export your posts and metrics")
    load = add("load", "Load an export file, folder or ZIP")
    load.add_argument("path", type=Path)
    load.add_argument("--exported", type=_day, metavar="DATE", help="the day you exported the file")
    load.add_argument("--dates", choices=["mdy", "dmy"], help="date order, when the file is unclear")
    load.add_argument("--column", action="append", metavar="NAME=COLUMN",
                      help="for your own spreadsheet, such as impressions=Views")
    add("summary", "Show your best, weakest and quiet winner posts")
    match = add("match", "Review posts SignalPost couldn't match for certain")
    choice = match.add_mutually_exclusive_group()
    choice.add_argument("--same", nargs=2, metavar="ID", help="these two are the same post")
    choice.add_argument("--different", nargs=2, metavar="ID", help="these two are different posts")
    check = add("doctor", "Describe a file that won't load, without revealing what is in it")
    check.add_argument("path", type=Path)
    check.add_argument("--show-names", action="store_true",
                       help="show unfamiliar sheet and column names. Check them for private words")
    add("demo", "Try SignalPost on made-up posts")
    purge = add("purge", "Delete what SignalPost saved. Your original files are never touched")
    purge.add_argument("--yes", action="store_true", help="delete without asking")
    return parser


def _platform(args: argparse.Namespace) -> Platform:
    if args.platform:
        return PLATFORMS[args.platform]
    if len(PLATFORMS) == 1:
        return next(iter(PLATFORMS.values()))
    found = [p for p in store.platforms_with_data(args.account) if p in PLATFORMS]
    if len(found) == 1:
        return PLATFORMS[found[0]]
    raise NeedAnswer(f"Which platform? Add --platform {' or '.join(sorted(PLATFORMS))}.")


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = _parser().parse_args(argv)
    try:
        return _run(args)
    except NeedAnswer as question:
        _fail(args, "question", str(question))
        return QUESTION
    except SignalPostError as error:
        _fail(args, "error", str(error))
        return FAILED
    except OSError as error:
        _fail(args, "error", f"Couldn't open a file: {error.strerror}.")
        return FAILED


def _fail(args: argparse.Namespace, kind: str, message: str) -> None:
    if args.json:
        print(json.dumps({kind: message, "changed": False}, ensure_ascii=False))
    else:
        print(message, file=sys.stderr)


def _run(args: argparse.Namespace) -> int:
    platform = _platform(args)
    if args.command == "guide":
        _show(args, {"steps": platform.export_steps()}, platform.export_steps())
        return OK
    if args.command == "doctor":
        report = doctor.report(args.path, platform, args.show_names)
        _show(args, {"report": report}, report + "\n\nThis was not saved or sent anywhere.")
        return OK
    if args.command == "purge":
        return _purge(args, platform)
    if args.command == "demo":
        library = store.empty(platform.key, DEMO)
        library["demo"] = True
        files = [SourceFile(name, data) for name, data in platform.demo_files().items()]
        loaded = load_files(library, files, platform, LoadOptions(exported=date(2026, 6, 30)))
        store.write(library)
        return _summary(args, library, platform, loaded)

    library = store.read(platform.key, args.account)
    if args.command == "load":
        if library["demo"] or args.account == DEMO:
            raise SignalPostError("The demo account is for made-up posts only. Use another account name.")
        loaded = load_path(library, args.path.expanduser(), platform,
                           LoadOptions(args.exported, args.dates), args.column)
        store.write(library)
        return _summary(args, library, platform, loaded)
    if not library["posts"]:
        raise SignalPostError("Nothing is loaded yet. Try signalpost demo, or signalpost load PATH.")
    if args.command == "match":
        return _match(args, library, platform)
    return _summary(args, library, platform, None)


def _show(args: argparse.Namespace, data: dict, text: str) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else text)


def _purge(args: argparse.Namespace, platform: Platform) -> int:
    path = store.folder(platform.key, args.account) / store.FILE_NAME
    if not path.exists():
        raise SignalPostError("There is nothing to delete.")
    if not args.yes:
        if args.json or not sys.stdin.isatty():
            raise NeedAnswer(f"This deletes {path} for good. Run it again with --yes to confirm.")
        if input(f"Delete {path} for good? Type yes: ").strip().lower() != "yes":
            print("Nothing was deleted.")
            return OK
    store.delete(platform.key, args.account)
    _show(args, {"deleted": str(path)}, f"Deleted {path}. Your original files are untouched.")
    return OK


def _describe(post: dict) -> str:
    opening = next((line for line in (post["text"] or "").splitlines() if line.strip()), None)
    return f"{post['day'] or 'no date'}  {opening[:70] if opening else post['link'] or 'no text or link'}"


def _match(args: argparse.Namespace, library: dict, platform: Platform) -> int:
    if args.same or args.different:
        decide(library, platform, *(args.same or args.different), same=bool(args.same))
        store.write(library)
    pairs = [{"reason": u["reason"], "posts": [
        {"id": pid, "description": _describe(library["posts"][pid]), "link": library["posts"][pid]["link"]}
        for pid in u["posts"]]} for u in library["uncertain"]]
    lines = []
    for pair in pairs:
        lines += [f"Same post? ({pair['reason']})"]
        lines += [f"  {p['id']}  {p['description']}" for p in pair["posts"]]
    if pairs:
        lines.append("\nAnswer with: signalpost match --same ID ID, or --different ID ID")
    _show(args, {"uncertain": pairs, "match": match_report(library)},
          "\n".join(lines) or "Every match is settled.")
    return OK


def _summary(args: argparse.Namespace, library: dict, platform: Platform, loaded: dict | None) -> int:
    result = instant.build(library, platform)
    match = match_report(library)
    data = {"platform": platform.key, "account": library["account"], "demo": library["demo"],
            "match": match, "summary": result}
    if loaded:
        data["loaded"] = loaded
    _show(args, data, _as_text(library, platform, result, match, loaded))
    return OK


def _as_text(library: dict, platform: Platform, result: dict, match: dict, loaded: dict | None) -> str:
    lines = ["DEMO: these posts and numbers are made up.\n"] if library["demo"] else []
    if loaded:
        for file in loaded["files"]:
            lines.append(f"{file['label']}: " + (
                "already loaded, nothing changed" if file["already_loaded"]
                else f"{file['new']} new posts, {file['updated']} updated"))
        lines += [f"Note: {note}" for note in loaded["notes"]]
        lines.append("")

    if not match["posts_with_metrics"]:
        lines += [f"{match['text_only']} posts have text, but there are no metrics yet.",
                  "Add your metrics file to see results. Steps: signalpost guide"]
        return "\n".join(lines)

    lines.append(f"Posts with metrics: {match['posts_with_metrics']}")
    if match["text_loaded"]:
        rate = f" ({match['rate']:.0%})" if match["rate"] is not None else ""
        lines.append(f"Matched to their text: {match['matched_to_text']}{rate}")
        if match["without_words"]:
            lines.append(f"Reposts and posts without words, not counted above: {match['without_words']}")
        if match["uncertain"]:
            lines.append(f"Uncertain matches, left out for now: {match['uncertain']}. "
                         "Review them with: signalpost match")
    else:
        lines.append("Post text isn't loaded yet. Topics, openings and draft checks need it.")

    if not result["posts_compared"]:
        lines.append("There is no post at least 7 days old with impressions yet.")
        return "\n".join(lines)
    kind = "lifetime totals" if result["scope"] == LIFETIME else "totals for the export's date range"
    lines.append(f"Typical post: {result['typical_impressions']:,.0f} impressions "
                 f"(median of {result['posts_compared']} posts, {kind})")
    if result["typical_engagement_rate"] is not None:
        lines.append(f"Typical engagement rate: {result['typical_engagement_rate']:.1%} "
                     f"(median of {result['posts_with_rate']} posts)")
        lines.append(f"  Engagement rate = {result['engagement_rate_formula']}")
    if result["too_new"]:
        lines.append(f"Too new to compare, under 7 days old: {result['too_new']}")

    groups = [("Most impressions", result["best"]), ("Fewest impressions", result["weakest"]),
              ("Quiet winners: low reach, strong response", result["quiet_winners"])]
    for title, rows in groups:
        if not rows:
            continue
        lines.append(f"\n{title}")
        for row in rows:
            response = f"  {row['engagement_rate']:.1%}" if row["engagement_rate"] is not None else ""
            lines.append(f"  {row['day']}  {row['impressions']:>8,}{response}  {row['opening'] or ''}".rstrip())
            if row["link"]:
                lines.append(f"      {row['link']}")
    lines.append("\nThese are rankings, not reasons. One strong post doesn't prove why it worked.")
    return "\n".join(lines)
