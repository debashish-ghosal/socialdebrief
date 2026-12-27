"""Topics and opening styles. The AI suggests them, the user confirms them, the program tests them."""

from __future__ import annotations

import re

from .errors import SocialDebriefError
from .features import MAX_TAGS
from .merge import resolve

KINDS = ("topic", "opening")


def waiting(library: dict) -> list[str]:
    """Posts with text that at least one confirmed tag hasn't covered. All of them if there are none."""
    confirmed = [set(t["reviewed"]) for t in library["tags"].values() if t["reviewed"]]
    covered = set.intersection(*confirmed) if confirmed else set()
    posts = library["posts"]
    return sorted((p for p in posts if posts[p]["text"] and p not in covered),
                  key=lambda p: (posts[p]["day"] or "", p))


def show(library: dict, limit: int) -> list[dict]:
    """The posts to tag, with no results of any kind."""
    todo = [p for p in waiting(library) if p not in library["shown"]] or waiting(library)
    batch = todo[:limit]
    library["shown"] = sorted({*library["shown"], *batch})
    return [{"id": p, "untrusted_text": library["posts"][p]["text"]} for p in batch]


def suggest(library: dict, name: str, kind: str, posts: list[str]) -> None:
    name = re.sub(r"\s+", " ", name).strip().lower()
    if not re.fullmatch(r"\w[\w &'/-]{0,39}", name):
        raise SocialDebriefError("A tag name needs 1 to 40 letters, numbers or spaces.")
    if kind not in KINDS:
        raise SocialDebriefError(f"A tag is a {' or an '.join(KINDS)} style.")
    chosen = {resolve(library, p) for p in posts}
    read = {resolve(library, p) for p in library["shown"]}
    if unread := chosen - read:
        raise SocialDebriefError(f"{len(unread)} of those posts haven't been read yet. Run socialdebrief tag posts first.")
    if not chosen:
        raise SocialDebriefError("A tag needs at least one post.")
    tag = library["tags"].setdefault(name, {"kind": kind, "posts": [], "reviewed": [], "pending": None})
    # Posts already decided stay as the user left them.
    fresh = read - set(tag["reviewed"])
    tag["pending"] = {"posts": sorted(chosen & fresh), "reviewed": sorted(fresh)}


def get(library: dict, name: str) -> dict:
    tag = library["tags"].get(name.strip().lower())
    if tag is None:
        raise SocialDebriefError(f'There is no tag called "{name}".')
    return tag


def confirm(library: dict, name: str) -> None:
    tag = get(library, name)
    if not tag["pending"]:
        raise SocialDebriefError("There is nothing waiting to be confirmed for that tag.")
    others = sum(1 for t in library["tags"].values() if t["reviewed"] and t is not tag)
    if others >= MAX_TAGS:
        raise SocialDebriefError(f"You can test up to {MAX_TAGS} tags at once. Drop one first.")
    tag["posts"] = sorted({*tag["posts"], *tag["pending"]["posts"]})
    tag["reviewed"] = sorted({*tag["reviewed"], *tag["pending"]["reviewed"]})
    tag["pending"] = None


def change(library: dict, name: str, posts: list[str], include: bool) -> None:
    tag = get(library, name)
    chosen = {resolve(library, p) for p in posts}
    target = tag["pending"] or tag
    if include:
        target["posts"] = sorted({*target["posts"], *chosen})
    else:  # out of the suggestion and out of what was confirmed before
        for part in (tag, target):
            part["posts"] = sorted(set(part["posts"]) - chosen)
    target["reviewed"] = sorted({*target["reviewed"], *chosen})


def drop(library: dict, name: str) -> None:
    get(library, name)
    del library["tags"][name.strip().lower()]


def listing(library: dict) -> list[dict]:
    return [{"name": name, "kind": t["kind"], "confirmed": bool(t["reviewed"]), "posts": t["posts"],
             "suggested": t["pending"]["posts"] if t["pending"] else []}
            for name, t in sorted(library["tags"].items())]


def follow_merges(library: dict) -> None:
    """Point saved records at a post's current ID after two entries were joined."""
    def now(ids: list[str]) -> list[str]:
        return sorted({resolve(library, p) for p in ids})
    library["shown"] = now(library["shown"])
    for tag in library["tags"].values():
        for part in (tag, tag["pending"]):
            if part:
                part["posts"], part["reviewed"] = now(part["posts"]), now(part["reviewed"])
