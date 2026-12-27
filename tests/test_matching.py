"""PRD section 8.2."""

from socialdebrief.core import merge
from socialdebrief.platforms.linkedin import demo

DAY = ("--exported", "2026-05-31")


def load(run, tmp_path, name, data, *args):
    (tmp_path / name).write_bytes(data)
    code, out = run("load", tmp_path / name, *args)
    assert code == 0, out
    return out


def archive_at(m, shifts):
    """An archive whose posts were made some milliseconds from the metrics' posts."""
    from datetime import timedelta
    return demo.archive_csv([(m.moments[i] + timedelta(milliseconds=ms), m.share(i, ms), f"Words for post {i}")
                             for i, ms in shifts])


def test_m1_different_ids_match_by_created_time(tmp_path, made, run, library):
    m = made()
    load(run, tmp_path, "a.xlsx", m.metrics(), *DAY)
    out = load(run, tmp_path, "Shares.csv", m.archive())
    assert out["match"]["rate"] == 1 and out["match"]["uncertain"] == 0
    for post in library()["posts"].values():
        assert post["matched_by"] == ["created time"] and len(post["aliases"]) == 2


def test_m1_same_id_matches_first(tmp_path, made, run, library):
    m = made(8)
    load(run, tmp_path, "a.xlsx", m.metrics(), *DAY)
    rows = [(m.moments[i], m.activity(i), f"Words {i}") for i in range(8)]
    out = load(run, tmp_path, "Shares.csv", demo.archive_csv(rows))
    assert out["match"]["rate"] == 1 and all(len(p["aliases"]) == 1 for p in library()["posts"].values())


def test_m1_group_posts_match(tmp_path, made, run):
    m = made(8)
    load(run, tmp_path, "a.xlsx", m.metrics(), *DAY)
    rows = [(t, f"urn:li:groupPost:12345-{demo.make_id(t)}", "Words") for t in m.moments]
    assert load(run, tmp_path, "Shares.csv", demo.archive_csv(rows))["match"]["rate"] == 1


def test_m1_opening_words_match_when_ids_hold_no_time(tmp_path, made, run, library):
    m = made(8)
    rows = m.metric_rows()
    for i, row in enumerate(rows[1:]):
        row[0] = f"https://www.linkedin.com/posts/sam_words-for-post-{i}-activity-{100000000000000 + i}-ab"
    load(run, tmp_path, "a.xlsx", demo.workbook({"POST PERFORMANCE": rows}), *DAY)
    out = load(run, tmp_path, "Shares.csv", archive_at(m, [(i, 0) for i in range(8)]))
    assert out["match"]["rate"] == 1
    assert {tuple(p["matched_by"]) for p in library()["posts"].values()} == {("date and opening words",)}


def test_m2_close_times_are_left_to_the_user(tmp_path, made, run, library):
    m = made(8)
    load(run, tmp_path, "a.xlsx", m.metrics(), *DAY)
    out = load(run, tmp_path, "Shares.csv", archive_at(m, [(i, 9000 if i < 2 else 0) for i in range(8)]))
    # L18: results still appear, and the unsure posts have no text yet.
    assert out["match"]["uncertain"] == 2 and out["match"]["matched_to_text"] == 6
    assert out["summary"]["best"]
    _, out = run("match")
    first, second = (p["id"] for p in out["uncertain"][0]["posts"])
    _, out = run("match", "--same", first, second)
    assert out["match"]["matched_to_text"] == 7
    third, fourth = (p["id"] for p in out["uncertain"][0]["posts"])
    _, out = run("match", "--different", third, fourth)
    assert out["uncertain"] == [] and out["match"]["matched_to_text"] == 7
    # The answer sticks after another load.
    out = load(run, tmp_path, "b.xlsx", m.metrics(), "--exported", "2026-06-10")
    assert out["match"]["uncertain"] == 0


def test_m2_two_candidates_are_never_chosen_between(tmp_path, made, run):
    m = made(8)
    load(run, tmp_path, "a.xlsx", m.metrics(), *DAY)
    twins = [(i, 0) for i in range(8)] + [(0, 1500)]
    out = load(run, tmp_path, "Shares.csv", archive_at(m, twins))
    assert out["match"]["matched_to_text"] == 7 and out["match"]["uncertain"] == 2


def test_m2_the_last_post_on_a_day_is_only_a_hint(tmp_path, made, run):
    m = made(8)
    rows = m.metric_rows()
    for i, row in enumerate(rows[1:]):
        row[0] = f"https://www.linkedin.com/feed/update/urn:li:activity:{100000000000000 + i}"
    load(run, tmp_path, "a.xlsx", demo.workbook({"POST PERFORMANCE": rows}), *DAY)
    out = load(run, tmp_path, "Shares.csv", m.archive())
    assert out["match"]["matched_to_text"] == 0 and out["match"]["uncertain"] == 8


def test_two_posts_in_one_file_never_merge(tmp_path, made, run, library):
    m = made(8)
    m.moments[1] = m.moments[0]
    load(run, tmp_path, "a.xlsx", m.metrics(), *DAY)
    assert len(library()["posts"]) == 8


def test_two_kinds_of_id_in_one_file_never_merge(tmp_path, made, run, library):
    m = made(8)
    m.moments[1] = m.moments[0]
    rows = m.metric_rows()
    rows[2][0] = f"https://www.linkedin.com/feed/update/{m.share(1, kind='ugcPost')}"
    load(run, tmp_path, "a.xlsx", demo.workbook({"POST PERFORMANCE": rows}), *DAY)
    assert len(library()["posts"]) == 8


def test_m3_and_m4_metrics_work_without_text(tmp_path, made, run):
    from socialdebrief.cli import main
    out = load(run, tmp_path, "a.xlsx", made().metrics(), *DAY)
    assert out["match"]["posts_with_metrics"] == 12 and out["match"]["matched_to_text"] == 0
    assert main(["summary"]) == 0


def test_m4_says_what_needs_text(tmp_path, made, run, capsys):
    from socialdebrief.cli import main
    load(run, tmp_path, "a.xlsx", made().metrics(), *DAY)
    main(["summary"])
    assert "Topics, openings and draft checks need it" in capsys.readouterr().out


def test_m3_and_m5_wordless_posts_dont_lower_the_rate(tmp_path, made, run):
    m = made(10)
    load(run, tmp_path, "a.xlsx", m.metrics(), *DAY)
    data = m.archive(only=range(9), text=lambda i: "" if i < 4 else f"Words {i}")
    match = load(run, tmp_path, "Shares.csv", data)["match"]
    assert match["without_words"] == 4 and match["matched_to_text"] == 5
    assert match["rate"] == round(5 / 6, 3)  # post 9 has no text at all, so it counts against us


def test_m7_a_post_keeps_its_id_when_linkedin_changes_the_number(tmp_path, made, run, library):
    m = made(8)
    load(run, tmp_path, "a.xlsx", m.metrics(), *DAY)
    before = {p["day"]: pid for pid, p in library()["posts"].items()}
    rows = m.metric_rows()
    for i, row in enumerate(rows[1:]):
        row[0] = f"https://www.linkedin.com/posts/sam_x-ugcPost-{demo.make_id(m.moments[i])}-ab"
    load(run, tmp_path, "b.xlsx", demo.workbook({"POST PERFORMANCE": rows}), "--exported", "2026-06-10")
    after = library()["posts"]
    assert {p["day"]: pid for pid, p in after.items()} == before
    assert all(len(p["aliases"]) == 2 and len(p["snapshots"]) == 2 for p in after.values())


def test_m7_the_id_survives_text_arriving_first(tmp_path, made, run, library):
    m = made(8)
    load(run, tmp_path, "Shares.csv", m.archive())
    before = {p["text"]: pid for pid, p in library()["posts"].items()}
    load(run, tmp_path, "a.xlsx", m.metrics(), *DAY)
    assert {p["text"]: pid for pid, p in library()["posts"].items()} == before


def test_two_posts_with_the_same_opening_on_one_day_still_match_by_time():
    from datetime import date

    from socialdebrief.core import merge, store
    from socialdebrief.core.model import Batch, Record
    from socialdebrief.platforms import PLATFORMS

    def record(kind, at, **more):
        return Record(aliases=(f"linkedin:{kind}:{(1_770_000_000 + at) * 1000 << 22}",),
                      created=1_770_000_000 + at, day="2026-02-02", **more)
    slug, library = ("tip", "for", "today"), store.empty("linkedin", "default")
    merge.add_batch(library, Batch("m", "m", [record("activity", t, slug=slug, metrics={"impressions": 9})
                                             for t in (0, 9000)], has_metrics=True, exported=date(2026, 3, 1)))
    merge.add_batch(library, Batch("t", "t", [record("share", t, text=f"Tip for today {t}") for t in (0, 9000)], has_text=True))
    assert merge.link(library, PLATFORMS["linkedin"]) == 2 and not library["uncertain"]


def test_joined_files_ask_the_user_to_check(tmp_path, made, run, library):
    m = made()
    metrics, archive = tmp_path / "a.xlsx", tmp_path / "Shares.csv"
    metrics.write_bytes(m.metrics())
    archive.write_bytes(m.archive())
    assert run("load", metrics, *DAY)[0] == 0
    assert merge.match_report(library())["note"] is None  # no text, so nothing was matched
    assert run("load", archive)[0] == 0
    assert "hasn't been confirmed" in merge.match_report(library())["note"]
    assert merge.match_report({**library(), "demo": True})["note"] is None
