"""Copy the skills into the user's AI tool. Every tool gets the same text."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .errors import SocialDebriefError

SOURCE = Path(__file__).parent.parent / "skills"
# Where each tool looks for skills, inside the home folder or a project folder.
TOOLS = {
    "claude": ("Claude Code", ".claude/skills"),
    "codex": ("Codex", ".agents/skills"),
    "cursor": ("Cursor", ".cursor/skills"),
    "gemini": ("Gemini CLI", ".agents/skills"),
}


@dataclass
class Change:
    path: Path
    text: str
    action: str  # "add", "replace" or "same"


def names() -> list[str]:
    return sorted(p.parent.name for p in SOURCE.glob("*/SKILL.md"))


def plan(tool: str, root: Path) -> list[Change]:
    if tool not in TOOLS:
        raise SocialDebriefError(f"Choose a tool: {', '.join(TOOLS)}.")
    changes = []
    for name in names():
        text = (SOURCE / name / "SKILL.md").read_text(encoding="utf-8")
        path = root / TOOLS[tool][1] / name / "SKILL.md"
        if not path.exists():
            action = "add"
        else:
            action = "same" if path.read_text(encoding="utf-8", errors="replace") == text else "replace"
        changes.append(Change(path, text, action))
    return changes


def apply(changes: list[Change]) -> None:
    for change in changes:
        if change.action != "same":
            change.path.parent.mkdir(parents=True, exist_ok=True)
            change.path.write_text(change.text, encoding="utf-8", newline="\n")
