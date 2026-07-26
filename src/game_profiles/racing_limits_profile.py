"""Racing Limits profile specialization."""

from .base_profile import GameProfile


def default_racing_limits_profile() -> GameProfile:
    """Return documented fallback arrow-key controls."""
    return GameProfile(
        "Racing Limits",
        "CrazyGames (browser)",
        {
            "accelerate": "up",
            "brake": "down",
            "left": "left",
            "right": "right",
        },
    )
