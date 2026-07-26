"""Configurable game profiles."""

from .base_profile import GameProfile
from .profile_loader import load_profile

__all__ = ["GameProfile", "load_profile"]
