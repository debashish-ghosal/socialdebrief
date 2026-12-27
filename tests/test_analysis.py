"""PRD sections 8.3 and 12."""

import json
import random

import pytest
from helpers import history, linked, snapshot

from socialdebrief.core import analysis, features, instant, measure, stats
from socialdebrief.core.errors import SocialDebriefError
from socialdebrief.platforms import PLATFORMS

LINKEDIN = PLATFORMS["linkedin"]


def report(library, goal=None):
    return analysis.report(library, LINKEDIN, goal)


def pattern(library, key, goal=None):
    return next(p for p in report(library, goal)["patterns"] if p["key"] == key)


PLANTED = {"text": linked, "boost": lambda i: 2.5 if i % 3 == 0 else 1}


def test_a_planted_pattern_is_found():
    found = [pattern(history(120, seed=s, **PLANTED), "links") for s in range(20)]
    assert all(e["label"] == "Likely" and e["status"] == "Supported" and e["effect"] > 1.5 for e in found)
    # A 95% range misses about 1 time in 20.
    assert sum(e["low"] <= 2.5 <= e["high"] for e in found) >= 17


def test_a1_the_formula_is_given():
    library = history(40, **PLANTED)
    assert report(library)["formula"] == "(reactions + comments) / impressions"
    assert report(library, "reach")["formula"] == "impressions"


def test_a2_a_growing_audience_makes_no_pattern():
    """Links only in the later half, while reach grows 20 times. Nothing else differs."""
    hits = 0
    for seed in range(20):
        library = history(80, seed=seed, growth=3.0, text=lambda i: linked(i, 1) if i >= 40 else f"Plain post {i}")
        hits += pattern(library, "links", "reach")["label"] in ("Likely", "Weak")
    assert hits <= 3


def test_a3_new_posts_are_left_out_but_visible():
    library = history(40)
    newest = library["posts"]["linkedin:post:000040"]
    newest["snapshots"][0]["exported"] = newest["day"]
    result = report(library)
    assert result["too_new"] == ["linkedin:post:000040"] and result["posts_compared"] == 39


@pytest.mark.parametrize("group,effect,p,label", [
    (7, 3.0, 0.001, "Not enough posts"), (8, 3.0, 0.001, "Nothing clear"), (10, 3.0, 0.001, "Weak"),
    (14, 3.0, 0.001, "Weak"), (15, 3.0, 0.001, "Likely"), (15, 3.0, 0.10, "Weak"), (15, 3.0, 0.25, "Nothing clear"),
    (60, 1.24, 0.001, "Nothing clear"), (60, 1.25, 0.001, "Likely"), (60, 0.80, 0.001, "Likely"),
    (60, 0.81, 0.001, "Nothing clear"), (60, None, 0.001, "Nothing clear")])
def test_a4_labels_follow_the_rules(group, effect, p, label):
    low, high = (effect * 0.95, effect * 1.05) if effect else (None, None)
    assert stats.label(group, effect, p, low, high) == label


@pytest.mark.parametrize("effect,low,high,label", [
    (2.0, 0.9, 4.0, "Weak"), (2.0, 1.1, 4.0, "Likely"), (2.0, 1.1, None, "Likely"), (2.0, 0.9, None, "Weak"),
    (0.0, 0.0, 0.0, "Likely"), (0.5, 0.2, 1.0, "Weak"), (2.0, None, None, "Weak")])
def test_a_range_that_allows_no_difference_is_never_likely(effect, low, high, label):
    assert stats.label(60, effect, 0.001, low, high) == label


def test_a5_random_data_rarely_gives_a_label():
    likely = labelled = 0
    reports = 200
    for seed in range(reports):
        pick = random.Random(seed)
        values = [2 ** pick.gauss(0, 1.3) for _ in range(80)]
        values = [v / t for v, t in zip(values, stats.typical(values), strict=True)]
        flags = [[pick.random() < 0.3 for _ in values] for _ in range(6)]
        p = stats.adjust([stats.shuffle_test(values, f, f"{seed}{i}", 500) for i, f in enumerate(flags)])
        found = set()
        for flag, corrected in zip(flags, p, strict=True):
            a = [v for v, f in zip(values, flag, strict=True) if f]
            b = [v for v, f in zip(values, flag, strict=True) if not f]
            span = stats.ratio_range(a, b, "x", 200) if corrected < stats.P_LIKELY else (None, None)
            found.add(stats.label(min(len(a), len(b)), stats.ratio(a, b), corrected, *span))
        likely += "Likely" in found
        labelled += bool(found & {"Likely", "Weak"})
    # The targets are 10% and 25%. The margin allows for only 200 reports.
    assert likely / reports <= 0.14 and labelled / reports <= 0.30


def test_a6_same_input_gives_the_same_report():
    assert json.dumps(report(history(80, **PLANTED))) == json.dumps(report(history(80, **PLANTED)))


def test_a7_to_a9_every_pattern_has_a_caution_counts_and_a_range():
    for entry in report(history(80, **PLANTED))["patterns"]:
        assert "not proof" in entry["caution"]
        assert f"{entry['with']['posts']} posts against {entry['without']['posts']}" in entry["sentence"]
        if entry["label"] in ("Likely", "Weak"):
            assert entry["low"] <= entry["effect"] <= entry["high"] and "plausibly" in entry["sentence"]


def test_a10_same_age_results_are_used_and_named():
    library = history(40, exported="2026-01-01")
    for post in library["posts"].values():
        from datetime import date, timedelta
        early = (date.fromisoformat(post["day"]) + timedelta(days=8)).isoformat()
        post["snapshots"].insert(0, snapshot(early, 100, 7, "early"))
    result = measure.build(library, LINKEDIN)
    assert result.age == 7 and "7 days old" in report(library)["basis"]
    assert {r.impressions for r in result.rows} == {100}
    for post in list(library["posts"].values())[:15]:
        del post["snapshots"][0]
    assert measure.build(library, LINKEDIN).age is None  # too few to replace lifetime totals
    assert "lifetime" in report(library)["basis"]


def test_a11_more_tests_never_lower_a_p_value():
    pick = random.Random(3)
    for _ in range(300):
        p = [pick.random() ** 3 for _ in range(6)]
        more = stats.adjust([*p, pick.random() ** 3])
        assert all(b >= a - 1e-12 for a, b in zip(stats.adjust(p), more, strict=False))


def test_k2_only_confirmed_tags_are_tested():
    library = history(60)
    ids = sorted(library["posts"])
    library["tags"]["story"] = {"kind": "topic", "posts": [], "reviewed": [],
                                "pending": {"posts": ids[:20], "reviewed": ids}}
    assert "tag:story" not in [p["key"] for p in report(library)["patterns"]]
    library["tags"]["story"] = {"kind": "topic", "posts": ids[:20], "reviewed": ids[:50], "pending": None}
    entry = pattern(library, "tag:story")
    assert (entry["with"]["posts"], entry["without"]["posts"]) == (20, 30)  # ten posts were never reviewed


def test_top_posts_turn_patterns_off():
    library = history(40)
    library["loads"]["one"].update(scope="range", top_only=True)
    for post in library["posts"].values():
        post["snapshots"][0]["scope"] = "range"
    result = report(library)
    assert result["patterns"] == [] and "only your top posts" in result["patterns_off"]
    assert analysis.rankings(library, LINKEDIN)["weakest"] is None


def test_goals_change_the_measure_and_missing_ones_say_so():
    library = history(60)
    assert report(library, "conversation")["measure"] == "comment rate"
    assert "don't have the numbers" in report(library, "saves")["patterns_off"]
    with pytest.raises(SocialDebriefError):
        report(library, "fame")


def test_the_two_rankings_agree_about_a_post():
    library = history(60)
    best = instant.build(library, LINKEDIN)["best"][0]
    assert analysis.rankings(library, LINKEDIN, "reach", 60)["best"]
    row = next(r for r in measure.build(library, LINKEDIN).rows if r.id == best["id"])
    assert round(row.value, 5) == best["engagement_rate"]


def test_not_supported_needs_a_tight_range():
    assert stats.rules_out_large(0.8, 1.3) and not stats.rules_out_large(0.8, 1.6)
    entry = pattern(history(400, spread=0.3, text=linked), "links")
    assert entry["label"] == "Nothing clear" and entry["status"] == "Not supported so far"


def test_myths_agree_with_patterns_and_admit_limits():
    result = report(history(80, **PLANTED))
    answers = {m["claim"]: m for m in analysis.myths(result, LINKEDIN)}
    links = answers["Links in the text hurt your reach"]
    entry = next(p for p in result["patterns"] if p["key"] == "links")
    assert entry["sentence"] in links["answer"] and "Reach:" in links["answer"] and links["label"] == entry["label"]
    assert "can't test this" in answers["The first hour decides everything"]["answer"]


@pytest.mark.parametrize("text,link,question,hashtags", [
    ("Hello", False, False, 0), ("What now?", False, True, 0), ("Why? Because.", False, False, 0),
    ("Agree?\n\n#work #life #ai", False, True, 3), ("Agree? 👇", False, True, 0),
    ("See https://a.b/c?x=1", True, False, 0), ("What do you think?\nhttps://a.b/c", True, True, 0),
    ("lnkd.in/abc", True, False, 0), ("hashtag#one hashtag#two", False, False, 2), ("C#sharp", False, False, 0),
    ("¿Qué opinas?", False, True, 0)])
def test_traits(text, link, question, hashtags):
    found = features.traits(text)
    assert (found.link, found.question, found.hashtags) == (link, question, hashtags)


def test_a_two_format_split_is_tested_once():
    rows = measure.build(history(40, kind=lambda i: "image" if i % 2 else "text"), LINKEDIN).rows
    keys = [p.key for p in features.patterns(rows, history(40), LINKEDIN)]
    assert sum(k.startswith("format:") for k in keys) == 1


def test_a_thousand_posts_are_analysed_in_reasonable_time():
    import time
    start = time.perf_counter()
    report(history(1000, **PLANTED))
    assert time.perf_counter() - start < 20


def test_every_post_number_has_a_version_ready_to_show():
    """A live answer once showed an engagement rate as 0.20213, because the AI was given only that."""
    from socialdebrief.core.explain import explain
    platform = PLATFORMS["linkedin"]
    library = history(40)
    ranked = analysis.rankings(library, platform)["best"]
    shown = [*ranked, explain(library, platform, ranked[0]["id"])["post"]]
    assert all(r["value_text"].endswith("%") and r["times_text"].endswith("x") for r in shown)
    first = instant.build(library, platform)
    assert first["typical_engagement_rate_text"].endswith("%")
    assert all(r["engagement_rate_text"].endswith("%") for r in first["best"])
    assert analysis.report(library, platform)["typical_value_text"].endswith("%")


def test_nothing_clear_comes_with_a_next_step():
    group = lambda n, which: {"posts": n, "which": which}
    near = {"key": "links", "with": group(5, "with a link"), "without": group(40, "without a link")}
    far = {"key": "hashtags", "with": group(1, "with 3 or more hashtags"), "without": group(44, "with fewer")}
    tested = {"key": "length", "with": group(20, "that are long"), "without": group(25, "that are short")}
    said = analysis._next_step([far, tested, near])
    assert "5 posts with a link" in said and "Write 3 more" in said
    assert "1 post with 3" in analysis._next_step([far])
    assert "tell again" in analysis._next_step([tested])
