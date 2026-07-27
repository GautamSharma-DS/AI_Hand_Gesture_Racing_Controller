"""Release-build asset validation."""

from pathlib import Path


def test_packaging_definitions_exist_and_reference_plugins() -> None:
    spec = Path("packaging/controller.spec").read_text(encoding="utf-8")
    installer = Path("packaging/installer.iss").read_text(encoding="utf-8")
    assert '("plugins", "plugins")' in spec
    assert "AIHandGestureRacingController.exe" in installer
