# Troubleshooting

- **Camera will not start:** run `scripts/check_camera.py`, try another configured
  backend/source, close software already using the camera, and inspect logs.
- **Black preview:** select another source; camera failures are reported rather than
  treated as valid frames.
- **One hand or flickering:** use even front lighting, a contrasting background, keep
  the whole hand visible, and avoid overlap.
- **Preview seems zoomed:** software preserves the complete negotiated frame and aspect
  ratio but cannot increase optical field of view. Higher resolution does not guarantee
  wider FOV.
- **Low FPS:** reduce processing width or use frame skipping conservatively; do not
  trade away recognition reliability merely for a higher counter.
- **Gestures fail:** verify closed fist/open palm in dry-run, then tune normalized hybrid
  thresholds or use optional calibration.
- **Keys do not affect a game:** focus the game and verify its keyboard bindings/input
  policy. Compatibility is not guaranteed.
- **Emergency:** press Q/Escape or the GUI Emergency Stop button, then close the app.
