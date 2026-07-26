# AI Hand Gesture Racing Controller

A modular Windows computer-vision controller that converts webcam hand motion into
keyboard controls for an existing browser racing game. The primary profile targets
**Racing Limits on CrazyGames**. This project does **not** recreate, clone, bundle, or
modify Racing Limits.

## Version 2 vision engine

Version 2 negotiates an uncropped full camera frame, runs MediaPipe 0.10.21 on an
optional aspect-preserving processing copy, assigns stable spatial steering roles,
persists brief hand loss, smooths palm centers and circular angles, rejects implausible
jumps, and uses hysteresis for direction changes. Part 2 adds staged webcam calibration,
a role-aware steering-wheel HUD, and rolling capture/inference/processing/render timing.

> Safety first: dry-run is the default. Real keyboard automation starts only with
> `--live`. Keep the preview visible and press **Q** or **Esc** to stop.

## Features

- OpenCV capture and MediaPipe Hands detection
- Full-frame backend/resolution negotiation with uncropped, aspect-safe preview scaling
- Two-hand virtual-wheel steering with calibration, inversion, dead zone, and smoothing
- Configurable two-hand vertical gestures: both hands high accelerate; both low brake
- Frame-based command debounce and tracking-loss release timeout
- Exact keyboard state management with no duplicate presses and unconditional cleanup
- Dry-run preview, landmarks, angle, commands, keys, FPS, latency, screenshots, recording
- YAML profiles/configuration, calibration persistence, rotating logs, tests, and CI

```mermaid
flowchart LR
  W[Webcam] --> C[Camera / frame processing] --> H[MediaPipe Hands]
  H --> G[Steering + pedal gestures] --> S[Smoothing / stabilization]
  S --> M[Command manager] --> K[pynput keyboard] --> R[Focused browser game]
  H --> O[OpenCV overlay]
  S --> O
```

The dependency boundary is deliberate: gesture code emits abstract commands; only
`src/controller/` can emit keyboard events.

## Requirements and Windows installation

Use 64-bit Python 3.11, a webcam, Windows 10/11, and a browser. The legacy MediaPipe
Solutions integration is pinned to `mediapipe==0.10.21`.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python scripts/check_dependencies.py
python scripts/check_camera.py
```

If activation is blocked, run `Set-ExecutionPolicy -Scope Process RemoteSigned`, then
activate again. The setting applies only to that PowerShell process.

## Calibrate and run

The calibrator shows the webcam and guides camera validation, neutral, left, right,
accelerator, brake, and review stages. Hold each pose steadily, press Space to collect,
R to retry the current stage, Q/Esc to cancel, and S to save at review.

```powershell
python scripts/calibrate_controller.py --force
python run.py --dry-run --calibration data/calibration/default.yaml
```

If the webcam cannot open, the script offers an explicit manual fallback. It never
silently saves default values. Use `--manual` to request that mode directly.

Open Racing Limits in CrazyGames, manually verify its keyboard controls, click the game
so its browser window has focus, then explicitly enable keyboard output:

```powershell
python run.py --live --calibration data/calibration/default.yaml
```

Other examples:

```powershell
python run.py --help
python run.py --camera-index 1 --dry-run
python run.py --record --dry-run
python run.py --no-preview --dry-run
python run.py --config config/default_config.yaml --profile config/racing_limits.yaml
```

`--no-preview` must be stopped with Ctrl+C. Preview mode also supports **P** for a
screenshot. Recording is optional and a writer failure disables recording without
disabling control.

## Controls and configuration

The proposed defaults are Up=accelerate, Down=brake/reverse, Left/Right=steering.
Actual controls are owned by the browser game and must be manually verified. To use
WASD, edit `config/racing_limits.yaml`:

```yaml
key_mapping:
  accelerate: w
  brake: s
  left: a
  right: d
```

The primary gesture mode uses smoothed palm centers as wheel grips. Tilting their
connecting line steers. Both grips above `accelerate_y` accelerate; both below
`brake_y` brake. One-hand steering is disabled by default because it can produce unsafe
direction changes. Tune all thresholds, camera properties, smoothing, visualization,
recording, and tracking timeout in `config/default_config.yaml`.

## Quality checks

```powershell
pip install -r requirements-dev.txt
pytest --cov=src --cov-report=term-missing
ruff check .
black --check .
mypy src
```

Tests use synthetic landmarks and mocked keyboard objects: they need no webcam and
emit no real keys.

## Layout

`src/camera` captures frames; `src/hand_tracking` wraps MediaPipe; `src/gesture`
produces abstract decisions; `src/smoothing` stabilizes them; `src/controller` alone
owns keyboard effects; calibration, profiles, visualization, performance, recording,
and utilities are separate packages. See [architecture](docs/architecture.md).

## Troubleshooting and limitations

See [installation](docs/installation.md), [controls](docs/controls.md),
[calibration](docs/calibration.md), and [troubleshooting](docs/troubleshooting.md).
Lighting, occlusion, webcam mirroring, and browser focus affect results. Gestures are
threshold-based, not perfectly accurate. Webcam operation and real Racing Limits
gameplay require manual hardware testing; neither is claimed by automated tests.
Software cannot widen a camera's optical field of view. The controller avoids accidental
crop and aspect distortion and reports requested, negotiated, and actual modes, but
1280x720 does not automatically provide wider FOV. Laptop cameras may still require
sitting farther away; an external wide-angle webcam or phone-camera solution can provide
a physically wider view. Bright, even front lighting, a simple contrasting background,
and keeping both palms fully inside the frame materially improve MediaPipe tracking.

Common diagnostics:

- Only one hand: improve lighting, separate overlapping hands, lower processing load,
  and verify both palms are fully visible.
- Flickering: avoid fast motion/occlusion and tune persistence or confidence settings.
- Apparently zoomed camera: compare requested and actual resolution in the camera test;
  the preview never crops, so remaining narrowness is physical/driver FOV.
- Low FPS: reduce `processing_width`, disable recording, or lower capture resolution.
- Calibration failure: keep poses stable and make left/right and pedal poses farther apart.
- MediaPipe Solutions unavailable: recreate the Python 3.11 environment and reinstall
  `requirements.txt`.
- Direct-script import errors: run from the project root; the shared script bootstrap
  removes the need to set `PYTHONPATH`.

If keys ever appear stuck, focus the terminal and press Ctrl+C, then manually tap and
release the affected key. Every normal, Q/Esc, Ctrl+C, tracking-loss, and exception
shutdown path invokes release-all.

Future enhancements are listed separately in [future scope](docs/future_scope.md).
Licensed under the [MIT License](LICENSE).
