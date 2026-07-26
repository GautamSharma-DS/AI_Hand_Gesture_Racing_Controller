# Troubleshooting

- Camera unavailable/wrong camera: close other camera apps and run
  `python scripts/check_camera.py --max-index 6`, then pass `--camera-index`.
- MediaPipe install fails: use 64-bit CPython 3.10/3.11 and upgrade pip.
- MediaPipe Solutions unavailable: verify Python 3.11 and reinstall the pinned
  `mediapipe==0.10.21` requirements.
- Only one hand/flicker: use bright even front lighting, a contrasting background,
  avoid overlapping palms, and keep both complete hands inside the frame.
- Game ignores input: use `--live`, click the game canvas, and verify its current keys.
- Steering reversed: toggle `steering.invert`; excessive jitter: enlarge the dead zone
  or smoothing window, improve light, and keep both hands visible.
- Low FPS: request a smaller camera resolution and disable recording.
- View still too narrow: preview scaling cannot increase physical optical field of
  view. Use an external wide-angle webcam or phone camera if the full uncropped sensor
  frame still cannot contain both hands comfortably. 1280x720 is a pixel mode, not a
  guarantee of wider optical FOV.
- Calibration fails: hold each pose until the progress count advances; retry with R and
  make direction/pedal poses more distinct. Cancellation never saves partial values.
- Direct scripts fail to import: run from the repository root. The shared bootstrap means
  no `PYTHONPATH` environment variable should be needed.
- Keys appear stuck: press Q/Esc or Ctrl+C, then tap/release the affected key manually.
  Check logs; cleanup always attempts every tracked release.
- Permissions/security software: permit camera access and, only when trusted, simulated
  keyboard input. Corporate browser policies may block automation.
