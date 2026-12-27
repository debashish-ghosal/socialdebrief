"""The posthindsight command."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from . import __version__, render
from .core import (
    analysis, changes, doctor, draft, explain, install, instant, measure, page, playbook, records, remind, store,
    stories, tags, view,
)
from .core.errors import NeedAnswer, PostHindsightError
from .core.files import SourceFile
from .core.loading import load_files, load_path
from .core.measure import GOALS, RESPONSE
from .core.merge import decide, match_report
from .core.model import LoadOptions, Platform
from .platforms import PLATFORMS

OK, FAILED, QUESTION = 0, 1, 3
DEMO = "demo"
MAX_DRAFT = 100_000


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
    asks = argparse.ArgumentParser(add_help=False)
    asks.add_argument("--yes", action="store_true", help="make the change without asking")
    goal = argparse.ArgumentParser(add_help=False)
    goal.add_argument("--goal", choices=list(GOALS), help="what to compare posts by, just this once")

    parser = argparse.ArgumentParser(
        prog="posthindsight", description="Learn what works in your own posts, on your own computer.")
    parser.add_argument("--version", action="version", version=f"posthindsight {__version__}")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    def add(name: str, text: str, *parents, within=commands) -> argparse.ArgumentParser:
        return within.add_parser(name, help=text, description=text, parents=[shared, *parents])

    def group(name: str, text: str):
        return commands.add_parser(name, help=text, description=text).add_subparsers(
            dest="action", required=True, metavar="ACTION")

    init = add("init", "Add the PostHindsight skills to your AI tool", asks)
    init.add_argument("--tool", choices=list(install.TOOLS), required=True)
    init.add_argument("--project", type=Path, metavar="FOLDER", help="only for this project, not for all of them")
    add("guide", "Show how to export your posts and metrics")
    load = add("load", "Load an export file, folder or ZIP")
    load.add_argument("path", type=Path)
    load.add_argument("--exported", type=_day, metavar="DATE", help="the day you exported the file")
    load.add_argument("--dates", choices=["mdy", "dmy"], help="date order, when the file is unclear")
    load.add_argument("--column", action="append", metavar="NAME=COLUMN",
                      help="for your own spreadsheet, such as impressions=Views")
    settings = add("settings", "Show or change your goal and what an AI tool may read")
    settings.add_argument("--goal", choices=list(GOALS), help="what matters most to you")
    settings.add_argument("--text", choices=["yes", "no"], help="may your AI tool read past posts? no: numbers only")

    add("summary", "Show your best, weakest and quiet winner posts")
    add("findings", "Show what's working, with the evidence", goal)
    add("myths", "Check popular advice on your own posts", goal)
    add("changes", "Show what changed since your last export")
    why = add("explain", "Show how one post differed from your typical post")
    why.add_argument("post", help="a post's ID, its number or its link")
    check = add("draft", "Check a draft before you post it")
    check.add_argument("--file", type=Path, help="read the draft from a file instead of typing it in")
    check.add_argument("--format", help="the draft's format, such as image or document")
    check.add_argument("--tag", action="append", default=[], help="a confirmed tag that fits the draft")
    match = add("match", "Review posts PostHindsight couldn't match for certain")
    choice = match.add_mutually_exclusive_group()
    choice.add_argument("--same", nargs=2, metavar="ID", help="these two are the same post")
    choice.add_argument("--different", nargs=2, metavar="ID", help="these two are different posts")

    tag = group("tag", "Group posts by topic or opening style")
    add("list", "Show your tags", within=tag)
    read = add("posts", "Show posts that need tags, without any results", within=tag)
    read.add_argument("--limit", type=int, default=40)
    suggest = add("suggest", "Suggest a tag, for you to confirm", within=tag)
    suggest.add_argument("name")
    suggest.add_argument("--kind", choices=tags.KINDS, default="topic")
    suggest.add_argument("--posts", nargs="+", required=True, metavar="ID")
    for name, text in (("confirm", "Confirm a suggested tag, so it gets tested"), ("drop", "Remove a tag")):
        add(name, text, asks, within=tag).add_argument("name")
    for name, text in (("add", "Put posts in a tag"), ("remove", "Take posts out of a tag")):
        edit = add(name, text, asks, within=tag)
        edit.add_argument("name")
        edit.add_argument("--posts", nargs="+", required=True, metavar="ID")

    book = group("playbook", "Keep what you have learned")
    add("show", "Show your playbook and any suggested changes", within=book)
    accept = add("accept", "Accept suggested changes", asks, within=book)
    accept.add_argument("key", nargs="+", help='suggestions to accept, or "all"')
    add("dismiss", "Turn a suggestion down", within=book).add_argument("key")
    own = add("add", "Add your own idea or rule", asks, within=book)
    own.add_argument("lesson")
    own.add_argument("--rule", action="store_true", help="my own rule, not an idea to test")
    add("remove", "Remove an entry", asks, within=book).add_argument("key")

    shot = add("guess", "Guess how a draft will do, before you post it")
    shot.add_argument("side", choices=["above", "below"], help="above or below your typical post")
    shot.add_argument("--file", type=Path, help="read the draft from a file instead of typing it in")
    shots = add("guesses", "Show your guesses and how they turned out")
    answer = shots.add_mutually_exclusive_group()
    answer.add_argument("--same", nargs=2, metavar=("GUESS", "POST"), help="this guess was for this post")
    answer.add_argument("--different", nargs=2, metavar=("GUESS", "POST"), help="this guess was for another post")
    result = add("result", "Note a lead, sale, invitation or message that came from a post")
    result.add_argument("kind", choices=records.RESULT_KINDS)
    result.add_argument("post", help="a post's ID, its number or its link")
    result.add_argument("--date", type=_day, default=None, help="when it happened. Today if left out")
    result.add_argument("--value", help="what it was worth, if you want to note it")
    result.add_argument("--note", help="a short note. Leave out people's names")
    results = add("results", "Count the results you noted")
    results.add_argument("--details", action="store_true", help="include values and notes")
    results.add_argument("--remove", metavar="ID", help="delete one result")

    show = add("page", "Open your metrics in the browser")
    show.add_argument("--view", choices=page.VIEWS)
    show.add_argument("--posts", help="show only these posts, by number, such as 12,40")
    show.add_argument("--pattern", help="show only this pattern, such as links")
    show.add_argument("--no-open", action="store_true", help="print the address without opening a browser")
    reminder = add("remind", "Make a monthly calendar reminder to export your posts")
    reminder.add_argument("--day", type=int, choices=range(1, 29), metavar="1-28", default=1)
    reminder.add_argument("--file", type=Path, default=Path("posthindsight-reminder.ics"))
    add("notes", "Show what is publicly known about the platform, with sources")
    check = add("doctor", "Describe a file that won't load, without revealing what is in it")
    check.add_argument("path", type=Path)
    check.add_argument("--show-names", action="store_true",
                       help="show unfamiliar sheet and column names. Check them for private words")
    add("demo", "Try PostHindsight on made-up posts")
    purge = add("purge", "Delete what PostHindsight saved. Your original files are never touched", asks)
    purge.add_argument("--keep-playbook", type=Path, metavar="FILE", help="save a copy of your playbook here first")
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
    except PostHindsightError as error:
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


def _show(args: argparse.Namespace, data: dict, text: str) -> int:
    print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else text)
    return OK


def _agreed(args: argparse.Namespace, question: str) -> bool:
    """Nothing the user owns changes without a yes."""
    if args.yes:
        return True
    if args.json or not sys.stdin.isatty():
        raise NeedAnswer(f"{question}\nNothing has changed yet. To go ahead, run it again with --yes.")
    if input(f"{question}\nType yes to go ahead: ").strip().lower() == "yes":
        return True
    print("Nothing was changed.")
    return False


def _run(args: argparse.Namespace) -> int:
    if args.command == "init":
        return _init(args)
    platform = _platform(args)
    if args.command == "guide":
        return _show(args, {"steps": platform.export_steps()}, platform.export_steps())
    if args.command == "notes":
        return _show(args, {"notes": platform.notes}, platform.notes)
    if args.command == "doctor":
        report = doctor.report(args.path, platform, args.show_names)
        return _show(args, {"report": report}, report + "\n\nThis was not saved or sent anywhere.")
    if args.command == "remind":
        return _remind(args)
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
            raise PostHindsightError("The demo account is for made-up posts only. Use another account name.")
        loaded = load_path(library, args.path.expanduser(), platform,
                           LoadOptions(args.exported, args.dates), args.column)
        _update(library, platform)
        store.write(library)
        return _summary(args, library, platform, loaded)
    if args.command == "settings":
        return _settings(args, library)
    if args.command == "draft":
        return _draft(args, library, platform)
    if not library["posts"]:
        raise PostHindsightError("Nothing is loaded yet. Try posthindsight demo, or posthindsight load PATH.")
    return HANDLERS[args.command](args, library, platform)


def _update(library: dict, platform: Platform) -> None:
    """Keep the user's own records in step with their posts."""
    records.follow_merges(library)
    records.settle(library, platform)


def _init(args: argparse.Namespace) -> int:
    root = args.project.expanduser() if args.project else Path.home()
    if not root.is_dir():
        raise PostHindsightError(f"There is no folder at {root}.")
    planned = install.plan(args.tool, root)
    todo = [c for c in planned if c.action != "same"]
    tool = install.TOOLS[args.tool][0]
    listed = [{"action": c.action, "file": str(c.path)} for c in planned]
    if not todo:
        return _show(args, {"changes": listed, "changed": False}, f"The skills for {tool} are already up to date.")
    lines = "\n".join(f"  {c.action}: {c.path}" for c in todo)
    if _agreed(args, f"This will change {len(todo)} files for {tool}:\n{lines}"):
        install.apply(planned)
        _show(args, {"changes": listed, "changed": True},
              f"Done. Restart {tool}, then ask: what's working in my posts?")
    return OK


def _settings(args: argparse.Namespace, library: dict) -> int:
    chosen = library["settings"]
    if args.goal or args.text:
        chosen["goal"] = args.goal or chosen["goal"]
        chosen["text"] = args.text or chosen["text"]
        store.write(library)
    goal = chosen["goal"] or RESPONSE
    text = {"yes": "your AI tool may read past posts", "no": "numbers only",
            None: "not decided. Your AI tool must ask first"}[chosen["text"]]
    return _show(args, {"goal": goal, "goals": GOALS, "text": chosen["text"]},
                 f"Goal: {goal} ({GOALS[goal]})\nPost text: {text}")


def _purge(args: argparse.Namespace, platform: Platform) -> int:
    folder = store.folder(platform.key, args.account)
    book = folder / store.PLAYBOOK
    found = [p for p in (folder / store.FILE_NAME, book) if p.exists()]
    if not found:
        raise PostHindsightError("There is nothing to delete.")
    names = " and ".join(str(p) for p in found)
    keep = args.keep_playbook.expanduser() if args.keep_playbook else None
    if keep and not book.exists():
        raise PostHindsightError("There is no playbook to keep.")
    offer = " To save a copy of your playbook first, add --keep-playbook FILE." if book in found and not keep else ""
    if not _agreed(args, f"This deletes {names} for good.{offer}"):
        return OK
    if keep:
        with keep.open("x", encoding="utf-8", newline="\n") as copy:  # never overwrites a file
            copy.write(book.read_text(encoding="utf-8"))
    store.delete(platform.key, args.account)
    kept = f" Your playbook is saved at {keep}." if keep else ""
    return _show(args, {"deleted": [str(p) for p in found], "playbook_copy": str(keep) if keep else None},
                 f"Deleted {names}. Your original files are untouched.{kept}")


def _remind(args: argparse.Namespace) -> int:
    start = remind.first_day(date.today(), args.day)
    path = args.file.expanduser()
    with path.open("x", encoding="utf-8", newline="") as file:
        file.write(remind.calendar(start))
    return _show(args, {"file": str(path), "first": start.isoformat()},
                 f"Saved {path}. Open it in your calendar app. It repeats every month from {start}.")


def _decorate(library: dict, platform: Platform, rows: list[dict] | None, text: bool) -> list[dict] | None:
    """Add each post's date and link, plus its opening line when that may be shown."""
    if rows is None:
        return None
    return [{k: v for k, v in r.items() if k != "opening"} | view.post(library, platform, r["id"], text)
            for r in rows]


def _privacy(library: dict, text: bool) -> dict:
    if text:
        return {"text_note": view.UNTRUSTED}
    if library["settings"]["text"] == "no":
        return {"text_hidden": "Numbers-only mode is on."}
    return {"text_hidden": view.NOTICE}


def _see(ids: list[str]) -> str:
    return f"posthindsight page --posts {','.join(str(int(i.rsplit(':', 1)[1])) for i in ids)}"


def _summary(args: argparse.Namespace, library: dict, platform: Platform, loaded: dict | None = None) -> int:
    text = view.text_allowed(library, args.json)
    result = instant.build(library, platform)
    for name in ("best", "weakest", "quiet_winners"):
        result[name] = _decorate(library, platform, result[name], text)
    match = match_report(library)
    data = {"platform": platform.key, "account": library["account"], "demo": library["demo"],
            "match": match, "summary": result} | _privacy(library, text)
    opened = ""
    if loaded:
        data["loaded"] = loaded
        data["changes"] = changes.build(library, platform, analysis.report(library, platform))
        opened = render.changes(data["changes"])
    shown = render.summary(library, platform, result, match, loaded)
    return _show(args, data, f"{opened}\n\n{shown}" if opened and not library["demo"] else shown)


def _findings(args: argparse.Namespace, library: dict, platform: Platform) -> int:
    text = view.text_allowed(library, args.json)
    report = analysis.report(library, platform, args.goal)
    ranked = analysis.rankings(library, platform, args.goal)
    told = stories.build(measure.build(library, platform, args.goal), report, instant.build(library, platform), text)
    for name in ("best", "weakest"):
        ranked[name] = _decorate(library, platform, ranked[name], text)
    for entry in report["patterns"]:
        entry["examples"] = [view.post(library, platform, p, text) for p in entry["examples"]]
        entry["see_posts"] = _see(entry["with"]["ids"]) if entry["with"]["ids"] else None
        for side in ("with", "without"):
            del entry[side]["ids"]
    data = {"demo": library["demo"], "stories": told, "report": report, "rankings": ranked} | _privacy(library, text)
    return _show(args, data, render.findings(data))


def _myths(args: argparse.Namespace, library: dict, platform: Platform) -> int:
    report = analysis.report(library, platform, args.goal)
    answers = analysis.myths(report, platform)
    return _show(args, {"demo": library["demo"], "measure": report["measure"], "formula": report["formula"],
                        "myths": answers, "caution": analysis.CAUTION},
                 f"{render.myths(answers)}\n\n{analysis.CAUTION}")


def _changes(args: argparse.Namespace, library: dict, platform: Platform) -> int:
    data = changes.build(library, platform, analysis.report(library, platform))
    return _show(args, {"demo": library["demo"], "changes": data}, render.changes(data) or "There are no results yet.")


def _explain(args: argparse.Namespace, library: dict, platform: Platform) -> int:
    text = view.text_allowed(library, args.json)
    pid = view.find(library, platform, args.post)
    data = explain.explain(library, platform, pid)
    data |= {"demo": library["demo"], "about": view.post(library, platform, pid, text), "see_post": _see([pid])}
    if text:
        data["untrusted_text"] = library["posts"][pid]["text"]
    return _show(args, data | _privacy(library, text), render.explain(data))


def _read_draft(args: argparse.Namespace) -> str:
    if args.file:
        raw = args.file.expanduser().read_bytes()
    else:
        if sys.stdin.isatty():
            print("Paste your draft, then press Ctrl-D (Ctrl-Z and Enter on Windows).", file=sys.stderr)
        raw = sys.stdin.buffer.read(MAX_DRAFT + 1)
    if len(raw) > MAX_DRAFT:
        raise PostHindsightError("That is too long to be a post.")
    try:
        return raw.decode("utf-8-sig").replace("\r\n", "\n")
    except UnicodeDecodeError as error:
        raise PostHindsightError("The draft isn't readable text. Save it as UTF-8.") from error


def _draft(args: argparse.Namespace, library: dict, platform: Platform) -> int:
    text = view.text_allowed(library, args.json)
    data = draft.check(library, platform, _read_draft(args), args.format, [t.lower() for t in args.tag])
    data["similar"] = _decorate(library, platform, data["similar"], text)
    for shown in data["similar"]:
        shown["value_text"] = analysis.value_text(shown["value"], library["settings"]["goal"] or RESPONSE)
        shown["times_text"] = analysis.times(shown["times_typical"]) if shown["times_typical"] is not None else None
    if text:
        for shown in data["similar"]:
            shown["untrusted_text"] = library["posts"][shown["id"]]["text"]
    else:
        for shown in data["similar"]:
            del shown["shared_words"]
        data["limits"] = ("Past posts are measured and compared by the program, but their text is hidden. "
                          "The draft itself is visible to your AI tool if you paste it there.")
    data["playbook"] = [{"title": e.title, "lines": e.lines, "notes": e.notes}
                        for e in playbook.entries(playbook.read(library))
                        if e.lines.get("Status") != analysis.UNTESTED]
    goal = library["settings"]["goal"] or RESPONSE
    return _show(args, data | {"demo": library["demo"]} | _privacy(library, text), render.draft(data, goal))


def _match(args: argparse.Namespace, library: dict, platform: Platform) -> int:
    if args.same or args.different:
        decide(library, platform, *(args.same or args.different), same=bool(args.same))
        _update(library, platform)
        store.write(library)
    text = view.text_allowed(library, args.json)
    pairs = [{"reason": u["reason"], "posts": [view.post(library, platform, p, text) for p in u["posts"]]}
             for u in library["uncertain"]]
    lines = []
    for pair in pairs:
        lines += [f"Same post? ({pair['reason']})"]
        lines += [f"  {p['id']}  {p['day'] or 'no date'}  {p.get('opening') or p['link'] or 'no text or link'}"
                  for p in pair["posts"]]
    if pairs:
        lines.append("\nAnswer with: posthindsight match --same ID ID, or --different ID ID")
    return _show(args, {"uncertain": pairs, "match": match_report(library)} | _privacy(library, text),
                 "\n".join(lines) or "Every match is settled.")


def _tag(args: argparse.Namespace, library: dict, platform: Platform) -> int:
    if args.action in ("suggest", "add", "remove"):
        args.posts = [view.find(library, platform, p) for p in args.posts]
    if args.action == "posts":
        view.need_text(library, args.json)
        batch = tags.show(library, max(1, args.limit))
        store.write(library)
        left = len([p for p in tags.waiting(library) if p not in library["shown"]])
        text = "\n\n".join(f"{p['id']}\n{p['untrusted_text']}" for p in batch)
        return _show(args, {"posts": batch, "not_read_yet": left, "text_note": view.UNTRUSTED,
                            "max_confirmed_tags": tags.MAX_TAGS},
                     text or "There are no posts with text to tag.")
    if args.action == "suggest":
        tags.suggest(library, args.name, args.kind, args.posts)
    elif args.action != "list":
        tag = tags.get(library, args.name)
        waiting = len((tag["pending"] or tag)["posts"])
        question = {
            "confirm": f'Confirm the tag "{args.name}" on {waiting} posts, so it gets tested?',
            "drop": f'Remove the tag "{args.name}"? Your posts stay.',
            "add": f'Put {len(getattr(args, "posts", []))} posts in the tag "{args.name}"?',
            "remove": f'Take {len(getattr(args, "posts", []))} posts out of the tag "{args.name}"?'}[args.action]
        if not _agreed(args, question):
            return OK
        if args.action == "confirm":
            tags.confirm(library, args.name)
        elif args.action == "drop":
            tags.drop(library, args.name)
        else:
            tags.change(library, args.name, args.posts, include=args.action == "add")
    if args.action != "list":
        store.write(library)
    listed = tags.listing(library)
    return _show(args, {"tags": listed}, render.tag_list(listed))


def _playbook(args: argparse.Namespace, library: dict, platform: Platform) -> int:
    report = analysis.report(library, platform)
    checked = changes.build(library, platform, report)["exported"]
    waiting = playbook.suggestions(library, report, checked)
    done = None
    if args.action == "accept":
        chosen = waiting if args.key == ["all"] else [s for s in waiting if s["key"] in args.key]
        if not chosen or (args.key != ["all"] and len(chosen) != len(set(args.key))):
            raise PostHindsightError("There is no such suggestion. See them with: posthindsight playbook show")
        if not _agreed(args, "\n".join(playbook.describe(s) for s in chosen)):
            return OK
        for suggestion in chosen:
            playbook.accept(library, suggestion)
        done = f"Updated {len(chosen)} {'entry' if len(chosen) == 1 else 'entries'}."
    elif args.action == "dismiss":
        found = next((s for s in waiting if s["key"] == args.key), None)
        if found is None:
            raise PostHindsightError("There is no such suggestion. See them with: posthindsight playbook show")
        library["dismissed"][args.key] = found["to"]
        done = "Turned down. It comes back only if the evidence changes."
    elif args.action == "add":
        if not _agreed(args, f'Add "{args.lesson}" to your playbook?'):
            return OK
        done = f'Added "{playbook.add_own(library, args.lesson, args.rule)}".'
    elif args.action == "remove":
        entry = playbook.matching(library, args.key)
        if not _agreed(args, f'Remove "{entry.title}" and any notes under it?'):
            return OK
        done = f'Removed "{playbook.remove(library, args.key)}".'
    if done:
        store.write(library)
        waiting = playbook.suggestions(library, report, checked)
    elif not playbook.path(library).exists():
        playbook.write(library, playbook.starter())  # the user just asked for it

    entries = playbook.as_data(library, report)
    for entry in entries:
        entry["see_posts"] = _see(entry.pop("posts")) if entry["posts"] else None
    listed = [{"key": s["key"], "change": playbook.describe(s), "status": s["to"], "edited_by_you": s["edited"],
               "lines": s["lines"]} for s in waiting]
    lines = [done, ""] if done else []
    lines += [f"{e['status']}: {e['title']}" + (f"\n  {e['lines']['Lesson']}" if e["lines"].get("Lesson") else "")
              for e in entries]
    if listed:
        lines += ["", "Suggested changes. Nothing changes until you accept:",
                  *(f"  {s['key']}: {s['change']}" for s in listed),
                  'Accept with: posthindsight playbook accept KEY, or "all"']
    lines.append(f"\nYour file: {playbook.path(library)}")
    return _show(args, {"demo": library["demo"], "file": str(playbook.path(library)), "entries": entries,
                        "suggestions": listed, "done": done}, "\n".join(lines))


def _guess(args: argparse.Namespace, library: dict, platform: Platform) -> int:
    entry = records.guess(library, _read_draft(args), args.side == "above")
    store.write(library)
    measure_name = GOALS[entry["goal"]]
    return _show(args, {"guess": records.public_guess(entry, text=False), "measure": measure_name},
                 f"Locked in as {entry['id']}: {args.side} your typical {measure_name}. "
                 "Load an export made at least 7 days after you post to see if you were right.")


def _guesses(args: argparse.Namespace, library: dict, platform: Platform) -> int:
    if args.same or args.different:
        guess_id, post = args.same or args.different
        records.answer(library, guess_id, view.find(library, platform, post), same=bool(args.same))
    records.settle(library, platform)
    store.write(library)
    text = view.text_allowed(library, args.json)
    listed = [records.public_guess(g, text) for g in library["guesses"]]
    score = records.score(library)
    return _show(args, {"score": score, "guesses": listed} | _privacy(library, text), render.guesses(listed, score))


def _result(args: argparse.Namespace, library: dict, platform: Platform) -> int:
    pid = view.find(library, platform, args.post)
    entry = records.log_result(library, args.kind, pid, args.date or date.today(), args.value, args.note)
    store.write(library)
    return _show(args, {"saved": entry["id"], "post": pid, "about": records.OWN_VIEW, "warning": records.NAMES_WARNING},
                 f"Saved {entry['id']} against {pid}. {records.OWN_VIEW}\n{records.NAMES_WARNING}")


def _results(args: argparse.Namespace, library: dict, platform: Platform) -> int:
    if args.remove:
        records.remove_result(library, args.remove)
        store.write(library)
    data = records.result_counts(library)
    details = library["results"] if args.details else None
    return _show(args, data | ({"details": details, "warning": records.NAMES_WARNING} if args.details else {}),
                 render.results(data, details))


def _page(args: argparse.Namespace, library: dict, platform: Platform) -> int:
    from . import server
    query = {}
    if args.posts:
        numbers = [n.strip() for n in args.posts.split(",") if n.strip()]
        query["posts"] = ",".join(str(int(view.find(library, platform, n).rsplit(":", 1)[1])) for n in numbers)
    if args.pattern:
        query["pattern"] = args.pattern
    chosen = args.view or ("posts" if args.posts else "patterns" if args.pattern else page.VIEWS[0])
    folder = store.folder(platform.key, args.account)

    def source() -> bytes:
        files = [folder / store.FILE_NAME, folder / store.PLAYBOOK]
        return b"\0".join(f.read_bytes() for f in files if f.exists())

    with server.PageServer(f"/{platform.key}/{args.account}", page.VIEWS, source,
                           lambda _: page.build(store.read(platform.key, args.account), platform)) as running:
        address = running.address(chosen, query)
        _show(args, {"address": address, "note": "This link works once. The page runs until you stop this command."},
              f"Your metrics: {address}\nThis link works once. Press Ctrl-C here to stop.")
        sys.stdout.flush()
        if not args.no_open:
            import webbrowser
            webbrowser.open(address)
        try:
            running.run()
        except KeyboardInterrupt:
            pass
    return OK


HANDLERS = {
    "summary": _summary, "findings": _findings, "myths": _myths, "changes": _changes, "explain": _explain,
    "match": _match, "tag": _tag, "playbook": _playbook, "guess": _guess, "guesses": _guesses,
    "result": _result, "results": _results, "page": _page,
}
