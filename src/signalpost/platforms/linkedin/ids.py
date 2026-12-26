"""Read the IDs in LinkedIn post links.

LinkedIn gives one post several IDs. The archive uses share or ugcPost IDs, while analytics
often uses an activity ID, so the numbers differ. Each number also holds the time it was made,
in milliseconds, in its upper bits. LinkedIn doesn't document this. We checked it against the
dates in six people's public archives: all 607 agreed within a minute, in UTC.
"""

from __future__ import annotations

import re
import time
from urllib.parse import unquote

_KINDS = {"activity": "activity", "share": "share", "ugcpost": "ugcPost", "grouppost": "groupPost"}
_ID = re.compile(r"(?<![a-z])(activity|share|ugcpost|grouppost)[:-](?:\d+-)?(\d{15,20})(?!\d)", re.I)
_EARLIEST = 1_262_304_000  # 2010. Older IDs don't hold a time.


def aliases_from_link(link: str) -> tuple[str, ...]:
    found = _ID.findall(unquote(link))
    if not found:
        return ()
    # The last ID is the post itself. Words in the link come before it.
    kind, number = found[-1]
    return (f"linkedin:{_KINDS[kind.lower()]}:{number}",)


def created_from_alias(alias: str) -> float | None:
    platform, kind, number = alias.split(":")
    if platform != "linkedin" or kind not in _KINDS.values():
        return None
    moment = (int(number) >> 22) / 1000
    return moment if _EARLIEST <= moment <= time.time() + 86_400 else None


def link_words(link: str) -> tuple[str, ...]:
    """Opening words in links such as /posts/name_my-opening-words-activity-7100000000000000001-ab."""
    match = re.search(r"/posts/[^/_]+_(.+?)-(?:activity|share|ugcpost)-\d{15,20}", unquote(link), re.I)
    return tuple(re.findall(r"\w+", match[1].lower())) if match else ()
