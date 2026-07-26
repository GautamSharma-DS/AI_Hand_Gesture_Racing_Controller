"""CLI and real-time application orchestration."""

import argparse
import logging
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from src.calibration.calibration_manager import apply_calibration
from src.calibration.calibration_storage import load_calibration
from src.camera import CameraManager, FrameProcessor, scale_preview
from src.controller import CommandManager, KeyboardController
from src.controller.emergency_stop import is_stop_key, preview_window_closed
from src.exceptions import ApplicationError, RecordingError
from src.game_profiles import load_profile
from src.gesture import Command
from src.gesture.accelerator_detector import AcceleratorDetector
from src.gesture.brake_detector import BrakeDetector
from src.gesture.gesture_detector import GestureDetector
from src.gesture.steering_detector import SteeringDetector
from src.hand_tracking.hand_detector import HandDetector
from src.hand_tracking.landmark_extractor import LandmarkExtractor
from src.hand_tracking.role_tracker import HandRoleTracker
from src.performance import PerformanceMonitor, PerformanceSnapshot
from src.recording import ScreenshotManager, VideoRecorder
from src.smoothing import CommandStabilizer
from src.utils.file_handler import load_yaml
from src.utils.logger import configure_logging
from src.utils.validators import deep_merge, validate_config
from src.visualization import OverlayRenderer, VisualizationSettings

LOGGER = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Create the public command-line interface."""
    parser = argparse.ArgumentParser(
        description="Control a browser racing game with webcam hand gestures."
    )
    parser.add_argument("--config", type=Path, default=Path("config/default_config.yaml"))
    parser.add_argument("--profile", type=Path, default=Path("config/racing_limits.yaml"))
    parser.add_argument("--calibration", type=Path)
    parser.add_argument("--camera-index", type=int)
    parser.add_argument("--dry-run", action="store_true", help="Never emit keyboard events")
    parser.add_argument(
        "--live", action="store_true", help="Enable real keyboard events (verify dry-run first)"
    )
    parser.add_argument("--no-preview", action="store_true")
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--debug", action="store_true")
    return parser


def load_runtime_config(args: argparse.Namespace) -> dict[str, Any]:
    """Load YAML and apply CLI overrides."""
    config = load_yaml(args.config)
    profile_data = load_yaml(args.profile)
    for section in (
        "camera",
        "steering",
        "gestures",
        "smoothing",
        "controller",
        "visualization",
        "recording",
    ):
        if section in profile_data:
            config[section] = deep_merge(config.get(section, {}), profile_data[section])
    if args.camera_index is not None:
        config["camera"]["index"] = args.camera_index
    if args.live and args.dry_run:
        raise ValueError("--live and --dry-run are mutually exclusive")
    if args.live:
        config["application"]["dry_run"] = False
    if args.dry_run:
        config["application"]["dry_run"] = True
    if args.no_preview:
        config["visualization"]["enabled"] = False
    if args.record:
        config["recording"]["enabled"] = True
    if args.debug:
        config["application"]["debug"] = True
    calibration = load_calibration(args.calibration)
    if args.calibration is not None:
        apply_calibration(config, calibration)
    validate_config(config)
    return config


class RacingControllerApplication:
    """Own all real-time components and guarantee cleanup."""

    def __init__(
        self, config: dict[str, Any], profile_path: Path, calibration_loaded: bool = False
    ) -> None:
        self.config = config
        self.profile = load_profile(profile_path)
        self.calibration_loaded = calibration_loaded

    def run(self) -> None:
        """Initialize the pipeline and run until an emergency-stop event."""
        import cv2

        cfg = self.config
        camera_cfg, tracking_cfg = cfg["camera"], cfg["hand_tracking"]
        steering_cfg, threshold_cfg = cfg["steering"], cfg["gestures"]["thresholds"]
        dry_run = bool(cfg["application"]["dry_run"])
        preview = bool(cfg["visualization"]["enabled"])
        keyboard = KeyboardController(dry_run=dry_run)
        manager = CommandManager(
            keyboard,
            self.profile.key_mapping,
            float(cfg["controller"]["lost_tracking_release_timeout"]),
        )
        camera: CameraManager | None = None
        detector: HandDetector | None = None
        recorder: VideoRecorder | None = None
        shutdown_reason = "normal exit"
        try:
            camera = CameraManager(
                int(camera_cfg["index"]),
                int(camera_cfg["requested_width"]),
                int(camera_cfg["requested_height"]),
                int(camera_cfg["fps"]),
                list(camera_cfg["backend_order"]),
                list(camera_cfg["fallback_resolutions"]),
                int(camera_cfg["processing_width"]),
                float(camera_cfg["preview_scale"]),
                int(camera_cfg["warmup_frames"]),
                camera_cfg.get("autofocus"),
                camera_cfg.get("exposure"),
            )
            detector = HandDetector(
                **{
                    key: tracking_cfg[key]
                    for key in (
                        "static_image_mode",
                        "max_num_hands",
                        "model_complexity",
                        "min_detection_confidence",
                        "min_tracking_confidence",
                    )
                }
            )
            processor = FrameProcessor(
                bool(camera_cfg["flip_horizontal"]), camera.diagnostics.processing_resolution
            )
            extractor = LandmarkExtractor()
            role_tracker = HandRoleTracker(
                **{
                    key: tracking_cfg[key]
                    for key in (
                        "reference_point",
                        "persistence_frames",
                        "persistence_ms",
                        "max_reference_jump",
                        "point_smoothing_alpha",
                    )
                }
            )
            steering_detector = SteeringDetector(
                **{
                    key: value
                    for key, value in steering_cfg.items()
                    if key
                    in {
                        "neutral_angle",
                        "minimum_hand_span",
                        "enter_left_threshold",
                        "exit_left_threshold",
                        "enter_right_threshold",
                        "exit_right_threshold",
                        "maximum_angle",
                        "normalized_left_range",
                        "normalized_right_range",
                        "invert",
                        "angle_smoothing_alpha",
                        "median_window",
                        "max_angle_jump",
                    }
                }
            )
            gesture_detector = GestureDetector(
                AcceleratorDetector(float(threshold_cfg["accelerate_y"])),
                BrakeDetector(float(threshold_cfg["brake_y"])),
            )
            pedal_stabilizer = CommandStabilizer(
                int(cfg["smoothing"].get("pedal_stable_frames", 3)), Command.IDLE
            )
            renderer = OverlayRenderer(
                bool(cfg["visualization"]["draw_landmarks"]),
                bool(cfg["visualization"]["draw_status"]),
                VisualizationSettings(
                    **{
                        key: cfg["visualization"][key]
                        for key in (
                            "ui_scale",
                            "landmark_radius",
                            "palm_landmark_radius",
                            "connection_thickness",
                            "steering_line_thickness",
                            "panel_alpha",
                            "show_camera_diagnostics",
                            "show_performance_metrics",
                            "show_raw_angle",
                            "show_smoothed_angle",
                            "show_wheel_circle",
                        )
                    }
                ),
            )
            monitor = PerformanceMonitor()
            metrics = PerformanceSnapshot()
            screenshots = ScreenshotManager(Path("output/screenshots"))
            if cfg["recording"]["enabled"]:
                recorder = VideoRecorder(
                    Path(cfg["recording"]["output_directory"]),
                    str(cfg["recording"]["codec"]),
                    float(cfg["recording"]["fps"]),
                )
            window_name = str(cfg["visualization"]["window_name"])
            LOGGER.info(
                "Started %s mode for %s", "dry-run" if dry_run else "LIVE", self.profile.name
            )
            while True:
                frame_started = time.perf_counter()
                stage_started = time.perf_counter()
                captured = camera.read()
                capture_seconds = time.perf_counter() - stage_started
                processed = processor.process(captured)
                stage_started = time.perf_counter()
                raw_result = detector.process(processed.rgb)
                inference_seconds = time.perf_counter() - stage_started
                stage_started = time.perf_counter()
                height, width = processed.bgr.shape[:2]
                hands = extractor.extract(raw_result, width, height, processed.timestamp)
                steering_hands = role_tracker.update(hands)
                hand_seconds = time.perf_counter() - stage_started
                stage_started = time.perf_counter()
                steering = steering_detector.detect(steering_hands)
                steering_command = steering.command
                pedal = pedal_stabilizer.update(gesture_detector.detect_pedal(hands))
                manager.apply(steering_command, pedal, steering.valid)
                steering_seconds = time.perf_counter() - stage_started
                stage_started = time.perf_counter()
                rendered = renderer.render(
                    processed.bgr,
                    hands,
                    steering,
                    pedal,
                    metrics,
                    keyboard.active_keys,
                    dry_run,
                    bool(recorder and recorder.active),
                    self.calibration_loaded,
                    steering_hands,
                    camera.diagnostics,
                )
                render_seconds = time.perf_counter() - stage_started
                metrics = monitor.update(
                    frame_started,
                    {
                        "capture": capture_seconds,
                        "inference": inference_seconds,
                        "hand_processing": hand_seconds,
                        "steering": steering_seconds,
                        "render": render_seconds,
                    },
                )
                if recorder and not recorder.active:
                    try:
                        recorder.start((width, height))
                    except RecordingError:
                        LOGGER.exception("Recording disabled after initialization failure")
                        recorder = None
                if recorder:
                    recorder.write(rendered)
                if preview:
                    cv2.imshow(
                        window_name, scale_preview(rendered, float(camera_cfg["preview_scale"]))
                    )
                    key_code = cv2.waitKey(1)
                    if is_stop_key(key_code) or preview_window_closed(window_name):
                        shutdown_reason = "preview emergency stop"
                        break
                    if key_code & 0xFF in (ord("p"), ord("P")):
                        LOGGER.info("Saved screenshot: %s", screenshots.save(rendered))
        except KeyboardInterrupt:
            shutdown_reason = "KeyboardInterrupt"
        finally:
            manager.shutdown()
            if recorder:
                recorder.stop()
            if detector:
                detector.close()
            if camera:
                camera.release()
            cv2.destroyAllWindows()
            LOGGER.info("Shutdown complete (%s); all active keys released", shutdown_reason)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return a process exit code."""
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        config = load_runtime_config(args)
        configure_logging(
            Path(config["logging"]["config_file"]), bool(config["application"]["debug"])
        )
        RacingControllerApplication(
            config,
            args.profile,
            calibration_loaded=bool(args.calibration and args.calibration.exists()),
        ).run()
        return 0
    except (ApplicationError, OSError, ValueError) as exc:
        logging.getLogger(__name__).error("%s", exc)
        return 1
