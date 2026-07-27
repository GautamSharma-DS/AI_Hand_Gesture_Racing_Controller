# Architecture

```text
CameraManager / MultiCameraManager
            |
       FrameProcessor
            |
 MediaPipe HandDetector (once per frame)
            |
 LandmarkExtractor + HandRoleTracker
       |                     |
 SteeringDetector      HybridGesturePolicy
       +----------+----------+
                  |
            CommandManager
                  |
     KeyboardController (dry-run/pynput)
```

The synchronous vision path is bounded and drops the concept of queued stale frames.
The PySide6 controller runs this path on a worker thread to keep Qt responsive. Abstract
commands isolate computer vision and game plugins from keyboard effects. Recording,
replay, visualization, performance, diagnostics, calibration, and ML tools consume the
same core models rather than duplicating inference.

Configuration is YAML; user state and editable profiles are stored under the operating
system's per-user application directory. `resource_path` resolves repository resources
in development and `_MEIPASS` resources in PyInstaller builds.
