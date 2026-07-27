# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build definition for CLI and GUI-compatible release."""

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

hiddenimports = collect_submodules("mediapipe") + collect_submodules("pynput")
datas = (
    collect_data_files("mediapipe")
    + [("config", "config"), ("plugins", "plugins"), ("docs", "docs")]
)

analysis = Analysis(
    ["gui.py"],
    pathex=[],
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
