"""A monthly reminder for any calendar app. It holds a title, a date and a repeat rule."""

from __future__ import annotations

from datetime import date, timedelta

TITLE = "Export your posts"


def first_day(today: date, day: int) -> date:
    """The next time that day of the month comes round, at least a week from now."""
    start = today + timedelta(days=7)
    while start.day != day:
        start += timedelta(days=1)
    return start


def calendar(start: date) -> str:
    # The standard requires an ID and a stamp. Both are the same for every user.
    day = start.strftime("%Y%m%d")
    return "\r\n".join([
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//PostHindsight//Reminder//EN", "BEGIN:VEVENT",
        "UID:export-your-posts@posthindsight", f"DTSTAMP:{day}T000000Z", f"DTSTART;VALUE=DATE:{day}",
        "RRULE:FREQ=MONTHLY", f"SUMMARY:{TITLE}", "END:VEVENT", "END:VCALENDAR", ""])
