# Architecture

The frame pipeline is camera → preprocessing → MediaPipe adapter → structured
landmarks → independent steering/pedal detectors → smoothers/debouncers → command
manager → keyboard adapter. Overlay, recording, and metrics consume state but do not
control it.

`CameraManager`, `HandDetector`, `KeyboardController`, and `VideoRecorder` own external
resources. Pure geometry and detector decisions remain hardware-independent. Gesture
modules cannot import keyboard behavior; this keeps tests safe and dependencies
one-way.

The manager converts a steering command plus a pedal command into one exact desired
key set. Replacing that set releases obsolete keys before pressing new keys, preventing
left/right and accelerate/brake conflicts. Tracking loss beyond the timeout releases
all movement keys.

The application wraps runtime ownership in `try/finally`. Cleanup releases keyboard
state first, then recorder, detector, camera, and OpenCV windows. Q, Esc, a closed
preview, Ctrl+C, expected failures, and unexpected exceptions all reach that block.

The HUD consumes the same `SteeringHands` and `SteeringResult` instances passed to the
command manager. It never recalculates direction. Performance monitoring records rolling
capture, MediaPipe inference, hand processing, steering, rendering, total latency, and
FPS values using a bounded window.

```mermaid
flowchart LR
  Camera --> FullFrame
  FullFrame --> ProcessingCopy --> MediaPipe
  MediaPipe --> Roles[Spatial roles + confidence]
  Roles --> OneEuro[Adaptive palm/wrist filters]
  OneEuro --> Wheel[Wheel geometry + angle filter]
  Wheel --> Curve[Profile response curve]
  Curve --> Commands --> GameProfile --> Keyboard
  FullFrame --> HUD
  Roles --> HUD
  Curve --> HUD
  HUD --> SessionRecorder
```

Sensitivity profiles hot-tune the existing role and steering filters; they do not
instantiate alternate tracking pipelines. Session telemetry is written sequentially,
performance history is bounded, and session statistics use constant-memory streaming
aggregation.
