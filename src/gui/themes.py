"""Pure stylesheet theme engine."""

THEMES: dict[str, dict[str, str]] = {
    "Dark": {"background": "#17191f", "panel": "#23262f", "text": "#f0f2f5", "accent": "#ffb020"},
    "Light": {"background": "#f2f4f7", "panel": "#ffffff", "text": "#20242b", "accent": "#d97800"},
    "Blue": {"background": "#101b2d", "panel": "#172b46", "text": "#edf6ff", "accent": "#36a8ff"},
    "Cyber": {"background": "#090d13", "panel": "#111a24", "text": "#dffcff", "accent": "#00f5d4"},
    "Racing": {"background": "#130f10", "panel": "#24191b", "text": "#fff4f4", "accent": "#ef3340"},
}


def stylesheet(theme_name: str) -> str:
    """Return a complete Qt stylesheet for a named theme."""
    theme = THEMES[theme_name]
    return (
        f"QWidget {{ background: {theme['background']}; color: {theme['text']}; "
        "font-family: 'Segoe UI'; }}"
        f"QTabWidget::pane, QGroupBox, QPlainTextEdit {{ background: {theme['panel']}; "
        "border: 1px solid #3a3f4b; border-radius: 8px; }}"
        f"QPushButton {{ background: {theme['accent']}; color: #101216; border: 0; "
        "border-radius: 6px; padding: 8px 14px; font-weight: 600; }}"
        "QPushButton:disabled { background: #555b65; }"
        f"QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {{ background: {theme['panel']}; "
        "border: 1px solid #555b65; border-radius: 5px; padding: 6px; }}"
        "QSlider::groove:horizontal { height: 6px; background: #454b56; }"
        f"QSlider::handle:horizontal {{ width: 16px; background: {theme['accent']}; "
        "margin: -5px 0; border-radius: 8px; }"
    )
