#!/bin/bash
# Discord Compressor — macOS .app launcher (Contents/MacOS/Discord Compressor).
# This is the .app's executable. macOS runs it when the app is opened or
# when files are dropped onto the Dock icon — the dropped files arrive
# here as "$@", and the GUI picks them up from its own argv.
#
# Everything the app needs is bundled inside it, so this points the GUI
# and the script at the bundled ffmpeg/ffprobe (via the env vars the
# script reads) and runs the bundled Python venv. Nothing on the host
# Mac is touched: no Homebrew, no system ffmpeg, no system Python.
APP_RES="$(cd "$(dirname "$0")/../Resources" && pwd)"
export DISCORD_COMPRESS_FFMPEG="$APP_RES/bin/ffmpeg"
export DISCORD_COMPRESS_FFPROBE="$APP_RES/bin/ffprobe"
exec "$APP_RES/venv/bin/python" "$APP_RES/gui/discord_gui.py" "$@"
