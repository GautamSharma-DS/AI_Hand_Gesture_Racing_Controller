# Developer Guide

Use Python 3.11 and install `requirements.txt` plus `requirements-dev.txt`. The pipeline
is camera → one MediaPipe inference → hand roles/features → hybrid gesture and steering
decisions → central command manager → dry-run or pynput keyboard backend. OpenCV renders
the same decision state; it does not recalculate controls.

Core invariants are dry-run by default, no simultaneous pedal conflict, release before
press on transitions, bounded frame processing, no telemetry, and unconditional cleanup.
Game additions are declarative `plugins/<id>/game.yaml` manifests. Editable user profiles
are validated and stored outside bundled resources.

Run:

```powershell
python -m pytest
python -m ruff check .
python -m black --check .
python -m mypy src
python -m compileall -q src scripts tests gui.py run.py
python -m PyInstaller --clean --noconfirm packaging/controller.spec
```
