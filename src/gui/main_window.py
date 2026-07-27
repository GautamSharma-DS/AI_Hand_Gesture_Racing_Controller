"""Nonblocking PySide6 desktop control center."""

import logging
import sys
import traceback
from pathlib import Path
from typing import Any

from src import __version__
from src.diagnostics import export_diagnostics
from src.game_profiles import GameManager
from src.main import RacingControllerApplication, load_runtime_config
from src.ml import GestureActionMapping
from src.utils.file_handler import atomic_write_text
from src.utils.logger import configure_logging, log_directory
from src.utils.resources import editable_config_path, resource_path
from src.utils.runtime_settings import RuntimeSettings
from src.utils.user_settings import UserSettingsStore

from .themes import THEMES, stylesheet

LOGGER = logging.getLogger(__name__)


def _qt() -> dict[str, Any]:
    """Lazy-load PySide6 so CLI installations remain usable."""
    try:
        from PySide6.QtCore import Qt, QThread, Signal
        from PySide6.QtWidgets import (
            QApplication,
            QComboBox,
            QHBoxLayout,
            QLabel,
            QLineEdit,
            QMainWindow,
            QMessageBox,
            QPlainTextEdit,
            QPushButton,
            QSlider,
            QSpinBox,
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
        "QMessageBox": QMessageBox,
        "QLineEdit": QLineEdit,
        "QPlainTextEdit": QPlainTextEdit,
        "QPushButton": QPushButton,
        "QSpinBox": QSpinBox,
        "QSlider": QSlider,
        "QTabWidget": QTabWidget,
        "QVBoxLayout": QVBoxLayout,
        "QWidget": QWidget,
    }


def run_gui(config_path: Path | None = None) -> int:
    """Create and run the desktop GUI."""
    config_path = config_path or resource_path("config/default_config.yaml")
    qt = _qt()
    QApplication, QMainWindow = qt["QApplication"], qt["QMainWindow"]
    QWidget, QTabWidget = qt["QWidget"], qt["QTabWidget"]
    QVBoxLayout, QHBoxLayout = qt["QVBoxLayout"], qt["QHBoxLayout"]
    QLabel, QPushButton, QComboBox = qt["QLabel"], qt["QPushButton"], qt["QComboBox"]
    QPlainTextEdit, QSlider = qt["QPlainTextEdit"], qt["QSlider"]
    QLineEdit, QSpinBox = qt["QLineEdit"], qt["QSpinBox"]
    QThread, Signal = qt["QThread"], qt["Signal"]
    QMessageBox = qt["QMessageBox"]

    settings = RuntimeSettings()
    settings_store = UserSettingsStore()
    user_settings = settings_store.load()

    class ControllerWorker(QThread):  # type: ignore[misc,valid-type]
        """Run the OpenCV controller away from the Qt event loop."""

        failed = Signal(str)
        status_changed = Signal(str)
        finished_cleanly = Signal()

        def __init__(self, dry_run: bool) -> None:
            super().__init__()
            self.dry_run = dry_run

        def run(self) -> None:
            try:
                parser_args = type(
                    "Args",
                    (),
                    {
                        "config": config_path,
                        "profile": resource_path("config/racing_limits.yaml"),
                        "calibration": None,
                        "camera_index": None,
                        "dry_run": self.dry_run,
                        "live": not self.dry_run,
                        "no_preview": False,
                        "record": False,
                        "record_session": False,
                        "debug": False,
                    },
                )()
                config = load_runtime_config(parser_args)
                configure_logging(
                    Path(config["logging"]["config_file"]),
                    bool(config["application"]["debug"]),
                )
                config["machine_learning"]["action_mapping"] = str(
                    editable_config_path("gesture_actions.yaml")
                )
                RacingControllerApplication(
                    config,
                    parser_args.profile,
                    runtime_settings=settings,
                    status_callback=self.status_changed.emit,
                ).run()
                self.finished_cleanly.emit()
            except Exception as exc:
                details = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
                LOGGER.exception("Controller preview worker failed")
                self.failed.emit(
                    "Controller Test could not start.\n\n"
                    f"{type(exc).__name__}: {exc}\n\n"
                    f"See the Logs page and {log_directory() / 'controller.log'} "
                    "for details.\n\n"
                    f"{details}"
                )

    class MainWindow(QMainWindow):  # type: ignore[misc,valid-type]
        """Tabbed desktop dashboard sharing core services with the CLI."""

        def __init__(self) -> None:
            super().__init__()
            self.worker: ControllerWorker | None = None
            self.setWindowTitle(f"AI Hand Gesture Racing Controller {__version__}")
            self.resize(1180, 760)
            tabs = QTabWidget()
            self.setCentralWidget(tabs)
            self.logs = QPlainTextEdit()
            self.logs.setReadOnly(True)
            self.controller_status = QLabel("Controller: STOPPED")
            for name in (
                "Dashboard",
                "Camera",
                "Calibration",
                "Profiles",
                "Game Selection",
                "Performance",
                "Session Replay",
                "Dataset Recorder",
                "Model Training",
                "Model Evaluation",
                "Action Mapping",
                "Model Status",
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
                layout.addWidget(self.controller_status)
                layout.addWidget(
                    QLabel(
                        f"Camera: {user_settings.selected_camera_id} | "
                        f"Profile: {user_settings.selected_profile_id} | "
                        "Recognizer: Hybrid deterministic + ML fallback"
                    )
                )
                layout.addWidget(
                    QLabel("CLOSED FIST = ACCELERATE | OPEN PALM = BRAKE | " "NO HAND = RELEASE")
                )
                start = QPushButton("Start Controller Test")
                live = QPushButton("Start Controller (LIVE)")
                stop = QPushButton("Stop Controller")
                emergency = QPushButton("EMERGENCY STOP")
                start.clicked.connect(lambda: self._start(True))
                live.clicked.connect(self._start_live)
                stop.clicked.connect(lambda: settings.set("shutdown_requested", True))
                emergency.clicked.connect(self._emergency_stop)
                start_row = QHBoxLayout()
                start_row.addWidget(start)
                start_row.addWidget(live)
                safety_row = QHBoxLayout()
                safety_row.addWidget(stop)
                safety_row.addWidget(emergency)
                layout.addLayout(start_row)
                layout.addLayout(safety_row)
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
                selected_index = combo.findData(user_settings.selected_profile_id)
                if selected_index >= 0:
                    combo.setCurrentIndex(selected_index)
                combo.currentIndexChanged.connect(
                    lambda index: self._select_game(str(combo.itemData(index)))
                )
                layout.addWidget(combo)
            elif name == "Camera":
                layout.addWidget(QLabel(f"Selected: {user_settings.selected_camera_id}"))
                layout.addWidget(
                    QLabel(
                        "Camera health is shown in the controller preview. Start failures and "
                        "disconnects are reported explicitly and trigger safe key release."
                    )
                )
                next_camera = QPushButton("Switch to next camera")
                next_camera.clicked.connect(lambda: settings.set("camera.next", True))
                layout.addWidget(next_camera)
            elif name == "Calibration":
                layout.addWidget(
                    QLabel(
                        "Calibration is optional. The guided webcam flow measures neutral and "
                        "left/right range, hand distance, open palm, and relaxed fist."
                    )
                )
                launch = QPushButton("Start Webcam Calibration")
                launch.clicked.connect(
                    lambda: self._launch_tool(
                        "scripts/calibrate_controller.py",
                        ["--force", "--output", "data/calibration/default.yaml"],
                    )
                )
                layout.addWidget(launch)
            elif name == "Session Replay":
                slider = QSlider(qt["Qt"].Horizontal)
                layout.addWidget(QLabel("Timeline"))
                layout.addWidget(slider)
                layout.addWidget(
                    QLabel(
                        "Replay controls: pause, step, speed, and seek use the " "replay backend."
                    )
                )
            elif name == "Dataset Recorder":
                label = QLineEdit()
                label.setPlaceholderText("Gesture label (for example open_palm)")
                count = QSpinBox()
                count.setRange(10, 10000)
                count.setValue(100)
                record = QPushButton("Open Webcam Recorder")
                record.clicked.connect(
                    lambda: self._launch_tool(
                        "scripts/record_gesture_dataset.py",
                        [label.text().strip(), "--sample-count", str(count.value())],
                    )
                )
                layout.addWidget(label)
                layout.addWidget(count)
                layout.addWidget(record)
            elif name == "Model Training":
                train = QPushButton("Train and Evaluate Models")
                train.clicked.connect(
                    lambda: self._launch_tool("scripts/train_gesture_model.py", [])
                )
                layout.addWidget(train)
            elif name in {"Model Evaluation", "Model Status"}:
                artifact = (
                    Path("models/trained/gesture_model.evaluation.json")
                    if name == "Model Evaluation"
                    else Path("models/trained/gesture_model.metadata.json")
                )
                view = QPlainTextEdit()
                view.setReadOnly(True)
                refresh = QPushButton("Refresh")
                refresh.clicked.connect(
                    lambda: view.setPlainText(
                        artifact.read_text(encoding="utf-8")
                        if artifact.exists()
                        else "No trained model artifact is available."
                    )
                )
                layout.addWidget(refresh)
                layout.addWidget(view)
            elif name == "Action Mapping":
                mapping_path = editable_config_path("gesture_actions.yaml")
                layout.addWidget(
                    QLabel("Locked pedals: CLOSED FIST = ACCELERATE | OPEN PALM = BRAKE")
                )
                editor = QPlainTextEdit()
                if mapping_path.exists():
                    editor.setPlainText(mapping_path.read_text(encoding="utf-8"))
                save = QPushButton("Validate and Save Mapping")

                def save_mapping() -> None:
                    try:
                        import yaml

                        mapping = GestureActionMapping.from_mapping(
                            yaml.safe_load(editor.toPlainText())
                        )
                        mapping.validate()
                        atomic_write_text(mapping_path, editor.toPlainText())
                        self.logs.appendPlainText("Saved gesture action mapping.")
                    except (OSError, ValueError, yaml.YAMLError) as exc:
                        self.logs.appendPlainText(f"Mapping was not saved: {exc}")

                save.clicked.connect(save_mapping)
                reset = QPushButton("Reset Mapping to Defaults")

                def reset_mapping() -> None:
                    import yaml

                    defaults = resource_path("config/gesture_actions.yaml").read_text(
                        encoding="utf-8"
                    )
                    mapping = GestureActionMapping.from_mapping(yaml.safe_load(defaults))
                    mapping.save(mapping_path)
                    editor.setPlainText(defaults)
                    self.logs.appendPlainText("Gesture mapping reset to release defaults.")

                reset.clicked.connect(reset_mapping)
                layout.addWidget(editor)
                layout.addWidget(save)
                layout.addWidget(reset)
            elif name == "Themes":
                combo = QComboBox()
                combo.addItems(list(THEMES))
                combo.setCurrentText(user_settings.theme)
                combo.currentTextChanged.connect(self._select_theme)
                layout.addWidget(combo)
            elif name == "Logs":
                layout.addWidget(self.logs)
            elif name == "About":
                layout.addWidget(
                    QLabel(
                        f"Version {__version__}<br>"
                        "Privacy-first local computer vision. No telemetry, cloud service, "
                        "or automatic network discovery.<br>"
                        "Game compatibility depends on accepting keyboard input."
                    )
                )
                diagnostics = QPushButton("Export Sanitized Diagnostics")
                diagnostics.clicked.connect(self._export_diagnostics)
                layout.addWidget(diagnostics)
            else:
                layout.addWidget(QLabel("Settings update the shared runtime configuration bus."))
            layout.addStretch()
            return page

        def _launch_tool(self, script: str, arguments: list[str]) -> None:
            if not arguments or arguments[0]:
                import subprocess

                subprocess.Popen([sys.executable, script, *arguments])
            else:
                self.logs.appendPlainText("Enter a gesture label before recording.")

        def _start(self, dry_run: bool) -> None:
            if self.worker and self.worker.isRunning():
                self.logs.appendPlainText("Controller is already running.")
                return
            settings.set("shutdown_requested", False)
            settings.set("emergency_stop", False)
            settings.set("game.profile", user_settings.selected_profile_id)
            self.worker = ControllerWorker(dry_run)
            self.worker.failed.connect(self._controller_failed)
            self.worker.status_changed.connect(self._controller_status_changed)
            self.worker.finished.connect(
                lambda: self.controller_status.setText("Controller: STOPPED")
            )
            self.controller_status.setText(
                "Controller: TEST MODE" if dry_run else "Controller: LIVE"
            )
            self.worker.start()

        def _controller_status_changed(self, status: str) -> None:
            self.controller_status.setText(f"Controller: {status.upper()}")
            self.logs.appendPlainText(f"Controller: {status}")

        def _controller_failed(self, message: str) -> None:
            self.controller_status.setText("Controller: ERROR")
            self.logs.appendPlainText(message)
            QMessageBox.critical(self, "Controller preview failed", message)

        def _start_live(self) -> None:
            answer = QMessageBox.warning(
                self,
                "Enable live keyboard output?",
                "Live mode sends keys to the focused game. Verify test mode first. "
                "Q, Escape, Stop, and Emergency Stop release all keys.",
                QMessageBox.Yes | QMessageBox.Cancel,
                QMessageBox.Cancel,
            )
            if answer == QMessageBox.Yes:
                self._start(False)

        def _emergency_stop(self) -> None:
            settings.set("emergency_stop", True)
            self.controller_status.setText("Controller: EMERGENCY STOP")
            self.logs.appendPlainText("Emergency stop requested; releasing all keys.")

        def _select_game(self, profile_id: str) -> None:
            user_settings.selected_profile_id = profile_id
            settings_store.save(user_settings)
            settings.set("game.profile", profile_id)

        def _select_theme(self, value: str) -> None:
            QApplication.instance().setStyleSheet(stylesheet(value))
            user_settings.theme = value
            settings_store.save(user_settings)

        def _export_diagnostics(self) -> None:
            output = Path("output/diagnostics.json")
            export_diagnostics(
                output,
                {"selected_camera_id": user_settings.selected_camera_id},
                user_settings.selected_profile_id,
                Path("logs/controller.log"),
            )
            self.logs.appendPlainText(f"Diagnostics exported to {output}")

        def closeEvent(self, event: Any) -> None:
            settings.set("emergency_stop", True)
            if self.worker:
                self.worker.wait(3000)
            event.accept()

    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(stylesheet(user_settings.theme))
    window = MainWindow()
    window.show()
    if not user_settings.first_run_completed:
        QMessageBox.information(
            window,
            "Welcome",
            "A safe Generic WASD profile and controller test mode are selected. "
            "Closed fist accelerates; open palm brakes; removing your hand releases controls. "
            "Calibration is optional.",
        )
        user_settings.first_run_completed = True
        settings_store.save(user_settings)
    return int(app.exec())
