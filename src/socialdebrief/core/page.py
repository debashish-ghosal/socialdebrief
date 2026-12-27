"""Everything the metrics page shows, taken from the same results the AI tool gets."""

from __future__ import annotations

from . import analysis, changes, insights, instant, measure, playbook, records, stories, view
from .merge import match_report
from .model import Platform

VIEWS = ("overview", "trends", "patterns", "advice", "posts", "playbook")  # broad to specific


def build(library: dict, platform: Platform) -> dict:
    report = analysis.report(library, platform)
    measured = measure.build(library, platform)
    rows = {r.id: r for r in [*measured.rows, *measured.too_new, *measured.others]}
    tagged: dict[str, list[str]] = {}
    for name, tag in sorted(library["tags"].items()):
        for pid in tag["posts"] if tag["reviewed"] else ():
            tagged.setdefault(pid, []).append(name)
    results = records.result_counts(library)
    counts = {r["post"]: r["counts"] for r in results["by_post"]}
    posts = []
    for pid, post in sorted(library["posts"].items()):
        row = rows.get(pid)
        shown = view.post(library, platform, pid, text=True)
        shown.update(
            text=post["text"], tags=tagged.get(pid, []), results=counts.get(pid, {}),
            metrics=row.metrics if row else {}, age_days=row.age if row else None,
            impressions=row.impressions if row else None, value=row.value if row else None,
            times_typical=row.relative if row else None, reach_times_typical=row.reach if row else None,
            value_text=analysis.value_text(row.value if row else None, measured.goal),
            times_text=analysis.times(row.relative) if row and row.relative is not None else None,
            too_new=bool(row and row.too_new), measured=row is not None)
        line = view.opening(post["text"], 91)
        shown["opening"] = f"{line[:90]}..." if line and len(line) > 90 else line
        posts.append(shown)
    summary = instant.build(library, platform)
    changed = changes.build(library, platform, report)
    waiting = playbook.suggestions(library, report, changed["exported"])
    return {
        "stories": stories.build(measured, report, summary, text=True),
        "tiles": insights.tiles(library, platform, measured, report, summary, waiting),
        "months": insights.months([*measured.totals, *measured.too_new]),
        "format_mix": insights.formats(measured, platform),
        "typical_metrics": insights.typical_metrics(measured.rows),
        "platform": platform.key, "platform_name": platform.name, "account": library["account"],
        "demo": library["demo"], "metric_labels": platform.metric_labels, "formats": platform.formats,
        "match": match_report(library), "summary": summary, "report": report,
        "rankings": analysis.rankings(library, platform), "myths": analysis.myths(report, platform),
        "changes": changed, "posts": posts,
        "playbook": playbook.as_data(library, report),
        "guesses": [records.public_guess(g, text=False) for g in library["guesses"]],
        "guess_score": records.score(library), "results": results,
    }
