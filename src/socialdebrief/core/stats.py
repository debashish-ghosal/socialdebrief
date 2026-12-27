"""The statistics in PRD section 12, using only the standard library.

Nothing here knows what a post is. Every result is repeatable, because each random step has a
fixed seed.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from itertools import combinations
from math import inf
from statistics import median

NEIGHBOURS = 10
FEW = 30  # with fewer posts, compare with the median of all of them
PERIOD = 10  # posts per time period when shuffling
SHUFFLES = 10_000
RESAMPLES = 2_000
MIN_GROUP, MIN_WEAK, MIN_LIKELY = 8, 10, 15
WORTH_MENTIONING = 1.25
LARGE = 1.5
P_WEAK, P_LIKELY = 0.25, 0.10

NOT_ENOUGH, NOTHING, WEAK, LIKELY = "Not enough posts", "Nothing clear", "Weak", "Likely"


def typical(values: Sequence[float]) -> list[float]:
    """The typical value around each post. Values must be in time order."""
    if not values:
        return []
    overall = median(values)
    if len(values) < FEW:
        return [overall] * len(values)
    around = []
    for i in range(len(values)):
        near = [*values[max(0, i - NEIGHBOURS):i], *values[i + 1:i + 1 + NEIGHBOURS]]
        around.append(median(near) or overall)
    return around


def ranks(values: Sequence[float]) -> list[int]:
    """Twice the usual rank, so that ties stay whole numbers."""
    order = sorted(range(len(values)), key=values.__getitem__)
    result = [0] * len(values)
    start = 0
    while start < len(order):
        end = start
        while end + 1 < len(order) and values[order[end + 1]] == values[order[start]]:
            end += 1
        for i in order[start:end + 1]:
            result[i] = start + end + 2
        start = end + 1
    return result


def periods(count: int) -> list[range]:
    """Split posts in time order into periods. A short last period joins the one before it."""
    starts = list(range(0, count, PERIOD))
    if len(starts) > 1 and count - starts[-1] < PERIOD // 2:
        starts.pop()
    return [range(a, b) for a, b in zip(starts, [*starts[1:], count], strict=True)]


def shuffle_test(values: Sequence[float], member: Sequence[bool], seed: str,
                 shuffles: int = SHUFFLES) -> float:
    """How often shuffled labels look at least this different. Values must be in time order.

    Labels are shuffled only within a period, so a growing audience can't create a pattern.
    Picking a random set of posts to carry the label is the same as shuffling the labels.
    """
    pick = random.Random(f"shuffle:{seed}")
    score = ranks(values)
    observed, expected = 0, 0.0
    totals = [0] * shuffles
    for period in periods(len(values)):
        inside = [score[i] for i in period]
        chosen = [score[i] for i in period if member[i]]
        if not chosen or len(chosen) == len(inside):
            continue
        observed += sum(chosen)
        expected += len(chosen) * sum(inside) / len(inside)
        possible = [sum(c) for c in combinations(inside, len(chosen))]
        totals = [a + b for a, b in zip(totals, pick.choices(possible, k=shuffles), strict=True)]
    distance = abs(observed - expected) - 1e-9
    return (1 + sum(abs(t - expected) >= distance for t in totals)) / (1 + shuffles)


def ratio(a: Sequence[float], b: Sequence[float]) -> float | None:
    bottom = median(b)
    return median(a) / bottom if bottom else None


def ratio_range(a: Sequence[float], b: Sequence[float], seed: str,
                resamples: int = RESAMPLES) -> tuple[float, float]:
    """A 95% range for the ratio of medians, by resampling each group."""
    pick = random.Random(f"range:{seed}")
    found = []
    for _ in range(resamples):
        top, bottom = median(pick.choices(a, k=len(a))), median(pick.choices(b, k=len(b)))
        found.append(top / bottom if bottom else (inf if top else 1.0))
    found.sort()
    cut = int(resamples * 0.025)
    return found[cut], found[-cut - 1]


def adjust(p_values: Sequence[float]) -> list[float]:
    """Holm's correction. Testing one more pattern can only raise the others, never lower them."""
    order = sorted(range(len(p_values)), key=lambda i: (p_values[i], i))
    result = [0.0] * len(p_values)
    highest = 0.0
    for place, i in enumerate(order):
        highest = max(highest, min(1.0, p_values[i] * (len(p_values) - place)))
        result[i] = highest
    return result


def label(smaller_group: int, effect: float | None, p_adjusted: float | None,
          low: float | None, high: float | None) -> str:
    """Low and high are the plausible range. A missing high end means it has no limit."""
    if smaller_group < MIN_GROUP or p_adjusted is None:
        return NOT_ENOUGH
    if effect is None:
        return NOTHING
    apart = effect >= WORTH_MENTIONING or effect <= 1 / WORTH_MENTIONING
    # A range that still allows "no difference" is too unsure for the strongest label.
    allows_none = low is None or (low <= 1 and (high is None or high >= 1))
    if apart and smaller_group >= MIN_LIKELY and p_adjusted < P_LIKELY and not allows_none:
        return LIKELY
    if apart and smaller_group >= MIN_WEAK and p_adjusted < P_WEAK:
        return WEAK
    return NOTHING


def rules_out_large(low: float, high: float) -> bool:
    return low > 1 / LARGE and high < LARGE


def rank_correlation(a: Sequence[float], b: Sequence[float]) -> float:
    x, y = ranks(a), ranks(b)
    mx, my = sum(x) / len(x), sum(y) / len(y)
    top = sum((i - mx) * (j - my) for i, j in zip(x, y, strict=True))
    size = (sum((i - mx) ** 2 for i in x) * sum((j - my) ** 2 for j in y)) ** 0.5
    return top / size if size else 0.0


def correlation_test(a: Sequence[float], b: Sequence[float], seed: str, shuffles: int = 2_000) -> float:
    """The chance of a positive link at least this strong if there were none."""
    pick = random.Random(f"correlation:{seed}")
    observed, mixed, hits = rank_correlation(a, b), list(b), 0
    for _ in range(shuffles):
        pick.shuffle(mixed)
        hits += rank_correlation(a, mixed) >= observed - 1e-12
    return (1 + hits) / (1 + shuffles)
