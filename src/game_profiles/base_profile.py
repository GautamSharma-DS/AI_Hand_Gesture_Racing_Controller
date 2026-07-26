"""Game-profile model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class GameProfile:
    """Game metadata and logical-to-physical key mapping."""

    name: str
    platform: str
    key_mapping: dict[str, str]
