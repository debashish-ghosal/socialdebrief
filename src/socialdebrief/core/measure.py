"""Turn saved history into one comparable number per post."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from statistics import median

from . import stats
from .errors import SocialDebriefError
from .model import LIFETIME, Platform

SETTLED_DAYS = 7
REQUIRED = ("reactions", "comments")
AGES = {28: range(26, 31), 7: range(7, 10)}  # under 7 days is always too new
MIN_SAME_AGE = 30

RESPONSE = "response"
GOALS = {
    RESPONSE: "engagement rate",
    "reach": "reach",
    "conversation": "comment rate",
    "followers": "follower rate",
    "saves": "save rate",
}


@dataclass
class Row:
    id: str
    post: dict
    metrics: dict
    exported: str | None
    age: int | None
    impressions: float | None
    value: float | None = None  # the chosen measure
    relative: float | None = None  # value compared with the user's typical post nearby
    reach: float | None = None  # impressions, compared the same way

    @property
    def too_new(self) -> bool:
        return self.age is not None and self.age < SETTLED_DAYS


@dataclass
class Measured:
    goal: str
    scope: str | None
    age: int | None  # 7 or 28 for a same-age comparison
    top_only: bool
    parts: tuple[str, ...]
    formula: str | None
    rows: list[Row] = field(default_factory=list)  # settled, in time order
    too_new: list[Row] = field(default_factory=list)
    others: list[Row] = field(default_factory=list)  # settled, but with no result at the age compared
    totals: list[Row] = field(default_factory=list)  # every settled post at its newest totals, never compared
    problem: str | None = None  # why the chosen measure can't be compared

    @property
    def name(self) -> str:
        return GOALS[self.goal]

    @property
    def basis(self) -> str:
        if self.age:
            return f"results at about {self.age} days old"
        if self.scope == LIFETIME:
            return "lifetime totals, so older posts have had longer to grow"
        return "totals for the export's date range"

    def typical_value(self) -> float | None:
        values = [r.value for r in self.rows if r.value is not None]
        return median(values) if values else None

    def typical_impressions(self) -> float | None:
        """For the posts being compared, at the age they are compared."""
        counts = [r.impressions for r in self.rows if r.impressions is not None]
        return median(counts) if counts else None

    def find(self, pid: str) -> Row | None:
        return next((r for r in [*self.rows, *self.too_new, *self.others] if r.id == pid), None)


def age_of(post: dict, exported: str | None) -> int | None:
    if not post["day"] or not exported:
        return None
    return (date.fromisoformat(exported) - date.fromisoformat(post["day"])).days


def choose(library: dict) -> tuple[dict[str, dict], str | None, dict]:
    """One result per post, all of the same kind. Lifetime and date-range totals never mix."""
    chosen = {}
    for pid, post in library["posts"].items():
        lifetime = [s for s in post["snapshots"] if s["scope"] == LIFETIME]
        if lifetime:
            chosen[pid] = lifetime[-1]
    if chosen:
        return chosen, LIFETIME, {}
    ranges = [(v["exported"], k) for k, v in library["loads"].items() if v["has_metrics"] and v["posts"]]
    if not ranges:
        return {}, None, {}
    newest = max(ranges)[1]  # two date ranges can't be compared either
    for pid, post in library["posts"].items():
        for snapshot in post["snapshots"]:
            if snapshot["load"] == newest:
                chosen[pid] = snapshot
    return chosen, library["loads"][newest]["scope"], library["loads"][newest]


def impressions_of(metrics: dict) -> float | None:
    """Impressions, or None when the count can't be right: zero, or fewer than the reactions.

    Real files hold both, mostly for old posts. Used as they are, they give rates such as 3,000%.
    """
    count = metrics.get("impressions")
    return count if count and count >= metrics.get("reactions", 0) else None


def _at_age(library: dict, target: int) -> dict[str, dict]:
    found = {}
    for pid, post in library["posts"].items():
        near = [(abs(age - target), s["exported"], s["load"], s) for s in post["snapshots"]
                if s["scope"] == LIFETIME and (age := age_of(post, s["exported"])) in AGES[target]]
        if near:
            found[pid] = min(near, key=lambda n: n[:3])[3]
    return found


def same_age(library: dict, chosen: dict[str, dict]) -> tuple[dict[str, dict], int | None]:
    """Use same-age results only when they cover enough of the posts to replace lifetime totals."""
    settled = [p for p, s in chosen.items()
               if (age := age_of(library["posts"][p], s["exported"])) is None or age >= SETTLED_DAYS]
    for target in AGES:
        found = _at_age(library, target)
        if len(found) >= max(MIN_SAME_AGE, len(settled) / 2):
            return found, target
    return chosen, None


def rate_parts(chosen: dict[str, dict], platform: Platform) -> tuple[str, ...]:
    """Use only the parts every rated post has, so posts are compared like for like."""
    rated = [s["metrics"] for s in chosen.values() if all(m in s["metrics"] for m in REQUIRED)]
    if rated:
        return REQUIRED + tuple(
            m for m in platform.response_metrics if m not in REQUIRED and all(m in r for r in rated))
    if any("engagements" in s["metrics"] for s in chosen.values()):
        return ("engagements",)
    return ()


def _goal_parts(goal: str, chosen: dict[str, dict], platform: Platform) -> tuple[str, ...]:
    if goal == RESPONSE:
        return rate_parts(chosen, platform)
    if goal == "reach":
        return ("impressions",)
    wanted = {"conversation": ("comments",), "followers": ("followers_gained",),
              "saves": platform.save_metrics}[goal]
    return tuple(m for m in wanted if any(m in s["metrics"] for s in chosen.values()))


def formula(goal: str, parts: tuple[str, ...], platform: Platform) -> str | None:
    if not parts:
        return None
    names = [platform.metric_labels.get(p, p.replace("_", " ")) for p in parts]
    if goal == "reach":
        return "impressions"
    return f"({' + '.join(names)}) / impressions"


def build(library: dict, platform: Platform, goal: str | None = None) -> Measured:
    goal = goal or library["settings"]["goal"] or RESPONSE
    if goal not in GOALS:
        raise SocialDebriefError(f"Goals are: {', '.join(GOALS)}.")
    chosen, scope, load = choose(library)
    age = None
    latest = chosen
    if scope == LIFETIME:
        chosen, age = same_age(library, chosen)
    parts = _goal_parts(goal, chosen, platform)
    result = Measured(goal, scope, age, bool(load.get("top_only")), parts, formula(goal, parts, platform))

    def read(pid: str, snapshot: dict) -> Row:
        post, metrics = library["posts"][pid], snapshot["metrics"]
        row = Row(pid, post, metrics, snapshot["exported"], age_of(post, snapshot["exported"]),
                  impressions_of(metrics))
        if parts and row.impressions and all(p in metrics for p in parts):
            total = sum(metrics[p] for p in parts)
            row.value = total if goal == "reach" else total / row.impressions
        return row

    for pid, snapshot in latest.items():
        row = read(pid, snapshot)
        if row.too_new:
            result.too_new.append(row)
            continue
        result.totals.append(row)
        if pid in chosen:
            result.rows.append(read(pid, chosen[pid]) if age else row)
        else:  # no result at that age, so it is shown but not compared
            result.others.append(row)
    for rows in (result.rows, result.too_new, result.others, result.totals):
        rows.sort(key=_when)
    _compare(result.rows, "impressions", "reach")
    _compare(result.rows, "value", "relative")
    if not parts:
        result.problem = f"Your files don't have the numbers needed for {result.name}."
    elif result.rows and not any(r.relative is not None for r in result.rows):
        result.problem = f"Most of your posts have a {result.name} of zero, so it can't be compared."
    return result


def _when(row: Row) -> tuple:
    return row.post["day"] or "", row.post["created"] or 0, row.id


def _compare(rows: list[Row], source: str, target: str) -> None:
    have = [r for r in rows if getattr(r, source) is not None]
    values = [getattr(r, source) for r in have]
    if not values or not median(values):
        return
    for row, value, usual in zip(have, values, stats.typical(values), strict=True):
        setattr(row, target, value / usual)
