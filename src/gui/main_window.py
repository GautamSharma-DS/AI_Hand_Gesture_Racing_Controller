"""Nonblocking PySide6 desktop control center."""

import sys
from pathlib import Path
from typing import Any

from src.game_profiles import GameManager
from src.main import RacingControllerApplication, load_runtime_config
from src.utils.runtime_settings import RuntimeSettings

from .themes import THEMES, stylesheet


def _qt() -> dict[str, Any]:
    """Lazy-load PySide6 so CLI installations remain usable."""
    try:
        from PySide6.QtCore import Qt, QThread, Signal
        from PySide6.QtWidgets import (
            QApplication,
            QComboBox,
            QHBoxLayout,
            QLabel,
            QMainWindow,
            QPlainTextEdit,
            QPushButton,
            QSlider,
            QTabWidget,
            QVBoxLayout,
            QWidget,
        )
    except ImportError as exc:
        raise RuntimeError("Desktop GUI requires: pip install PySide6") from exc
    return {
        "Qt": Qt,
        "QThread": QThread,
        "Signal": Signal,
        "QApplication": QApplication,
        "QComboBox": QComboBox,
        "QHBoxLayout": QHBoxLayout,
        "QLabel": QLabel,
        "QMainWindow": QMainWindow,
        "QPlainTextEdit": QPlainTextEdit,
        "QPushButton": QPushButton,
        "QSlider": QSlider,
        "QTabWidget": QTabWidget,
        "QVBoxLayout": QVBoxLayout,
        "QWidget": QWidget,
    }


def run_gui(config_path: Path = Path("config/default_config.yaml")) -> int:
    """Create and run the desktop GUI."""
    qt = _qt()
    QApplication, QMainWindow = qt["QApplication"], qt["QMainWindow"]
    QWidget, QTabWidget = qt["QWidget"], qt["QTabWidget"]
    QVBoxLayout, QHBoxLayout = qt["QVBoxLayout"], qt["QHBoxLayout"]
    QLabel, QPushButton, QComboBox = qt["QLabel"], qt["QPushButton"], qt["QComboBox"]
    QPlainTextEdit, QSlider = qt["QPlainTextEdit"], qt["QSlider"]
    QThread, Signal = qt["QThread"], qt["Signal"]

    settings = RuntimeSettings()

    class ControllerWorker(QThread):  # type: ignore[misc,valid-type]
        """Run the OpenCV controller away from the Qt event loop."""

        failed = Signal(str)
        finished_cleanly = Signal()

        def run(self) -> None:
            try:
                parser_args = type(
                    "Args",
                    (),
                    {
                        "config": config_path,
                        "profile": Path("config/racing_limits.yaml"),
                        "calibration": None,
                        "camera_index": None,
                        "dry_run": True,
                        "live": False,
                        "no_preview": False,
                        "record": False,
                        "record_session": False,
                        "debug": False,
                    },
                )()
                config = load_runtime_config(parser_args)
                RacingControllerApplication(
                    config, parser_args.profile, runtime_settings=settings
                ).run()
                self.finished_cleanly.emit()
            except Exception as exc:
                self.failed.emit(str(exc))

    class MainWindow(QMainWindow):  # type: ignore[misc,valid-type]
        """Tabbed desktop dashboard sharing core services with the CLI."""

        def __init__(self) -> None:
            super().__init__()
            self.worker: ControllerWorker | None = None
            self.setWindowTitle("AI Hand Gesture Racing Controller")
            self.resize(1180, 760)
            tabs = QTabWidget()
            self.setCentralWidget(tabs)
            self.logs = QPlainTextEdit()
            self.logs.setReadOnly(True)
            for name in (
                "Dashboard",
                "Camera",
                "Calibration",
                "Profiles",
                "Game Selection",
                "Performance",
                "Session Replay",
                "Logs",
                "Configuration",
                "Themes",
                "About",
            ):
                tabs.addTab(self._page(name), name)

        def _page(self, name: str) -> Any:
            page = QWidget()
            layout = QVBoxLayout(page)
            layout.addWidget(QLabel(f"<h2>{name}</h2>"))
            if name == "Dashboard":
                row = QHBoxLayout()
                start, stop = QPushButton("Start Dry Run"), QPushButton("Stop")
                start.clicked.connect(self._start)
                stop.clicked.connect(lambda: settings.set("shutdown_requested", True))
                row.addWidget(start)
                row.addWidget(stop)
                layout.addLayout(row)
            elif name == "Profiles":
                combo = QComboBox()
                combo.addItems(["easy", "normal", "pro"])
                combo.currentTextChanged.connect(
                    lambda value: settings.set("steering.profile", value)
                )
                layout.addWidget(combo)
            elif name == "Game Selection":
                combo = QComboBox()
                profiles = GameManager().discover()
                for profile_id, profile in profiles.items():
                    combo.addItem(profile.name, profile_id)
                combo.currentIndexChanged.connect(
                    lambda index: settings.set("game.profile", combo.itemData(index))
                )
                layout.addWidget(combo)
            elif name == "Camera":
                next_camera = QPushButton("Switch to next camera")
                next_camera.clicked.connect(lambda: settings.set("camera.next", True))
                layout.addWidget(next_camera)
            elif name == "Session Replay":
                slider = QSlider(qt["Qt"].Horizontal)
                layout.addWidget(QLabel("Timeline"))
                layout.addWidget(slider)
                layout.addWidget(
                    QLabel(
                        "Replay controls: pause, step, speed, and seek use the " "replay backend."
                    )
                )
            elif name == "Themes":
                combo = QComboBox()
                combo.addItems(list(THEMES))
                combo.currentTextChanged.connect(
                    lambda value: QApplication.instance().setStyleSheet(stylesheet(value))
                )
                layout.addWidget(combo)
            elif name == "Logs":
                layout.addWidget(self.logs)
            elif name == "About":
                layout.addWidget(
                    QLabel(
                        "Privacy-first local computer vision. No telemetry, cloud service, "
                        "or automatic network discovery."
                    )
                )
            else:
                layout.addWidget(QLabel("Settings update the shared runtime configuration bus."))
            layout.addStretch()
            return page

        def _start(self) -> None:
            if self.worker and self.worker.isRunning():
                return
            settings.set("shutdown_requested", False)
            self.worker = ControllerWorker()
            self.worker.failed.connect(self.logs.appendPlainText)
            self.worker.start()

        def closeEvent(self, event: Any) -> None:
            settings.set("shutdown_requested", True)
            if self.worker:
                self.worker.wait(3000)
            event.accept()

    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(stylesheet("Dark"))
    window = MainWindow()
    window.show()
    return int(app.exec())
