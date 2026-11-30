#!/bin/bash
# Discord Compressor — macOS self-contained .app builder, v1.5.2.
#
# Run this ON YOUR MAC, from the unzipped project folder:
#     ./mac/build-mac.sh
#
# What it builds: a fully self-contained "Discord Compressor.app" that
# runs on any Mac with nothing installed — no Homebrew, no ffmpeg, no
# Python setup. Everything it needs is bundled inside the .app:
#   - a Python venv with PyQt6 + Pillow
#   - Homebrew's ffmpeg + ffprobe, with all their libraries copied in
#     (dylibbundler) and their paths rewritten to point inside the app
#   - discord-compress.py + discord_gui.py
#
# Why Homebrew ffmpeg instead of a downloaded static build (2026-11-28,
# checked by Nova before writing this): there is no maintained static
# macOS ffmpeg with SVT-AV1 left. Evermeet's Mac build is Intel-only
# and has no libsvtav1 (only libaom, which is far slower), and the
# BtbN/FFmpeg-Builds releases dropped macOS entirely — Linux and
# Windows only now. Homebrew's ffmpeg DOES include libsvtav1 (it is a
# listed dependency of the formula), so the build borrows that binary
# and bundles it. Homebrew is only needed at BUILD time; the finished
# app never touches it again.
#
# The build runs on whatever Mac builds it, so an Apple Silicon Mac
# produces an Apple Silicon app and an Intel Mac produces an Intel app.
# If you share the .app with a friend on the other chip, they need
# their own build — or just run this script on their Mac.
#
# The finished app is roughly 300 MB (ffmpeg + its libraries ~150 MB,
# Python + PyQt6 ~150 MB). Chunky, but normal — about the size of the
# Discord desktop app — and it is a one-time download.
#
# Re-running this script rebuilds the app from scratch, which is also
# how you get a newer ffmpeg: it re-bundles the latest Homebrew one.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
MAC_DIR="$PROJECT_DIR/mac"
APP_NAME="Discord Compressor.app"
APP="$PROJECT_DIR/$APP_NAME"
RES="$APP/Contents/Resources"
BIN="$RES/bin"
# NOTE 2026-11-28: this folder MUST be called "libs", not "lib".
# dylibbundler copies the libraries here but rewrites every load path
# to "@executable_path/../libs/..." no matter what -d says — the first
# build used "lib" and the bundled ffmpeg died at launch with
# "Library not loaded: @executable_path/../libs/libavdevice...dylib
# (no such file)", which the script's own self-containment check caught
# before anything was installed.
LIB="$RES/libs"
VENV="$RES/venv"

die() { echo "ERROR: $*" >&2; exit 1; }

# --- 1. sanity: this only runs on a Mac -----------------------------------
[ "$(uname -s)" = "Darwin" ] || die "this script only runs on macOS — run it on your Mac."
ARCH="$(uname -m)"
echo "building for macOS ($ARCH)..."

# --- 2. Homebrew (build-time only) -----------------------------------------
command -v brew >/dev/null 2>&1 || die "Homebrew is needed to build the app (it supplies ffmpeg). Install it from https://brew.sh, then re-run this script."
echo "Homebrew: $(brew --version | head -1)"

# --- 3. Python --------------------------------------------------------------
# Prefer Homebrew's python (newer); fall back to the Mac's own python3.
# FIXED 2026-11-28: the old code trusted "-x" alone, but alex's Mac has
# an Intel python3 at /usr/local/bin/python3 and no Rosetta, so it died
# with "Bad CPU type in executable". Every candidate is now actually
# RUN before it is trusted, and if none of them runs, Homebrew installs
# a native python instead of giving up.
PY=""
for cand in /opt/homebrew/bin/python3 /usr/local/bin/python3 "$(command -v python3 || true)"; do
    [ -n "$cand" ] && [ -x "$cand" ] || continue
    if "$cand" --version >/dev/null 2>&1; then PY="$cand"; break; fi
    echo "skipping $cand — it will not run on this Mac."
done
if [ -z "$PY" ]; then
    echo "no working python3 found — installing a native one with Homebrew..."
    brew install python
    PY=/opt/homebrew/bin/python3
    "$PY" --version >/dev/null 2>&1 || die "brew python installed but still will not run."
fi
PY_VER="$("$PY" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
echo "python: $PY ($PY_VER)"
"$PY" -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" \
    || die "python 3.9 or newer is needed (PyQt6). 'brew install python' then re-run."

# --- 4. ffmpeg + dylibbundler ----------------------------------------------
echo "installing ffmpeg + dylibbundler (skipped if already installed)..."
brew install ffmpeg dylibbundler
FFMPEG_BREW="$(brew --prefix ffmpeg)/bin/ffmpeg"
FFPROBE_BREW="$(brew --prefix ffmpeg)/bin/ffprobe"
[ -x "$FFMPEG_BREW" ] || die "brew ffmpeg installed but $FFMPEG_BREW is missing."
"$FFMPEG_BREW" -hide_banner -encoders 2>/dev/null | grep -q libsvtav1 \
    || die "this ffmpeg has no libsvtav1 encoder — the app cannot work without it."
echo "ffmpeg has libsvtav1: $($FFMPEG_BREW -hide_banner -version | head -1)"

# --- 5. fresh .app skeleton -------------------------------------------------
echo "assembling $APP_NAME..."
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$RES/gui" "$BIN" "$LIB"
cp "$MAC_DIR/Info.plist" "$APP/Contents/Info.plist"
cp "$MAC_DIR/launcher.sh" "$APP/Contents/MacOS/Discord Compressor"
chmod +x "$APP/Contents/MacOS/Discord Compressor"
cp "$PROJECT_DIR/discord-compress.py" "$RES/discord-compress.py"
cp "$PROJECT_DIR/gui/discord_gui.py" "$RES/gui/discord_gui.py"
cp "$PROJECT_DIR/gui/icon.png" "$RES/icon.png"

# --- 6. Python venv (PyQt6 + Pillow) ----------------------------------------
echo "creating the venv (PyQt6 + Pillow)..."
"$PY" -m venv "$VENV"
"$VENV/bin/python" -m pip install --quiet --upgrade pip
"$VENV/bin/python" -m pip install --quiet PyQt6 Pillow
"$VENV/bin/python" -c "from PyQt6 import QtCore; import PIL; print(f'PyQt6 {QtCore.QT_VERSION_STR} / Pillow {PIL.__version__}')"

# --- 7. bundle ffmpeg + ffprobe and their libraries -------------------------
echo "bundling ffmpeg + ffprobe (with their libraries)..."
cp "$FFMPEG_BREW" "$BIN/ffmpeg"
cp "$FFPROBE_BREW" "$BIN/ffprobe"
chmod +x "$BIN/ffmpeg" "$BIN/ffprobe"
# dylibbundler copies every non-system library the two binaries link
# against into $LIB and rewrites their paths to @executable_path/../libs,
# so they keep working with no Homebrew on the machine.
dylibbundler -od -b -x "$BIN/ffmpeg" -x "$BIN/ffprobe" -d "$LIB"
# Prove the bundled copies are really self-contained: run them with an
# empty environment and no Homebrew on PATH. If they still print a
# version and list libsvtav1, nothing leaks outside the app.
env -i PATH=/usr/bin:/bin "$BIN/ffmpeg" -hide_banner -version >/dev/null \
    || die "bundled ffmpeg does not run on its own — dylibbundler missed something."
env -i PATH=/usr/bin:/bin "$BIN/ffmpeg" -hide_banner -encoders 2>/dev/null | grep -q libsvtav1 \
    || die "bundled ffmpeg lost its libsvtav1 encoder."
env -i PATH=/usr/bin:/bin "$BIN/ffprobe" -hide_banner -version >/dev/null \
    || die "bundled ffprobe does not run on its own."
echo "bundled ffmpeg is self-contained and still has libsvtav1."

# --- 8. app icon -------------------------------------------------------------
# iconutil needs an .iconset; sips (built into macOS) resizes the PNG.
echo "making the .icns icon..."
ICONSET="$(mktemp -d)/Discord Compressor.iconset"
mkdir -p "$ICONSET"
for spec in "16:icon_16x16" "32:icon_16x16@2x" "32:icon_32x32" "64:icon_32x32@2x" \
            "128:icon_128x128" "256:icon_128x128@2x" "256:icon_256x256" \
            "512:icon_256x256@2x" "512:icon_512x512" "1024:icon_512x512@2x"; do
    px="${spec%%:*}"; name="${spec#*:}"
    sips -z "$px" "$px" "$RES/icon.png" --out "$ICONSET/$name.png" >/dev/null
done
iconutil -c icns "$ICONSET" -o "$RES/icon.icns"
rm -rf "$(dirname "$ICONSET")"

# --- 9. install --------------------------------------------------------------
# CI mode (DISCORD_COMPRESSOR_CI=1, GitHub Actions): skip the install —
# the workflow zips the .app straight from the project folder. Without
# this the build would install the app and then delete the staging copy.
if [ "${DISCORD_COMPRESSOR_CI:-}" = "1" ]; then
    SIZE="$(du -sh "$APP" | cut -f1)"
    echo ""
    echo "done! Discord Compressor $SIZE built at:"
    echo "    $APP"
    echo ""
    echo "CI mode: skipping the install — the workflow zips the .app."
    exit 0
fi
# /Applications if we can write there, otherwise ~/Applications.
if [ -w /Applications ]; then
    DEST=/Applications
else
    DEST="$HOME/Applications"
    mkdir -p "$DEST"
fi
rm -rf "$DEST/$APP_NAME"
ditto "$APP" "$DEST/$APP_NAME"
# The copy in the project folder is just the staging area now.
rm -rf "$APP"
SIZE="$(du -sh "$DEST/$APP_NAME" | cut -f1)"
echo ""
echo "done! Discord Compressor $SIZE is installed at:"
echo "    $DEST/$APP_NAME"
echo ""
echo "Drag it to the Dock if you want it pinned. Drop a video or photo"
echo "onto the Dock icon and it starts compressing right away."
echo "To update ffmpeg later, just re-run this script."
echo "To share it: zip $DEST/$APP_NAME and send the zip — the first"
echo "time a friend opens it, macOS will warn that it is unsigned, so"
echo "they right-click it and choose Open."
