"""Read dates without ever guessing between day-first and month-first."""

from __future__ import annotations

import re
from datetime import UTC, date, datetime, timedelta

from .errors import NeedAnswer, SocialDebriefError
from .tables import Cell, is_missing

_MONTHS = {m: i + 1 for i, m in enumerate(
    "jan feb mar apr may jun jul aug sep oct nov dec".split())}


def day_of(created: float) -> date:
    return datetime.fromtimestamp(created, UTC).date()


def _make(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _named(text: str) -> date | None:
    match = re.match(r"([a-z]{3})[a-z]*\.? (\d{1,2}),? (\d{4})\b", text.lower())
    if match and match[1] in _MONTHS:
        return _make(int(match[3]), _MONTHS[match[1]], int(match[2]))
    match = re.match(r"(\d{1,2}) ([a-z]{3})[a-z]*\.?,? (\d{4})\b", text.lower())
    if match and match[2] in _MONTHS:
        return _make(int(match[3]), _MONTHS[match[2]], int(match[1]))
    return None


def parse_days(
    values: list[Cell], created: list[float | None] | None = None, order: str | None = None
) -> list[date | None]:
    """Read a column of dates.

    A date like 3/4/2026 is only accepted when something settles the order: another date in
    the column, the exact time the platform stores in the post's ID, or the user.
    """
    created = created or [None] * len(values)
    days: list[date | None] = [None] * len(values)
    unclear: dict[int, tuple[int, int, int]] = {}
    for index, value in enumerate(values):
        if is_missing(value):
            continue
        if isinstance(value, (int, float)):  # Excel stores dates as days since 1899-12-30
            if not 36526 <= value < 73051:
                raise SocialDebriefError("The date column has a value that isn't a date.")
            days[index] = date(1899, 12, 30) + timedelta(days=int(value))
            continue
        text = value.strip()
        if match := re.match(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)", text):
            days[index] = _make(*map(int, match.groups()))
        elif match := re.match(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})(?!\d)", text):
            first, second, year = map(int, match.groups())
            unclear[index] = (first, second, year + 2000 if year < 100 else year)
            continue
        else:
            days[index] = _named(text)
        if days[index] is None:
            raise SocialDebriefError("The date column has a value that isn't a date.")

    if unclear:
        orders = {}
        for name in [order] if order else ["mdy", "dmy"]:
            read = {i: _make(y, *((a, b) if name == "mdy" else (b, a))) for i, (a, b, y) in unclear.items()}
            if all(read.values()):
                orders[name] = read
        if not orders:
            raise SocialDebriefError("The dates in this file don't follow one clear order.")
        if len(orders) == 2 and orders["mdy"] != orders["dmy"]:
            settled = _settle(orders, created)
            if settled is None:
                raise NeedAnswer(
                    "The dates could be month first or day first, such as 3/4/2026. "
                    "Which is it? Run the command again with --dates mdy or --dates dmy."
                )
            orders = {settled: orders[settled]}
        for index, day in next(iter(orders.values())).items():
            days[index] = day
    return days


def _settle(orders: dict[str, dict[int, date]], created: list[float | None]) -> str | None:
    """Let the times stored in post IDs pick the order, but only when they clearly agree.

    A few may disagree, since a scheduled post could get its ID before it is published.
    """
    telling = [i for i, day in orders["mdy"].items() if created[i] is not None and day != orders["dmy"][i]]
    if not telling:
        return None
    share = {
        name: sum(abs((read[i] - day_of(created[i])).days) <= 1 for i in telling) / len(telling)
        for name, read in orders.items()
    }
    best, other = sorted(share, key=share.get, reverse=True)
    return best if share[best] >= 0.8 and share[other] <= 0.2 else None
