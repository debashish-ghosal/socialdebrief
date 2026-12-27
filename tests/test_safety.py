"""PRD sections 9 and 13."""

import io
import os
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

import socialdebrief
from socialdebrief import cli
from socialdebrief.core import files, store
from socialdebrief.core.loading import load_files
from socialdebrief.core.model import Batch, LoadOptions, Record
from socialdebrief.platforms import PLATFORMS
from socialdebrief.platforms.linkedin import demo

SOURCE = Path(socialdebrief.__file__).parent
DAY = ("--exported", "2026-05-31")


def test_n1_core_knows_no_platform():
    for file in (SOURCE / "core").glob("*.py"):
        assert not re.search("linkedin|facebook|ugcpost|urn:li", file.read_text(encoding="utf-8"), re.I), file.name


def test_x1_and_x9_no_networking_code():
    banned = r"^\s*(?:import|from) +(socket|ssl|http|urllib\.request|ftplib|smtplib|asyncio|requests|httpx|aiohttp)\b"
    for file in SOURCE.rglob("*.py"):
        text = file.read_text(encoding="utf-8")
        if file.name == "server.py":  # it may listen on this computer, but never connect out
            text = re.sub(r"^from http\.(cookies|server) import .*$", "", text, flags=re.M)
        assert not re.search(banned, text, re.M), file.name


class Toy:
    """N2: a made-up platform that needs no change to the core."""
    key, name = "toy", "Toy"
    response_metrics = ("reactions", "comments")
    metric_labels, formats = {}, {}
    save_metrics = ("saves",)
    myths = ()
    notes = "nothing known"
    known_names = frozenset()
    same_moment, maybe_moment = 1.0, 2.0

    def may_open(self, name): return name.endswith(".toy")
    def is_private(self, book): return False
    def aliases_from_link(self, link): return ()
    def created_from_alias(self, alias): return None
    def link_without_words(self, link): return None
    def explain_empty(self, names): return "nothing"
    def export_steps(self): return "steps"
    def demo_files(self): return {}

    def load(self, file, book, options):
        records = [Record((f"toy:note:{r[0]}",), day=r[1],
                          metrics={"impressions": int(r[2]), "reactions": 1, "comments": 0})
                   for r in book.sheets[0].rows[1:]]
        return Batch("Toy notes", file.digest, records, has_metrics=True, exported=options.exported)


def test_n2_a_new_platform_needs_no_core_change(tmp_path, run, monkeypatch):
    monkeypatch.setitem(PLATFORMS, "toy", Toy())
    file = tmp_path / "a.toy"
    file.write_text("id,day,seen\n" + "".join(f"{i},2026-04-{i:02},{i * 10}\n" for i in range(1, 11)))
    code, out = run("load", file, "--platform", "toy", *DAY)
    assert code == 0 and out["summary"]["best"][0]["id"] == "toy:post:000010"
    assert run("summary")[1]["platform"] == "toy"  # N4: the only platform with data
    run("demo", "--platform", "linkedin")
    assert run("summary", "--account", "demo")[1]["platform"] == "linkedin"
    assert run("summary", "--account", "nobody")[0] == 3


@pytest.mark.parametrize("name", ["../../Shares.csv", "/etc/Shares.csv", "..\\Shares.csv", "C:\\Shares.csv"])
def test_x4_paths_outside_the_folder_are_ignored(tmp_path, made, run, name):
    path = tmp_path / "bad.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(name, made().archive())
    assert run("load", path)[0] == 1


def test_x4_huge_entries_are_refused(tmp_path, run, monkeypatch):
    monkeypatch.setattr(files.read_member, "__defaults__", (1000,))
    path = tmp_path / "big.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("Shares.csv", b"0" * 5000)
    code, out = run("load", path)
    assert code == 1 and "too large" in out["error"]


def test_x4_too_many_entries_are_refused(tmp_path, run, monkeypatch):
    monkeypatch.setattr(files, "MAX_ENTRIES", 3)
    path = tmp_path / "many.zip"
    with zipfile.ZipFile(path, "w") as archive:
        for i in range(5):
            archive.writestr(f"{i}.csv", b"")
    code, out = run("load", path)
    assert code == 1 and "too many files" in out["error"]


def test_x4_xml_entities_are_refused(tmp_path, made, run):
    source = zipfile.ZipFile(io.BytesIO(made().metrics()))
    path = tmp_path / "bomb.xlsx"
    with zipfile.ZipFile(path, "w") as archive:
        for name in source.namelist():
            data = source.read(name)
            if name == "xl/workbook.xml":
                data = data.replace(b"?>", b'?><!DOCTYPE x [<!ENTITY a "aaaa">]>', 1)
            archive.writestr(name, data)
    code, out = run("load", path, *DAY)
    assert code == 1 and "unsafe" in out["error"]


@pytest.mark.parametrize("data", [b"", b"PK\x03\x04junk", b"\x00\x01\x02", b"\xff\xfe\x00", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"])
def test_broken_files_give_plain_errors(tmp_path, run, data):
    file = tmp_path / "x.xlsx"
    file.write_bytes(data)
    code, out = run("load", file, *DAY)
    assert code == 1 and out["error"]


def test_links_are_only_linkedin_links(tmp_path, made, run, library):
    rows = made(8).metric_rows()
    rows[1][0] = rows[1][0].replace("https://www.linkedin.com", "https://evil.example")
    rows[2][0] = rows[2][0].replace("https://www.linkedin.com", "javascript:alert(1)//")
    file = tmp_path / "a.xlsx"
    file.write_bytes(demo.workbook({"POST PERFORMANCE": rows}))
    run("load", file, *DAY)
    links = [p["link"] for p in library()["posts"].values()]
    assert links.count(None) == 2 and all(x is None or x.startswith("https://www.linkedin.com/") for x in links)


@pytest.mark.skipif(os.name != "posix", reason="Windows uses the user's own profile folder")
def test_x6_only_the_owner_can_read(tmp_path, made, run, private_home):
    run("demo")
    for path in [private_home, *private_home.rglob("*")]:
        assert path.stat().st_mode & 0o077 == 0, path


@pytest.mark.parametrize("name", ["../x", "a/b", "", "A B", "."])
def test_account_names_cant_leave_the_folder(name):
    with pytest.raises(store.SocialDebriefError):
        store.folder("linkedin", name)


def test_a_failed_save_keeps_the_old_data(run, private_home, monkeypatch):
    run("demo")
    path = next(private_home.rglob("library.json"))
    before = path.read_bytes()
    monkeypatch.setattr(store.json, "dump", lambda *a, **k: (_ for _ in ()).throw(OSError(28, "No space left")))
    assert run("demo")[0] == 1
    assert path.read_bytes() == before and list(path.parent.iterdir()) == [path]


def test_x8_purge_asks_and_never_touches_the_export(tmp_path, made, run, private_home):
    file = tmp_path / "a.xlsx"
    file.write_bytes(made().metrics())
    run("load", file, *DAY)
    code, out = run("purge")
    assert code == 3 and "--yes" in out["question"] and list(private_home.rglob("library.json"))
    assert run("purge", "--yes")[0] == 0
    assert not list(private_home.rglob("library.json")) and file.exists()
    assert run("purge", "--yes")[0] == 1


def test_demo_is_marked_and_kept_apart(tmp_path, made, run, library, capsys):
    code, out = run("demo")
    assert code == 0 and out["demo"] and out["match"]["rate"] == 1
    # Made-up links could lead to a stranger's post, so they are never shown.
    assert all(r["link"] is None for r in out["summary"]["best"])
    assert cli.main(["summary", "--account", "demo"]) == 0
    assert capsys.readouterr().out.startswith("DEMO")
    assert library()["posts"] == {}
    file = tmp_path / "a.xlsx"
    file.write_bytes(made().metrics())
    assert run("load", file, *DAY, "--account", "demo")[0] == 1


def test_a6_same_input_gives_the_same_result(run, private_home):
    run("demo")
    path = next(private_home.rglob("library.json"))
    first = path.read_bytes()
    assert run("demo")[0] == 0 and path.read_bytes() == first


def test_a_thousand_posts_load_quickly(made):
    import time
    m = made(1000)
    library = store.empty("linkedin", "default")
    start = time.perf_counter()
    load_files(library, [files.SourceFile("a", m.metrics()), files.SourceFile("b", m.archive())],
               PLATFORMS["linkedin"], LoadOptions(exported=m.moments[0].date()))
    assert len(library["posts"]) == 1000 and time.perf_counter() - start < 10


def test_n3_numbers_are_never_mixed_across_platforms(run, private_home):
    """Every result is built from one library, and a library holds one platform's posts."""
    options = [a for command in cli._parser()._subparsers._group_actions[0].choices.values()
               for a in command._actions if "--platform" in a.option_strings]
    assert options and all(a.nargs is None for a in options)  # one platform at a time, never a list
    assert run("demo")[0] == 0
    posts = store.read("linkedin", "demo")["posts"]
    assert posts and all(pid.startswith("linkedin:post:") for pid in posts)


def test_n5_outside_plugins_are_not_loaded():
    for file in SOURCE.rglob("*.py"):
        text = file.read_text(encoding="utf-8")
        assert not re.search(r"entry_points|import_module|__import__|spec_from_file|runpy|\bexec\(|\beval\(", text), file.name
    assert all(type(p).__module__.startswith("socialdebrief.platforms.") for p in PLATFORMS.values())


def test_x7_no_export_files_are_in_the_repo():
    root = Path(__file__).parents[1]
    if not (root / ".git").exists() or not shutil.which("git"):
        pytest.skip("not a git clone")

    def git(*args, **more):
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, **more).stdout.split("\n")
    kept = [n for n in git("ls-files") if re.search(r"\.(csv|xlsx?|zip|ics)$|playbook\.md$|library\.json$", n, re.I)]
    assert kept == []
    real = ["Shares.csv", "Shares_123456.csv", "messages.csv", "Connections.csv", "posts.xlsx", "Complete_1.zip",
            "PostPerformance_2030-01-01_2030-12-31.xlsx", "PostPerformance_copy.csv", "Basic_LinkedInDataExport_01-01-2030.csv"]
    assert set(real) <= set(git("check-ignore", "--no-index", *real))


def test_drafts_can_be_piped_in_without_a_file():
    for name in ("check-draft", "call-shot"):
        text = (SOURCE / "skills" / f"socialdebrief-{name}" / "SKILL.md").read_text(encoding="utf-8")
        assert "<<'DRAFT'" in text and "--file" not in text
