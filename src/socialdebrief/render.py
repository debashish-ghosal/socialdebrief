"""Turn results into plain text for the terminal."""

from __future__ import annotations

from .core import records
from .core.analysis import value_text
from .core.measure import RESPONSE
from .core.model import LIFETIME, Platform


def summary(library: dict, platform: Platform, result: dict, match: dict, loaded: dict | None) -> str:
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
                  "Add your metrics file to see results. Steps: socialdebrief guide"]
        return "\n".join(lines)

    lines.append(f"Posts with metrics: {match['posts_with_metrics']}")
    if match["text_loaded"]:
        rate = f" ({match['rate']:.0%})" if match["rate"] is not None else ""
        lines.append(f"Matched to their text: {match['matched_to_text']}{rate}")
        if match["note"]:
            lines.append(f"Please check: {match['note']}")
        if match["without_words"]:
            lines.append(f"Reposts and posts without words, not counted above: {match['without_words']}")
        if match["uncertain"]:
            lines.append(f"Uncertain matches, left out for now: {match['uncertain']}. "
                         "Review them with: socialdebrief match")
    else:
        lines.append("Post text isn't loaded yet. Topics, openings and draft checks need it.")

    if not result["posts_compared"]:
        lines.append("There is no post at least 7 days old with impressions yet.")
        return "\n".join(lines)
    kind = "lifetime totals" if result["scope"] == LIFETIME else "totals for the export's date range"
    lines.append(f"Typical post: {result['typical_impressions']:,.0f} impressions "
                 f"(median of {result['posts_compared']} posts, {kind})")
    if result["typical_engagement_rate"] is not None:
        lines.append(f"Typical engagement rate: {value_text(result['typical_engagement_rate'], RESPONSE)} "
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
            response = f"  {value_text(row['engagement_rate'], RESPONSE)}" if row["engagement_rate"] is not None else ""
            lines.append(f"  {row['day']}  {row['impressions']:>8,}{response}  {row.get('opening') or ''}".rstrip())
            if row["link"]:
                lines.append(f"      {row['link']}")
    lines.append("\nThese are rankings, not reasons. One strong post doesn't prove why it worked.")
    return "\n".join(lines)


def changes(data: dict) -> str:
    if not data["lines"]:
        return ""
    title = f"What changed since {data['since']}" if data["since"] else "What changed"
    return "\n".join([title, *(f"  {line['text']}" for line in data["lines"])])


def row(post: dict, goal: str) -> str:
    times = f"{post['times_text']} typical" if post.get("times_text") else "not compared"
    return f"  {post['id']}  {post['day']}  {value_text(post.get('value'), goal)}  {times}  {post.get('opening') or ''}".rstrip()


def findings(data: dict) -> str:
    report, goal = data["report"], data["report"]["goal"]
    lines = []
    for story in data["stories"]:
        lines += [f"* {story['headline']}", f"  {story['detail']}", f"  {story['action']}", ""]
    if report["formula"]:
        lines += [f"Measure: {report['measure']} = {report['formula']}",
                  f"Compared: {report['posts_compared']} posts, {report['basis']}"]
        if report["not_compared"]:
            lines.append(f"Left out: {len(report['not_compared'])} posts that no export caught at that age")
        lines.append("")
    if report["patterns_off"]:
        lines.append(report["patterns_off"])
    else:
        by_key = {p["key"]: p for p in report["patterns"]}
        for key in report["findings"]:
            entry = by_key[key]
            lines += [entry["sentence"], *([f"  {entry['reach_sentence']}"] if entry["reach_sentence"] else []),
                      f"  Posts: {', '.join(p['id'] for p in entry['examples'])}"]
        if not report["findings"]:
            lines += ["Nothing clear yet. No pattern is strong enough to report.",
                      *([report["next_step"]] if report["next_step"] else [])]
        for name in ("Nothing clear", "Not enough posts"):
            rest = [p["name"] for p in report["patterns"] if p["label"] == name]
            if rest:
                lines.append(f"{name}: {', '.join(rest)}")
        lines += ["", report["caution"], report["allowance"]]
    for title, rows in (("Best", data["rankings"]["best"]), ("Weakest", data["rankings"]["weakest"])):
        if rows:
            lines += ["", f"{title} by {report['measure']}", *(row(r, goal) for r in rows)]
    return "\n".join(lines)


def myths(answers: list[dict]) -> str:
    return "\n".join(f"{a['claim']}?\n  {a['answer']}" for a in answers)


def explain(data: dict) -> str:
    lines = [data["summary"]]
    if data["formula"]:
        lines.append(f"{data['measure'].capitalize()} = {data['formula']}")
    lines += data["guesses"] + [data[k] for k in ("guesses_note", "text_note") if k in data]
    return "\n".join([*lines, data["caution"]])


def draft(data: dict, goal: str) -> str:
    basic = data["basic"]
    usual = basic["your_usual_words"]
    lines = [
        basic["about"], "",
        f"Length: {basic['words']} words" + (
            f". Yours are usually {usual['low']} to {usual['high']} ({usual['posts']} posts)" if usual else ""),
        "Shown on a phone, roughly:", *(f"  | {line}" for line in basic["opening"]["shown_on_a_phone"].splitlines()),
        f"Links: {basic['links']['count']}" + (
            f", the first one {basic['links']['first_link']}" if basic["links"]["first_link"] else ""),
        f"Longest paragraph: {basic['longest_paragraph_words']} words",
        f"Lines with a question: {basic['questions']}. Ends with one: {'yes' if basic['ends_with_question'] else 'no'}",
        f"Hashtags: {basic['hashtags']}",
        f"Reading level: {basic['reading_level']['grade'] if basic['reading_level']['grade'] is not None else 'none'}. "
        f"{basic['reading_level']['note']}"]
    if data["similar"]:
        lines += ["", "Similar past posts", *(row(r, goal) for r in data["similar"])]
    if data["similar_note"]:
        lines += ["", data["similar_note"]]
    if data["backtest"]:
        lines.append(data["backtest"]["note"])
    return "\n".join(lines)


def tag_list(tags: list[dict]) -> str:
    lines = []
    for t in tags:
        state = f"confirmed, {len(t['posts'])} posts" if t["confirmed"] else "not confirmed"
        waiting = f", {len(t['suggested'])} suggested posts waiting for you" if t["suggested"] else ""
        lines.append(f"{t['name']} ({t['kind']}): {state}{waiting}")
    return "\n".join(lines) or "There are no tags yet."


def guesses(entries: list[dict], score: dict) -> str:
    lines = [score["verdict"]]
    for g in entries:
        lines.append(f"{g['id']}  {g['day']}  {g['result']}")
        lines += [f"    maybe {pid}. Answer with: socialdebrief guesses --same {g['id']} {pid}, or --different"
                  for pid in g["maybe"]]
    return "\n".join(lines)


def results(data: dict, details: list[dict] | None) -> str:
    if not data["total"]:
        return "You haven't logged any results yet."
    def counts(found: dict) -> str:
        return ", ".join(f"{kind}: {n}" for kind, n in found.items())
    lines = [counts(data["total"]), *(f"  {r['post']}  {counts(r['counts'])}" for r in data["by_post"])]
    for r in details or []:
        lines.append(f"  {r['id']}  {r['day']}  {r['kind']}  {r['value'] or ''}  {r['note'] or ''}".rstrip())
    return "\n".join([*lines, data["about"], *([records.NAMES_WARNING] if details else [])])
