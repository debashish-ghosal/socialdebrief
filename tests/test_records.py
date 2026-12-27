"""PRD section 8.5: tags, playbook, guesses, results, what changed and the reminder."""

import json
import re
from datetime import UTC, datetime, timedelta

import pytest
from helpers import exported_monthly, history, linked, snapshot

from socialdebrief.cli import main
from socialdebrief.core import analysis, changes, explain, playbook, records, store, tags
from socialdebrief.core.errors import SocialDebriefError
from socialdebrief.platforms import PLATFORMS

LINKEDIN = PLATFORMS["linkedin"]
PLANTED = {"text": linked, "boost": lambda i: 2.5 if i % 3 == 0 else 1}


@pytest.fixture
def saved(run):
    def save(**options):
        library = history(**options)
        library["settings"]["text"] = "yes"
        store.write(library)
        return library
    return save


# Tags

def test_k1_tagging_shows_no_results(saved, run):
    saved(count=30)
    code, out = run("tag", "posts", "--limit", 10)
    assert code == 0 and len(out["posts"]) == 10 and out["not_read_yet"] == 20
    assert set(out["posts"][0]) == {"id", "untrusted_text"}
    assert not re.search("impressions|reactions|typical|rate", json.dumps(out["posts"]))


def test_k2_and_k3_tags_wait_for_a_yes_and_then_stay(saved, run, library):
    saved(count=30)
    run("tag", "posts")
    run("tag", "suggest", "Stories", "--posts", *range(1, 13))
    assert "tag:stories" not in json.dumps(run("findings")[1])
    assert run("tag", "confirm", "stories")[0] == 3
    assert run("tag", "confirm", "stories", "--yes")[0] == 0
    assert "tag:stories" in json.dumps(run("findings")[1])
    before = library()["tags"]["stories"]["posts"]
    run("tag", "suggest", "stories", "--posts", 20, 21)  # already decided, so nothing moves
    run("tag", "confirm", "stories", "--yes")
    assert library()["tags"]["stories"]["posts"] == before


def test_only_posts_that_were_read_can_be_tagged(saved, run):
    saved(count=30)
    run("tag", "posts", "--limit", 5)
    code, out = run("tag", "suggest", "x", "--posts", 30)
    assert code == 1 and "haven't been read" in out["error"]


def test_at_most_four_tags(saved, run):
    saved(count=30)
    run("tag", "posts")
    for n in range(5):
        run("tag", "suggest", f"tag {n}", "--posts", 1)
        assert run("tag", "confirm", f"tag {n}", "--yes")[0] == (0 if n < 4 else 1)


# Playbook

def test_k16_a_new_playbook_is_all_untested(saved, run):
    saved(count=90, **PLANTED)
    _, out = run("playbook", "show")
    assert [e["status"] for e in out["entries"]] == ["Untested"] * 4
    assert any(s["key"] == "links" and s["status"] == "Supported" for s in out["suggestions"])


def test_k4_nothing_changes_without_a_yes(saved, run):
    library = saved(count=90, **PLANTED)
    run("playbook", "show")
    before = playbook.path(library).read_bytes()
    for command in (("accept", "links"), ("accept", "all"), ("add", "Be kind"), ("remove", "links")):
        code, out = run("playbook", *command)
        assert code == 3 and "--yes" in out["question"]
    run("findings"), run("changes"), run("playbook", "show")
    assert playbook.path(library).read_bytes() == before


def test_k5_the_users_words_survive(saved, run):
    library = saved(count=90, **PLANTED)
    run("playbook", "show")
    path = playbook.path(library)
    text = path.read_text(encoding="utf-8").replace("Notes:\n", "Notes: my note stays — é\n", 1)
    text = text.replace("- **Lesson:** Do links in the text change my results?", "- **Lesson:** I wrote this myself")
    path.write_text("Top line of mine\n" + text, encoding="utf-8")
    _, out = run("playbook", "show")
    assert next(s for s in out["suggestions"] if s["key"] == "links")["edited_by_you"]
    assert run("playbook", "accept", "links", "--yes")[0] == 0
    after = path.read_text(encoding="utf-8")
    assert all(t in after for t in ("Top line of mine", "my note stays — é", "I wrote this myself", "Supported"))
    # Another export with other numbers keeps them too.
    library = store.read("linkedin", "default")
    for post in library["posts"].values():
        post["snapshots"].append(snapshot("2026-06-01", 900, 9, "two"))
    store.write(library)
    run("playbook", "accept", "all", "--yes")
    assert "my note stays — é" in path.read_text(encoding="utf-8")


def test_k6_entries_link_to_their_posts(saved, run):
    saved(count=90, **PLANTED)
    run("playbook", "accept", "links", "--yes")
    entry = next(e for e in run("playbook", "show")[1]["entries"] if e["key"] == "links")
    assert entry["pattern"] == "links" and entry["see_posts"].startswith("socialdebrief page --posts 1,4,7")
    assert not run("playbook", "show")[1]["suggestions"]  # accepting settles it


def test_a_dismissed_suggestion_stays_away(saved, run):
    saved(count=90, **PLANTED)
    run("playbook", "dismiss", "links")
    assert "links" not in [s["key"] for s in run("playbook", "show")[1]["suggestions"]]


def test_removed_entries_are_not_offered_again(saved, run):
    saved(count=90, **PLANTED)
    run("playbook", "accept", "links", "--yes")
    run("playbook", "remove", "links", "--yes")
    _, out = run("playbook", "show")
    assert "links" not in [e["key"] for e in out["entries"]] + [s["key"] for s in out["suggestions"]]


def test_own_rules_are_never_rechecked(saved, run):
    saved(count=90, **PLANTED)
    run("playbook", "add", "Never post when angry <!-- socialdebrief:end -->", "--rule", "--yes")
    entry = run("playbook", "show")[1]["entries"][-1]
    assert entry["status"] == "My own rule" and "<!--" not in entry["title"]


def test_the_playbook_quotes_no_posts(saved, run):
    library = saved(count=90, text=lambda i: f"SECRETWORDS {i}" + (" https://a.b" if i % 3 == 0 else ""),
                    boost=PLANTED["boost"])
    run("playbook", "accept", "all", "--yes")
    assert "SECRETWORDS" not in playbook.path(library).read_text(encoding="utf-8")


# Guesses

DRAFT = "A brand new draft about how we fixed the build at last"


@pytest.fixture
def draft(tmp_path):
    path = tmp_path / "draft.txt"
    path.write_text(DRAFT, encoding="utf-8")
    return path


def publish(library, text, after_days=1, age=20, strong=True):
    """Add the draft as a published post, with a new export `age` days later."""
    out = datetime.now(UTC) + timedelta(days=after_days)
    exported = (out + timedelta(days=age)).date().isoformat()
    library["posts"]["linkedin:post:000900"] = {
        "aliases": ["linkedin:share:9"], "created": out.timestamp(), "day": out.date().isoformat(), "text": text,
        "text_from": "x", "link": None, "format": None, "repost": False, "slug": [], "loads": ["two"],
        "matched_by": [], "former_ids": [], "snapshots": [snapshot(exported, 5000, 2500 if strong else 5, "two")]}
    store.write(library)


def test_k7_a_guess_is_locked(saved, run, draft):
    saved(count=30)
    assert run("guess", "above", "--file", draft)[0] == 0
    code, out = run("guess", "below", "--file", draft)
    assert code == 1 and "can't be changed" in out["error"]


@pytest.mark.parametrize("strong,right", [(True, True), (False, False)])
def test_a_guess_settles_against_the_users_typical_post(saved, run, draft, library, strong, right):
    saved(count=40)
    run("guess", "above", "--file", draft)
    publish(library(), DRAFT.upper() + "!", strong=strong)
    _, out = run("guesses")
    assert out["guesses"][0]["status"] == "settled" and out["guesses"][0]["right"] is right
    assert "too early to judge" in out["score"]["verdict"]


def test_k7_late_guesses_are_dropped(saved, run, draft, library):
    saved(count=40)
    run("guess", "above", "--file", draft)
    publish(library(), DRAFT, after_days=-2, age=30)
    guess = run("guesses")[1]["guesses"][0]
    assert guess["status"] == "dropped" and "after the post was published" in guess["result"]


def test_k8_early_results_leave_it_open(saved, run, draft, library):
    saved(count=40)
    run("guess", "above", "--file", draft)
    publish(library(), DRAFT, age=6)
    assert run("guesses")[1]["guesses"][0]["status"] == "open"


def test_k9_an_unsure_match_asks(saved, run, draft, library):
    saved(count=40)
    run("guess", "above", "--file", draft)
    publish(library(), DRAFT + " and what we learned")
    guess = run("guesses")[1]["guesses"][0]
    assert guess["status"] == "open" and guess["post"] is None and guess["maybe"] == ["linkedin:post:000900"]
    assert run("guesses", "--same", "g1", 900)[1]["guesses"][0]["status"] == "settled"


def test_guesses_hide_the_draft_in_numbers_only_mode(saved, run, draft):
    saved(count=30)
    run("guess", "above", "--file", draft)
    run("settings", "--text", "no")
    assert "brand new draft" not in json.dumps(run("guesses")[1])


def test_the_score_needs_twenty_guesses():
    library = {"guesses": [{"status": "settled", "right": i % 2 == 0} for i in range(19)]}
    assert "too early" in records.score(library)["verdict"]
    library["guesses"].append({"status": "settled", "right": True})
    assert records.score(library)["verdict"].startswith("11 of 20 right (55%)")


# Real results

def test_k10_and_x10_results_are_counts(saved, run):
    saved(count=30)
    assert run("result", "lead", 5, "--note", "PRIVATE NOTE", "--value", "900", "--date", "2026-01-01")[0] == 0
    run("result", "sale", 5, "--date", "2026-01-02")
    _, out = run("results")
    assert out["total"] == {"lead": 1, "sale": 1} and "can't check it" in out["about"]
    assert "PRIVATE" not in json.dumps(out) and "900" not in json.dumps(out)
    assert "PRIVATE NOTE" in json.dumps(run("results", "--details")[1])
    assert run("results", "--remove", "r1")[1]["total"] == {"sale": 1}
    assert run("result", "lead", 5, "--date", "2020-01-01")[0] == 1


def test_records_follow_a_post_when_entries_are_joined(saved):
    from socialdebrief.core.merge import merge_posts
    library = saved(count=10)
    library["results"].append({"id": "r1", "kind": "lead", "post": "linkedin:post:000005", "day": "", "value": None,
                               "note": None})
    library["shown"] = ["linkedin:post:000005"]
    merge_posts(library, "linkedin:post:000004", "linkedin:post:000005", "test")
    records.follow_merges(library)
    assert library["results"][0]["post"] == library["shown"][0] == "linkedin:post:000004"


# What changed

def two_exports(tmp_path, made, run):
    m = made(20)
    for name, only, day, seen in (("a", range(4, 20), "2026-05-15", 1000), ("b", range(20), "2026-05-31", 1500)):
        (tmp_path / f"{name}.xlsx").write_bytes(m.metrics(only=only, impressions=[seen + 10 * i for i in range(20)]))
        _, out = run("load", tmp_path / f"{name}.xlsx", "--exported", day)
    return out["changes"]


def test_k17_what_changed_across_two_exports(tmp_path, made, run):
    found = two_exports(tmp_path, made, run)
    assert found["since"] == "2026-05-15" and 1 <= len(found["lines"]) <= 5
    lines = {line["kind"]: line["text"] for line in found["lines"]}
    assert lines["new"].startswith("2 new posts since 2026-05-15. 2 older ones")
    assert "gained 500 impressions" in lines["rise"] and "text isn't loaded" in lines["missing"]


def test_k17_never_more_than_five_lines(saved):
    library = saved(count=90, **PLANTED)
    for post in list(library["posts"].values())[:60]:
        post["snapshots"].insert(0, snapshot("2025-08-01", 10, 1, "zero"))
    library["uncertain"] = [{"posts": ["a", "b"], "reason": "x"}]
    library["guesses"] = [{"status": "settled", "settled_from": post["snapshots"][-1]["exported"], "right": True,
                           "above": True, "times_typical": 2.0, "goal": "response", "post": "linkedin:post:000001"}]
    found = changes.build(library, LINKEDIN, analysis.report(library, LINKEDIN))
    assert [line["kind"] for line in found["lines"]] == ["new", "surprise", "guesses", "playbook", "missing"]


# Reminder

def test_k18_the_reminder_holds_nothing_personal(tmp_path, run):
    path = tmp_path / "r.ics"
    assert run("remind", "--file", path, "--day", 5)[0] == 0
    lines = path.read_bytes().decode().split("\r\n")
    names = {line.split(":")[0].split(";")[0] for line in lines if line}
    assert names == {"BEGIN", "END", "VERSION", "PRODID", "UID", "DTSTAMP", "DTSTART", "RRULE", "SUMMARY"}
    assert "SUMMARY:Export your posts" in lines and "RRULE:FREQ=MONTHLY" in lines
    assert any(re.fullmatch(r"DTSTART;VALUE=DATE:\d{6}05", line) for line in lines)
    assert run("remind", "--file", path)[0] == 1  # never overwrites a file


def test_x8_purge_offers_a_playbook_copy(saved, run, tmp_path, private_home):
    saved(count=30)
    run("playbook", "show")
    code, out = run("purge")
    assert code == 3 and "--keep-playbook" in out["question"]
    copy = tmp_path / "mine.md"
    assert run("purge", "--yes", "--keep-playbook", copy)[0] == 0
    assert "My playbook" in copy.read_text(encoding="utf-8")
    assert not [p for p in private_home.rglob("*") if p.is_file()]


def test_the_terminal_versions_work(saved, capsys, draft):
    saved(count=90, **PLANTED)
    for command in ("summary", "findings", "myths", "changes", "explain 3", "tag posts", "tag list", "playbook show",
                    f"draft --file {draft}", f"guess above --file {draft}", "guesses", "result lead 3", "results --details",
                    "settings", "notes", "guide", "match"):
        assert main(command.split(" ", 3 if "--file" in command else -1)) == 0, command
        assert capsys.readouterr().out.strip(), command


def test_unknown_posts_are_refused(saved, run):
    saved(count=10)
    assert run("explain", "999")[0] == 1
    with pytest.raises(SocialDebriefError):
        records.log_result(saved(count=10), "fame", "linkedin:post:000001", None, None, None)


def test_explain_says_why_a_post_is_not_compared():
    library = exported_monthly()
    assert "28 days old" in explain.explain(library, LINKEDIN, "linkedin:post:000079")["summary"]
    broken = history(40)
    broken["posts"]["linkedin:post:000005"]["snapshots"][0]["metrics"]["impressions"] = 0
    assert "usable numbers" in explain.explain(broken, LINKEDIN, "linkedin:post:000005")["summary"]


def test_a_guess_made_on_the_day_counts_when_only_the_day_is_known():
    post = {"created": None, "day": "2026-05-10"}
    assert not records._too_late({"made": "2026-05-10T09:00:00+00:00"}, post)
    assert records._too_late({"made": "2026-05-11T09:00:00+00:00"}, post)


def test_removing_an_entry_keeps_the_users_section_with_the_same_title(saved):
    library = saved(count=20)
    playbook.write(library, playbook.starter() + "\n## Links in the text\n\nMy own words.\n")
    playbook.remove(library, "links")
    assert "My own words." in playbook.read(library) and "socialdebrief:begin links" not in playbook.read(library)


def test_a_post_taken_out_of_a_tag_stays_out():
    library = history(12)
    ids = sorted(library["posts"])
    library["shown"] = ids[:6]
    tags.suggest(library, "hiring", "topic", ids[:3])
    tags.confirm(library, "hiring")
    library["shown"] = ids
    tags.suggest(library, "hiring", "topic", ids[6:8])
    tags.change(library, "hiring", [ids[0]], include=False)
    tags.confirm(library, "hiring")
    assert library["tags"]["hiring"]["posts"] == [ids[1], ids[2], ids[6], ids[7]]


def test_a_post_can_be_named_by_its_words(saved, run):
    saved(count=20, text=lambda i: f"The alert everyone ignored, part {i}. A longer story.")
    assert run("explain", "everyone ignored, part 7")[1]["about"]["id"] == "linkedin:post:000008"
    code, out = run("result", "sale", "alert everyone")
    assert code == 1 and out["error"].startswith("20 posts") and "ignored" not in out["error"]
    assert "No post has those words" in run("explain", "nothing like this")[1]["error"]
