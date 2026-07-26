"""Load and validate YAML game profiles."""

from pathlib import Path

from src.controller.key_mapping import validate_mapping
from src.utils.file_handler import load_yaml

from .base_profile import GameProfile


def load_profile(path: Path) -> GameProfile:
    """Load a game profile from YAML."""
    data = load_yaml(path)
    game = data.get("game", {})
    return GameProfile(
        str(game.get("name", "Unknown game")),
        str(game.get("platform", "Unknown platform")),
        validate_mapping(data.get("key_mapping", {})),
    )
