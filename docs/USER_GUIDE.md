# User Guide

Start with `python gui.py`. On first launch, the application selects the generic WASD
profile and Controller Test mode. Select a camera, confirm its preview, choose a profile,
and optionally run calibration. Closed fist accelerates; open palm brakes; no hand
releases pedals.

Use **Start Controller Test** before **Start Controller (LIVE)**. Live mode sends keys
to the focused application. Q, Escape, Stop Controller, Emergency Stop, window close,
Ctrl+C, camera failure, and application shutdown release tracked keys.

Profiles are keyboard templates. Verify the game's bindings and keyboard-input support.
Calibration is optional; retry any unstable stage or cancel with Q/Escape. Configuration
and first-run state are stored per user, not in packaged source files.

For CLI use:

```powershell
python scripts/check_camera.py --camera-index 0 --width 1280 --height 720
python scripts/calibrate_controller.py --force
python run.py --dry-run --calibration data/calibration/default.yaml
python run.py --live --calibration data/calibration/default.yaml
```
