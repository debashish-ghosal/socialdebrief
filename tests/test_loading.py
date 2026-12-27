"""PRD section 8.1. Each test names the requirement it covers."""

import csv
import io
import json
import zipfile
from datetime import timedelta

import pytest

from socialdebrief.core import files, store
from socialdebrief.platforms.linkedin import clean_text, demo

DAY = ("--exported", "2026-05-31")


def put(folder, **contents):
    folder.mkdir(exist_ok=True)
    for name, data in contents.items():
        (folder / name.replace("__", ".")).write_bytes(data)
    return folder


def zipped(path, entries):
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return path


def posts_only(library):
    """Everything about the posts except which file came first."""
    return sorted(json.dumps({k: v for k, v in p.items() if k != "former_ids"}, sort_keys=True)
                  for p in library["posts"].values())


def test_l1_files_are_recognised_by_content(tmp_path, made, run):
    file = tmp_path / "holiday photos.bin"
    file.write_bytes(made().metrics())
    code, out = run("load", file, *DAY)
    assert code == 0 and out["loaded"]["files"][0]["label"] == "LinkedIn post performance"


def test_l2_folder_zip_and_single_files_agree(tmp_path, made, run, library):
    m = made()
    names = {"perf.xlsx": m.metrics(), "Shares.csv": m.archive()}
    folder = tmp_path / "folder"
    folder.mkdir()
    for name, data in names.items():
        (folder / name).write_bytes(data)
    archive = zipped(tmp_path / "export.zip", {f"inner/{k}": v for k, v in names.items()})
    assert run("load", folder, *DAY, "--account", "a")[0] == 0
    assert run("load", archive, *DAY, "--account", "b")[0] == 0
    for name in names:
        assert run("load", folder / name, *DAY, "--account", "c")[0] == 0
    assert posts_only(library("a")) == posts_only(library("b")) == posts_only(library("c"))
    assert len(library("a")["posts"]) == 12


def test_l3_private_files_are_never_opened(tmp_path, made, run, monkeypatch):
    m = made()
    private = ["messages.csv", "Connections.csv", "Contacts.csv", "Invitations.csv", "Profile.csv",
               "Reactions.csv", "guide_messages.csv", "Posted_messages.csv", "Email Addresses.csv"]
    entries = {name: b"PRIVATE" for name in private} | {"Shares.csv": m.archive()}
    archive = zipped(tmp_path / "export.zip", entries)
    folder = tmp_path / "folder"
    folder.mkdir()
    for name, data in entries.items():
        (folder / name).write_bytes(data)

    opened = []
    real_member, real_path = files.read_member, files._read_path
    monkeypatch.setattr(files, "read_member", lambda a, n, *r: opened.append(n) or real_member(a, n, *r))
    monkeypatch.setattr(files, "_read_path", lambda p: opened.append(p.name) or real_path(p))
    assert run("load", archive)[0] == 0
    assert run("load", folder)[0] == 0
    assert set(opened) == {"export.zip", "Shares.csv"}


@pytest.mark.parametrize("header", [
    ["CONVERSATION ID", "FROM", "CONTENT"], ["First Name", "Last Name", "URL", "Connected On"]])
def test_l3_private_files_are_refused_even_when_renamed(tmp_path, run, header):
    file = tmp_path / "posts.csv"
    file.write_text(",".join(header) + "\na,b,c,d\n")
    code, out = run("load", file)
    assert code == 1 and "never loads" in out["error"]


@pytest.mark.parametrize("missing", ["", "-", "—", None])
def test_l4_missing_is_not_zero(tmp_path, made, run, library, missing):
    m = made()
    rows = m.metric_rows()
    rows[1][6] = missing  # reactions
    rows[2][6] = 0
    file = tmp_path / "a.xlsx"
    file.write_bytes(demo.workbook({"POST PERFORMANCE": rows}))
    assert run("load", file, *DAY)[0] == 0
    found = [p["snapshots"][0]["metrics"] for _, p in sorted(library()["posts"].items())]
    assert "reactions" not in found[0] and found[1]["reactions"] == 0


def test_l5_unknown_layout_changes_nothing(tmp_path, run, private_home):
    unknown = demo.workbook({"Data": [["Foo", "Bar"], [1, 2]]})
    folder = put(tmp_path / "f", a__xlsx=unknown)
    code, out = run("load", folder, *DAY)
    assert code == 3 and out["changed"] is False
    assert not private_home.exists()


def test_l5_an_unrelated_file_beside_an_export_is_named_and_left_out(tmp_path, made, run, library):
    folder = put(tmp_path / "f", a__xlsx=made().metrics(), b__xlsx=demo.workbook({"Data": [["Foo", "Bar"], [1, 2]]}),
                 c__xlsx=demo.workbook({"One": [["A"], [1]], "Two": [["B"], [2]]}))
    code, out = run("load", folder, *DAY)
    notes = " ".join(out["loaded"]["notes"])
    assert code == 0 and "b.xlsx" in notes and "c.xlsx" in notes and len(library()["posts"]) == 12


def test_l5_a_bad_number_stops_the_whole_file(tmp_path, made, run, private_home):
    rows = made().metric_rows()
    rows[5][3] = "about 900"
    file = tmp_path / "a.xlsx"
    file.write_bytes(demo.workbook({"POST PERFORMANCE": rows}))
    code, out = run("load", file, *DAY)
    assert code == 1 and "impressions" in out["error"] and not private_home.exists()


def unclear_dates(made, with_ids):
    """Posts on days that read both ways, such as 3/4/2026."""
    m = made(3)
    rows = m.metric_rows()
    for i, row in enumerate(rows[1:]):
        m.moments[i] = m.moments[i].replace(month=4, day=3 + i)
        link = m.activity(i) if with_ids else f"urn:li:activity:{100000000000000 + i}"
        row[0] = f"https://www.linkedin.com/feed/update/{link}"
        row[1] = f"{3 + i}/4/2026"
    return demo.workbook({"POST PERFORMANCE": rows})


def test_l6_unclear_dates_ask(tmp_path, made, run, library):
    file = tmp_path / "a.xlsx"
    file.write_bytes(unclear_dates(made, with_ids=False))
    code, out = run("load", file, *DAY)
    assert code == 3 and "--dates" in out["question"]
    assert run("load", file, *DAY, "--dates", "dmy")[0] == 0
    assert {p["day"] for p in library()["posts"].values()} == {"2026-04-03", "2026-04-04", "2026-04-05"}


def test_l6_times_in_ids_settle_the_order(tmp_path, made, run, library):
    file = tmp_path / "a.xlsx"
    file.write_bytes(unclear_dates(made, with_ids=True))
    assert run("load", file, *DAY)[0] == 0
    assert {p["day"] for p in library()["posts"].values()} == {"2026-04-03", "2026-04-04", "2026-04-05"}


def test_l6_times_that_fit_neither_order_still_ask(tmp_path, made, run):
    m = made(3)
    rows = m.metric_rows()  # IDs from May 2026
    for i, row in enumerate(rows[1:]):
        row[1] = f"{3 + i}/4/2026"
    file = tmp_path / "a.xlsx"
    file.write_bytes(demo.workbook({"POST PERFORMANCE": rows}))
    code, out = run("load", file, *DAY)
    assert code == 3 and "--dates" in out["question"]


def test_a_few_scheduled_posts_dont_block_a_file(tmp_path, made, run):
    m = made()
    rows = m.metric_rows()
    rows[1][1] = "5/28/2026"  # published eight days after its ID was made
    file = tmp_path / "a.xlsx"
    file.write_bytes(demo.workbook({"POST PERFORMANCE": rows}))
    assert run("load", file, *DAY)[0] == 0


def test_l7_loading_twice_changes_nothing(tmp_path, made, run, private_home):
    m = made()
    folder = put(tmp_path / "f", a__xlsx=m.metrics(), Shares__csv=m.archive())
    run("load", folder, *DAY)
    before = next(private_home.rglob("library.json")).read_bytes()
    code, out = run("load", folder)  # the date is remembered
    assert code == 0 and all(f["already_loaded"] for f in out["loaded"]["files"])
    assert next(private_home.rglob("library.json")).read_bytes() == before


@pytest.mark.parametrize("count,warned", [(5, True), (6, False)])
def test_l8_warns_about_load_more(tmp_path, made, run, count, warned):
    file = tmp_path / "a.xlsx"
    file.write_bytes(made(count).metrics())
    _, out = run("load", file, *DAY)
    assert any("Load more" in n for n in out["loaded"]["notes"]) is warned


def top_posts(m, note_rows=0):
    header = ["Post URL", "Post publish date", "Engagements", None,
              "Post URL", "Post publish date", "Impressions"]
    rows = [["Maximum of 50 posts available to include in this list"], []][:note_rows] + [header]
    for i in range(len(m.moments)):
        j = len(m.moments) - 1 - i  # the two tables are sorted differently
        a, b = m.moments[i], m.moments[j]
        rows.append([f"https://www.linkedin.com/feed/update/{m.activity(i)}", f"{a.month}/{a.day}/{a.year}", 30,
                     None, f"https://www.linkedin.com/feed/update/{m.activity(j)}",
                     f"{b.month}/{b.day}/{b.year}", 1000 + j])
    return {"DISCOVERY": [["Overall Performance", "6/1/2025 - 5/31/2026"], ["Impressions", 9999]], "TOP POSTS": rows}


@pytest.mark.parametrize("note_rows", [0, 2])
def test_l9_top_posts_hide_the_weakest_list(tmp_path, made, run, library, note_rows):
    file = tmp_path / "a.xlsx"
    file.write_bytes(demo.workbook(top_posts(made(), note_rows)))
    code, out = run("load", file)  # the period in the file gives the date
    assert code == 0 and out["summary"]["top_only"] and out["summary"]["weakest"] is None
    assert any("only your top posts" in n for n in out["loaded"]["notes"])
    assert {p["snapshots"][0]["exported"] for p in library()["posts"].values()} == {"2026-05-31"}
    assert all(set(p["snapshots"][0]["metrics"]) == {"engagements", "impressions"}
               for p in library()["posts"].values())


def test_l10_lifetime_and_range_totals_never_mix(tmp_path, made, run, library):
    m = made()
    a, b = tmp_path / "a.xlsx", tmp_path / "b.xlsx"
    a.write_bytes(demo.workbook(top_posts(m)))
    b.write_bytes(m.metrics(only=range(6)))
    run("load", a)
    _, out = run("load", b, *DAY)
    assert len(library()["posts"]) == 12
    assert out["summary"]["scope"] == "lifetime"
    assert out["summary"]["posts_compared"] == 6  # the other six only have range totals


def test_l10_two_date_ranges_never_mix(tmp_path, made, run):
    old, new = top_posts(made(12)), top_posts(made(8, base=made().__dict__["moments"][0] + timedelta(days=40)))
    new["DISCOVERY"][0][1] = "7/1/2025 - 7/31/2026"
    for name, sheets in (("a", old), ("b", new)):
        (tmp_path / f"{name}.xlsx").write_bytes(demo.workbook(sheets))
        _, out = run("load", tmp_path / f"{name}.xlsx")
    assert out["summary"]["posts_compared"] == 8


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
def test_l11_history_is_kept_in_any_order(tmp_path, made, run, library, order):
    m = made()
    exports = [(m.metrics(impressions=[100] * 12, only=range(2, 12)), "2026-05-25"),
               (m.metrics(impressions=[300] * 12, only=range(0, 8)), "2026-05-31")]
    for n in order:
        data, day = exports[n]
        (tmp_path / f"{n}.xlsx").write_bytes(data)
        run("load", tmp_path / f"{n}.xlsx", "--exported", day)
    posts = library()["posts"].values()
    assert len(posts) == 12
    history = [[(s["exported"], s["metrics"]["impressions"]) for s in p["snapshots"]] for p in posts]
    assert history.count([("2026-05-25", 100), ("2026-05-31", 300)]) == 6
    assert history.count([("2026-05-25", 100)]) == 4 and history.count([("2026-05-31", 300)]) == 2


def test_l12_asks_for_the_export_date(tmp_path, made, run, private_home):
    file = tmp_path / "a.xlsx"
    file.write_bytes(demo.workbook({"POST PERFORMANCE": made().metric_rows()}, created="2026-05-31T08:00:00Z"))
    code, out = run("load", file)
    assert code == 3 and "--exported 2026-05-31" in out["question"] and not private_home.exists()


def test_l12_rejects_an_impossible_date(tmp_path, made, run):
    file = tmp_path / "a.xlsx"
    file.write_bytes(made().metrics())
    code, out = run("load", file, "--exported", "2026-01-01")
    assert code == 1 and "before the newest post" in out["error"]


def test_l12_a_corrected_date_replaces_the_old_one(tmp_path, made, run, library):
    file = tmp_path / "a.xlsx"
    file.write_bytes(made().metrics())
    run("load", file, "--exported", "2026-05-30")
    run("load", file, "--exported", "2026-05-31")
    assert all([s["exported"] for s in p["snapshots"]] == ["2026-05-31"] for p in library()["posts"].values())


SHEET = ["Posted", "Words", "Views", "Likes", "Notes"]
COLUMNS = ("--column", "date=Posted", "--column", "text=Words", "--column", "impressions=Views",
           "--column", "reactions=Likes")


def sheet_csv(rows, delimiter=","):
    out = io.StringIO()
    csv.writer(out, delimiter=delimiter).writerows([SHEET, *rows])
    return out.getvalue().encode()


@pytest.mark.parametrize("delimiter", [",", ";", "\t"])
def test_l14_columns_must_be_confirmed_once(tmp_path, run, library, private_home, delimiter):
    file = tmp_path / "mine.csv"
    file.write_bytes(sheet_csv([["2026-05-01", "First post", "1,200", 9, "x"],
                                ["2026-05-02", "Second post", 800, "", "x"]], delimiter))
    code, out = run("load", file, *DAY)
    assert code == 3 and "date = Posted" in out["question"] and "Words" not in out["question"]
    assert not private_home.exists()
    assert run("load", file, *DAY, *COLUMNS)[0] == 0
    metrics = [p["snapshots"][0]["metrics"] for _, p in sorted(library()["posts"].items())]
    assert metrics == [{"impressions": 1200, "reactions": 9}, {"impressions": 800}]
    file.write_bytes(sheet_csv([["2026-05-01", "First post", 1500, 12, "x"]], delimiter))
    assert run("load", file, "--exported", "2026-06-09")[0] == 0  # no need to confirm again
    assert len(library()["posts"]) == 2


def test_l14_needs_impressions_and_engagement(tmp_path, run):
    file = tmp_path / "mine.csv"
    file.write_bytes(sheet_csv([["2026-05-01", "First", 1, 2, "x"]]))
    code, out = run("load", file, *DAY, "--column", "date=Posted", "--column", "impressions=Views")
    assert code == 1 and "engagement column" in out["error"]


def test_l15_spreadsheet_and_linkedin_overlap(tmp_path, made, run, library):
    m = made()
    text = "A long enough opening line for post {}".format
    folder = put(tmp_path / "f", a__xlsx=m.metrics(), Shares__csv=m.archive(text=text))
    run("load", folder, *DAY)
    file = tmp_path / "mine.csv"
    file.write_bytes(sheet_csv([[m.moments[i].date(), text(i), 5000, 9, ""] for i in range(12)]))
    run("load", file, "--exported", "2026-06-02", *COLUMNS)
    posts = library()["posts"].values()
    assert len(posts) == 12
    assert all(len(p["loads"]) == 3 and "date and text" in p["matched_by"] for p in posts)


def test_l16_doctor_reveals_nothing(tmp_path, run):
    secret = "SECRETVALUE"
    folder = tmp_path / secret
    folder.mkdir()
    rows = [["Post URL", "Post publish date", "Impressions", f"{secret} column"],
            [f"https://www.linkedin.com/posts/{secret}_x", f"3/4/2026 {secret}", secret, secret]]
    (folder / f"{secret}.xlsx").write_bytes(demo.workbook({f"{secret} sheet": rows}))
    (folder / f"{secret} posts.csv").write_text(f"{secret},{secret} two\n{secret},4\n")
    (folder / "shares.csv").write_bytes(b"\xff" + secret.encode())
    (folder / f"messages {secret}.csv").write_text(secret)
    for path in (folder, folder / "missing", *folder.iterdir()):
        code, out = run("doctor", path)
        assert code == 0 and secret.lower() not in out["report"].lower(), out["report"]
    _, out = run("doctor", folder / f"{secret}.xlsx")
    assert "post url, post publish date, impressions, [unknown name, 18 characters]" in out["report"]
    assert "Failed at" in out["report"]


def test_l17_one_metrics_file_is_enough(tmp_path, made, run):
    m = made()
    rows = m.metric_rows()
    rows[1][3], rows[1][6] = 300, 90  # low reach, strong response, and old enough
    file = tmp_path / "a.xlsx"
    file.write_bytes(demo.workbook({"POST PERFORMANCE": rows}))
    code, out = run("load", file, *DAY)
    summary = out["summary"]
    assert code == 0 and out["match"]["text_loaded"] is False and out["match"]["rate"] is None
    assert [r["impressions"] for r in summary["best"]] == [2100, 2000, 1900]
    assert summary["weakest"][0]["impressions"] == 300
    assert summary["quiet_winners"][0]["impressions"] == 300
    assert summary["engagement_rate_formula"] == "(reactions + comments + reposts + saves + sends) / impressions"


def test_a3_posts_under_seven_days_are_left_out(tmp_path, made, run):
    m = made()
    file = tmp_path / "a.xlsx"
    file.write_bytes(m.metrics())
    _, out = run("load", file, "--exported", "2026-05-20")
    # Posts 0, 1 and 2 are 0, 3 and 6 days old.
    assert out["summary"]["too_new"] == 3 and out["summary"]["posts_compared"] == 9


def test_basic_archive_is_explained(tmp_path, run):
    archive = zipped(tmp_path / "Basic.zip", {"Profile.csv": b"x", "Articles/Articles/a.html": b"x"})
    code, out = run("load", archive)
    assert code == 1 and "larger data archive" in out["error"]


@pytest.mark.parametrize("raw,clean", [
    ('One"\n""\n"Two ""quoted""', 'One\n\nTwo "quoted"'),
    ('She said "hi"\nand left', 'She said "hi"\nand left'),
    ('Just one line', 'Just one line'),
    ('"Quoted whole"', '"Quoted whole"'),
])
def test_archive_quotes_are_cleaned(raw, clean):
    assert clean_text(raw) == clean


def test_archive_text_survives_the_round_trip(tmp_path, made, run, library):
    text = 'He said "no".\n\nThen, "yes".\nÉmile 🎉'
    (tmp_path / "Shares.csv").write_bytes(made(1).archive(text=lambda i: text))
    run("load", tmp_path / "Shares.csv")
    assert [p["text"] for p in library()["posts"].values()] == [text]


def test_damaged_saved_data_is_left_alone(tmp_path, made, run, private_home):
    path = store.folder("linkedin", "default")
    path.mkdir(parents=True)
    (path / "library.json").write_text("{broken")
    file = tmp_path / "a.xlsx"
    file.write_bytes(made().metrics())
    code, out = run("load", file, *DAY)
    assert code == 1 and "damaged" in out["error"]
    assert (path / "library.json").read_text() == "{broken"


def test_l2_zips_inside_a_folder_are_loaded(tmp_path, made, run, library):
    """LinkedIn can split an archive into several ZIPs, and has been seen adding a number to the name."""
    m = made()
    folder = put(tmp_path / "f", perf__xlsx=m.metrics())
    zipped(folder / "Complete_1.zip", {"Profile.csv": b"PRIVATE", "messages.csv": b"PRIVATE"})
    zipped(folder / "Complete_2.zip", {"Shares_123456.csv": m.archive()})
    assert run("load", folder, *DAY)[0] == 0
    posts = library()["posts"].values()
    assert len(posts) == 12 and all(p["text"] and p["snapshots"] for p in posts)


def test_l3_private_files_stay_shut_in_zips_inside_a_folder(tmp_path, made, run, monkeypatch):
    folder = tmp_path / "f"
    folder.mkdir()
    zipped(folder / "export.zip", {"messages.csv": b"PRIVATE", "Shares.csv": made().archive()})
    opened, real = [], files.read_member
    monkeypatch.setattr(files, "read_member", lambda a, n, *r: opened.append(n) or real(a, n, *r))
    assert run("load", folder)[0] == 0
    assert opened == ["Shares.csv"]


def test_a_damaged_zip_in_a_folder_is_reported(tmp_path, made, run):
    folder = put(tmp_path / "f", perf__xlsx=made().metrics(), broken__zip=b"PK\x03\x04 not really")
    code, out = run("load", folder, *DAY)
    assert code != 0 and "broken.zip" in json.dumps(out)


def test_a_corrected_column_replaces_the_old_reading(tmp_path, run, library):
    file = tmp_path / "mine.csv"
    file.write_bytes(sheet_csv([[f"2026-05-{i:02d}", f"Post {i}", 100 + i, i, 900 + i] for i in range(1, 6)]))
    run("load", file, *DAY, *COLUMNS)
    wrong = library()
    run("load", file, *DAY, *COLUMNS[:5], "impressions=Notes", *COLUMNS[6:])
    right = library()
    assert right["posts"].keys() == wrong["posts"].keys()
    assert [p["snapshots"][0]["metrics"]["impressions"] for _, p in sorted(right["posts"].items())] == list(range(901, 906))
    assert run("load", file, *DAY)[1]["loaded"]["files"][0]["already_loaded"]


def test_a_corrected_date_order_moves_the_posts(tmp_path, run, library):
    file = tmp_path / "mine.csv"
    file.write_bytes(sheet_csv([[f"{i}/2/2026", f"Post {i}", 100, i, "x"] for i in range(1, 6)]))
    run("load", file, *DAY, *COLUMNS, "--dates", "mdy")
    run("load", file, *DAY, *COLUMNS, "--dates", "dmy")
    assert sorted(p["day"] for p in library()["posts"].values()) == [f"2026-02-{i:02d}" for i in range(1, 6)]


def test_commas_in_the_text_do_not_hide_the_real_separator(tmp_path, run, library):
    file = tmp_path / "mine.csv"
    file.write_bytes(sheet_csv([[f"2026-05-0{i}", "one, two, three, four, five, six, seven", 100, i, "x"]
                                for i in range(1, 6)], ";"))
    assert run("load", file, *DAY, *COLUMNS)[0] == 0 and len(library()["posts"]) == 5


def test_saved_columns_ignore_capitals(tmp_path, run, library):
    row = [["2026-05-01", "First post", 100, 9, "x"]]
    (tmp_path / "a.csv").write_bytes(sheet_csv(row))
    (tmp_path / "b.csv").write_bytes(sheet_csv(row).lower().replace(b"100", b"200"))
    assert run("load", tmp_path / "a.csv", *DAY, *COLUMNS)[0] == 0
    assert run("load", tmp_path / "b.csv", "--exported", "2026-06-09")[0] == 0


def test_a_new_file_in_the_folder_does_not_change_the_date_of_the_old_one(tmp_path, made, run, library):
    folder = put(tmp_path / "f", a__xlsx=made().metrics())
    run("load", folder, "--exported", "2026-05-30")
    put(folder, b__xlsx=made().metrics(impressions=[2000 + i for i in range(12)]))
    assert run("load", folder, "--exported", "2026-06-29")[0] == 0
    assert all([s["exported"] for s in p["snapshots"]] == ["2026-05-30", "2026-06-29"]
               for p in library()["posts"].values())


def test_one_date_is_not_given_to_two_new_exports(tmp_path, made, run, private_home):
    folder = put(tmp_path / "f", a__xlsx=made().metrics(), b__xlsx=made().metrics(impressions=[2000] * 12))
    code, out = run("load", folder, *DAY)
    assert code == 1 and "on its own" in out["error"] and not private_home.exists()


def test_an_export_date_in_the_future_is_refused(tmp_path, made, run, private_home):
    file = tmp_path / "a.xlsx"
    file.write_bytes(made().metrics())
    assert run("load", file, "--exported", "2990-01-01")[0] == 1 and not private_home.exists()
