"""Configuration validation and merging."""

from copy import deepcopy
from typing import Any

from src.exceptions import ConfigurationError


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge mappings without mutating inputs."""
    result = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = deepcopy(value)
    return result


def validate_config(config: dict[str, Any]) -> None:
    """Validate essential ranges and required sections."""
    required = (
        "application",
        "camera",
        "hand_tracking",
        "steering",
        "gestures",
        "smoothing",
        "controller",
        "visualization",
        "recording",
    )
    missing = [name for name in required if name not in config]
    if missing:
        raise ConfigurationError(f"Missing configuration sections: {missing}")
    if int(config["camera"]["index"]) < 0:
        raise ConfigurationError("camera.index must be non-negative")
    for key in ("min_detection_confidence", "min_tracking_confidence"):
        value = float(config["hand_tracking"][key])
        if not 0.0 <= value <= 1.0:
            raise ConfigurationError(f"hand_tracking.{key} must be in [0, 1]")
    if int(config["camera"]["requested_width"]) < 1:
        raise ConfigurationError("camera.requested_width must be positive")
    if float(config["camera"]["preview_scale"]) <= 0:
        raise ConfigurationError("camera.preview_scale must be positive")
    if int(config["hand_tracking"]["max_num_hands"]) != 2:
        raise ConfigurationError("Version 2 requires hand_tracking.max_num_hands=2")
    alpha = float(config["hand_tracking"]["point_smoothing_alpha"])
    if not 0.0 < alpha <= 1.0:
        raise ConfigurationError("point_smoothing_alpha must be in (0, 1]")
    for section in ("hand_tracking", "steering"):
        if float(config[section]["one_euro_min_cutoff"]) <= 0:
            raise ConfigurationError(f"{section}.one_euro_min_cutoff must be positive")
        if float(config[section]["one_euro_beta"]) < 0:
            raise ConfigurationError(f"{section}.one_euro_beta cannot be negative")
    if config["steering"]["response_curve"] not in {
        "linear",
        "cubic",
        "exponential",
        "sigmoid",
    }:
        raise ConfigurationError("steering.response_curve is unsupported")
    confidence = float(config["hand_tracking"]["minimum_gesture_confidence"])
    if not 0 <= confidence <= 1:
        raise ConfigurationError("minimum_gesture_confidence must be in [0, 1]")
    visualization = config["visualization"]
    if not 0 < float(visualization["panel_alpha"]) <= 1:
        raise ConfigurationError("visualization.panel_alpha must be in (0, 1]")
    if float(visualization["ui_scale"]) <= 0:
        raise ConfigurationError("visualization.ui_scale must be positive")
    if "calibration" not in config or int(config["calibration"]["samples_per_stage"]) < 10:
        raise ConfigurationError("calibration.samples_per_stage must be at least 10")
    if config["accessibility"]["steering_mode"] not in {"single_hand", "two_hand"}:
        raise ConfigurationError("accessibility.steering_mode is invalid")
    if config["accessibility"]["handed_mode"] not in {"any", "left", "right"}:
        raise ConfigurationError("accessibility.handed_mode is invalid")
