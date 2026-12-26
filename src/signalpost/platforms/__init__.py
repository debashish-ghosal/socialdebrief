"""The platforms built into SignalPost. Outside plugins are not loaded."""

from ..core.model import Platform
from .linkedin import LinkedIn

PLATFORMS: dict[str, Platform] = {p.key: p for p in (LinkedIn(),)}
