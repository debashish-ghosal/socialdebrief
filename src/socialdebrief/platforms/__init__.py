"""The platforms built into SocialDebrief. Outside plugins are not loaded."""

from ..core.model import Platform
from .linkedin import LinkedIn

PLATFORMS: dict[str, Platform] = {p.key: p for p in (LinkedIn(),)}
