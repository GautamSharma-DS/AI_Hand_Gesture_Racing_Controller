# Changelog

## 1.0.0 — 2026-07-27

- Finalized the local hybrid gesture controller with closed fist for acceleration,
  naturally open palm for braking, and safe release on no hand.
- Unified steering, pedals, and optional actions through the conflict-safe keyboard
  dispatcher with explicit live activation and emergency stop.
- Added full-frame multi-camera capture, calibration, recording/replay, diagnostics,
  ML dataset/training tools, game plugins, and the PySide6 control center.
- Added generic WASD and arrow-key profiles, per-user first-run settings, validated
  profile interchange, packaged-resource resolution, and sanitized diagnostics export.
- Prepared the PyInstaller release with bundled configuration, plugins, model artifacts,
  documentation, and MediaPipe resources.
