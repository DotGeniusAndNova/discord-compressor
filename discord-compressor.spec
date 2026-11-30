# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for the Windows build (and for a Linux one-dir test
# build). Two executables share one folder: the windowed GUI and the
# console script it runs per job. ffmpeg.exe is NOT built here — the
# GitHub Actions workflow downloads the BtbN static build and drops
# ffmpeg.exe next to this spec before running PyInstaller. ffprobe is
# deliberately not bundled: the script probes with `ffmpeg -i` when
# ffprobe is missing, and each static Windows ffmpeg binary is ~170 MB,
# so bundling both would double that part of the download.
import os
import sys

IS_WINDOWS = sys.platform == "win32"
FFMPEG_BIN = "ffmpeg.exe" if IS_WINDOWS else "ffmpeg"

block_cipher = None

# ffmpeg next to the spec (put there by the workflow) goes into the
# bundle. PyInstaller 6 puts collected binaries under _internal/
# (not the bundle root) — the GUI's _bundled_ffmpeg() checks both
# places, so it finds it there. Absent on a plain local run — then the
# app falls back to a system ffmpeg, same as the Linux install.
ffmpeg_binaries = []
if os.path.isfile(FFMPEG_BIN):
    ffmpeg_binaries = [(FFMPEG_BIN, ".")]

# PyInstaller needs a .ico for the exe icon on Windows; the workflow
# makes gui/icon.ico from gui/icon.png with Pillow before building.
ICON = "gui/icon.ico" if os.path.isfile("gui/icon.ico") else None

# icon.png rides along as data so the frozen GUI can set its window
# icon (taskbar icon + pinning need it — see _bundled_icon()).
icon_datas = []
if os.path.isfile("gui/icon.png"):
    icon_datas = [("gui/icon.png", "gui")]

gui_a = Analysis(
    ["gui/discord_gui.py"],
    pathex=[],
    binaries=ffmpeg_binaries,
    datas=icon_datas,
    hiddenimports=["PIL", "PIL.Image", "PIL.ImageOps", "PIL.ExifTags"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
gui_pyz = PYZ(gui_a.pure, gui_a.zipped_data, cipher=block_cipher)

script_a = Analysis(
    ["discord-compress.py"],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=["PIL", "PIL.Image", "PIL.ImageOps", "PIL.ExifTags"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
script_pyz = PYZ(script_a.pure, script_a.zipped_data, cipher=block_cipher)

gui_exe = EXE(
    gui_pyz,
    gui_a.scripts,
    [],
    exclude_binaries=True,
    name="Discord Compressor",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=ICON,
)

script_exe = EXE(
    script_pyz,
    script_a.scripts,
    [],
    exclude_binaries=True,
    name="discord-compress",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

coll = COLLECT(
    gui_exe,
    script_exe,
    gui_a.binaries,
    gui_a.datas,
    script_a.binaries,
    script_a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Discord Compressor",
)
