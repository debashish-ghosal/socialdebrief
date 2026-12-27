"""The insights shown first. Every number in them must match the posts they lead to."""

import json

import pytest
from helpers import history, linked

from socialdebrief.core import analysis, instant, measure, stories
from socialdebrief.platforms import PLATFORMS

LINKEDIN = PLATFORMS["linkedin"]


def told(library, text=True):
    found = stories.build(measure.build(library, LINKEDIN), analysis.report(library, LINKEDIN),
                          instant.build(library, LINKEDIN), text)
    return {s["key"]: s for s in found}


def ids(story):
    return [f"linkedin:post:{int(n):06d}" for n in story["query"]["posts"].split(",")]


def ask(i):
    return f"Post {i} about work." + (" What do you think?" if i % 3 == 0 else " That is all folks.")


def metric(library, pid, name="impressions"):
    return library["posts"][pid]["snapshots"][0]["metrics"][name]


def test_the_habit_matches_the_tested_pattern():
    library = history(90, text=ask, boost=lambda i: 2.5 if i % 3 == 0 else 1)
    story, report = told(library)["habit"], analysis.report(library, LINKEDIN)
    entry = next(p for p in report["patterns"] if p["key"] == report["findings"][0])
    assert entry["key"] == "question" and entry["effect_text"] in story["headline"]
    assert "left it out of 60 of 90" in story["detail"] and "3 of your last 10" in story["action"]
    assert entry["label"] in story["detail"] and "not proof" in story["detail"]


def test_a_habit_that_hurts_is_worded_the_other_way():
    story = told(history(90, text=ask, boost=lambda i: 0.35 if i % 3 == 0 else 1))["habit"]
    assert "did it in 30 of 90" in story["detail"] and "leaving it out" in story["action"]


def test_random_posts_rarely_claim_a_habit():
    assert sum("habit" in told(history(80, seed=s, text=ask)) for s in range(12)) <= 5


def test_a_few_posts_really_hold_half():
    library = history(80, spread=1.2)
    story = told(library)["few"]
    posts, every = ids(story), [metric(library, p) for p in library["posts"]]
    kept = [metric(library, p) for p in posts]
    assert sum(kept) * 2 >= sum(every) > (sum(kept) - min(kept)) * 2
    assert story["visual"] == {"kind": "share", "part": len(posts), "whole": 80}


def test_followers_are_counted_from_the_posts():
    library = history(60)
    for i, post in enumerate(library["posts"].values()):
        post["snapshots"][0]["metrics"]["followers_gained"] = 20 if i % 15 == 0 else 1
    story = told(library)["followers"]
    assert "136 new followers" in story["headline"] and len(ids(story)) == 4
    assert "followers" not in told(history(60))  # missing is not zero


def test_most_seen_and_best_are_compared_fairly():
    library = history(60)
    for i, post in enumerate(library["posts"].values()):
        post["snapshots"][0]["metrics"] |= {"impressions": 1000 + 100 * i, "reactions": 60, "comments": 0}
    assert told(library)["mismatch"]["headline"].startswith("None of your 10 most seen")


def test_little_data_gives_no_story_about_shares():
    assert not {"few", "followers", "mismatch", "ordinary", "habit"} & set(told(history(12)))


@pytest.mark.parametrize("text", [True, False])
def test_post_text_is_left_out_unless_allowed(text):
    library = history(40, text=lambda i: f"SECRET {i}")
    assert ("SECRET" in json.dumps(told(library, text))) is text


def test_the_ai_and_the_page_tell_the_same_stories(run):
    from socialdebrief.core import page, store
    run("demo")
    run("settings", "--account", "demo", "--text", "yes")
    code, out = run("findings", "--account", "demo")
    assert code == 0 and out["stories"] == page.build(store.read("linkedin", "demo"), LINKEDIN)["stories"]
    assert len(out["stories"]) >= 4


def test_impossible_and_empty_counts_are_left_out():
    """A public file had a post with 148 impressions and thousands of reactions: a 3,021.6% rate."""
    library = history(40)
    posts = list(library["posts"].values())
    posts[5]["snapshots"][0]["metrics"] |= {"impressions": 148, "reactions": 4400}
    posts[6]["snapshots"][0]["metrics"] |= {"impressions": 0, "reactions": 0}
    measured, first = measure.build(library, LINKEDIN), instant.build(library, LINKEDIN)
    rows = {r.id: r for r in measured.rows}
    for number in (6, 7):
        assert rows[f"linkedin:post:{number:06d}"].value is None and rows[f"linkedin:post:{number:06d}"].impressions is None
    assert first["posts_without_impressions"] == 2 and all(r["impressions"] for r in first["weakest"])


def test_an_opening_says_something():
    from socialdebrief.core.view import opening
    assert opening("#jobs, #tips\nhttps://example.com\nI failed the interview.") == "I failed the interview."
    assert opening("#jobs") == "#jobs" and opening("") is None


def test_choices_that_make_no_difference_are_named():
    story = told(history(600, spread=0.3, text=lambda i: linked(i, 2), every=1)).get("calm")
    assert story and "Links in the text" in story["detail"] and "Format" not in story["detail"]


def _pattern(**extra):
    side = {"posts": 20, "typical_value": 0.02, "value_text": "2.0%"}
    return {"key": "format:text", "effect": 0.5, "low": 0.3, "high": 0.7, "effect_text": "0.50x", "label": "Likely",
            "with": side | {"which": "in the text format", "ids": []},
            "without": side | {"which": "in other formats", "ids": []}, "reach": None} | extra


def test_a_habit_that_costs_reach_is_told_as_a_choice():
    """Advice to drop a format is wrong when that format also gets more reach."""
    measured = measure.build(history(40), LINKEDIN)
    def action(pattern):
        return stories._habit({"patterns": [pattern], "findings": [pattern["key"]]}, measured)["action"]
    assert "Try leaving it out" in action(_pattern())
    told_ = action(_pattern(reach={"effect": 2.0, "low": 1.5, "high": 2.5}))
    assert "2.0x the reach" in told_ and "Try leaving it out" not in told_


def test_a_few_responses_do_not_make_a_quiet_winner():
    library = history(40)
    post = list(library["posts"].values())[5]
    typical = instant.build(library, LINKEDIN)["typical_impressions"]
    seen = max(9, int(typical / 5))
    post["snapshots"][0]["metrics"] |= {"impressions": seen, "reactions": 9, "comments": 0, "shares": 0, "saves": 0, "sends": 0}
    assert all(r["engagement_rate"] * r["impressions"] >= 9.99 for r in instant.build(library, LINKEDIN)["quiet_winners"])
