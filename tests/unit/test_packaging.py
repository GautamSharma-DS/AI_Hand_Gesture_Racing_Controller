"""Release-build asset validation."""

from pathlib import Path


def test_packaging_definitions_exist_and_reference_plugins() -> None:
    spec = Path("packaging/controller.spec").read_text(encoding="utf-8")
    installer = Path("packaging/installer.iss").read_text(encoding="utf-8")
    assert 'project_root / "plugins"' in spec
    assert '"models/trained"' in spec
    assert 'project_root / "gui.py"' in spec
    assert "AIHandGestureRacingController.exe" in installer
