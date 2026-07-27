# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build definition for CLI and GUI-compatible release."""

from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

project_root = Path(SPECPATH).parent
hiddenimports = (
    collect_submodules("mediapipe")
    + collect_submodules("pynput")
    + ["src.gui.dashboard", "src.gui.preview"]
)
datas = (
    collect_data_files("mediapipe")
    + [
        (str(project_root / "config"), "config"),
        (str(project_root / "plugins"), "plugins"),
        (str(project_root / "docs"), "docs"),
        (str(project_root / "models" / "trained"), "models/trained"),
    ]
)

analysis = Analysis(
    [str(project_root / "gui.py")],
    pathex=[str(project_root)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    [],
    name="AIHandGestureRacingController",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
)
