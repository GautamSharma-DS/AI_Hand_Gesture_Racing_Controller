"""Load and validate YAML game profiles."""

from pathlib import Path

from src.controller.key_mapping import validate_mapping
from src.utils.file_handler import load_yaml

from .base_profile import ConfiguredGameProfile, GameProfile
from .racing_limits_profile import RacingLimitsProfile


def load_profile(path: Path) -> GameProfile:
    """Load a game profile from YAML."""
    data = load_yaml(path)
    game = data.get("game", {})
    name = str(game.get("name", "Unknown game"))
    platform = str(game.get("platform", "Unknown platform"))
    mapping = validate_mapping(data.get("key_mapping", {}))
    profile_id = str(game.get("id", path.stem))
    if profile_id == "racing_limits":
        return RacingLimitsProfile(name, platform, mapping)
    return ConfiguredGameProfile(profile_id, name, platform, mapping)
