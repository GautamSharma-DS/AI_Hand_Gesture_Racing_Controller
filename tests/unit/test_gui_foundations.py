"""GUI-independent theme and real-time configuration smoke tests."""

from src.gui import THEMES, stylesheet
from src.utils.runtime_settings import RuntimeSettings


def test_all_themes_generate_stylesheets() -> None:
    assert set(THEMES) == {"Dark", "Light", "Blue", "Cyber", "Racing"}
    assert all("QWidget" in stylesheet(name) for name in THEMES)


def test_runtime_settings_publish_and_consume() -> None:
    settings = RuntimeSettings()
    observed: list[tuple[str, object]] = []
    settings.subscribe(lambda key, value: observed.append((key, value)))
    settings.set("steering.profile", "pro")
    assert settings.get("steering.profile") == "pro"
    assert settings.consume_changes() == {"steering.profile": "pro"}
    assert settings.consume_changes() == {}
    assert observed == [("steering.profile", "pro")]
