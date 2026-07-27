"""Optional game workspace integration."""

from .browser_workspace import (
    BrowserWorkspaceManager,
    IntegrationDecision,
    select_integration_mode,
    validate_game_url,
    webengine_available,
)

__all__ = [
    "BrowserWorkspaceManager",
    "IntegrationDecision",
    "select_integration_mode",
    "validate_game_url",
    "webengine_available",
]
