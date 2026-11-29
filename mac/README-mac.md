# Discord Compressor — macOS

The same app as the Linux version (v1.5.2), as a fully self-contained
Mac app. Videos become WebM + AV1 under 19 MB for Discord, photos
become JPEG at quality 95 (PNGs stay PNG unless you tick the
"Convert PNGs without transparency to JPEG" box).

## Install (on your Mac)

1. Unzip this folder on your Mac.
2. Open Terminal, `cd` into the folder, and run:
   ```
   ./mac/build-mac.sh
   ```
   It needs Homebrew (for ffmpeg, build-time only) and a Python 3.9+.
   It installs `ffmpeg` and `dylibbundler` if they are missing, then
   builds `Discord Compressor.app` and puts it in `/Applications`
   (or `~/Applications` if `/Applications` is not writable).
   If you cloned the repo instead of using the zip, run
   `chmod +x mac/build-mac.sh mac/launcher.sh` first — the
   executable bit doesn't survive a GitHub web upload.
3. Drag it to the Dock if you want it pinned. Double-click to open,
   or drop a video or photo onto the Dock icon and it starts
   compressing right away.

The first build takes a few minutes (it downloads PyQt6 and bundles
ffmpeg). Re-running the script rebuilds the app from scratch — that
is also how you get a newer ffmpeg later.

## What is inside the .app

Everything it needs, so it runs on a Mac with nothing installed:

- a Python venv with PyQt6 + Pillow
- Homebrew's ffmpeg + ffprobe, with all their libraries copied in
  and their paths rewritten to point inside the app
- `discord-compress.py` + `discord_gui.py` (the same v1.5.2 code as
  the Linux build)

Total size is roughly 300 MB. The app never touches Homebrew or the
system Python after it is built.

## Sharing it with friends

Zip `/Applications/Discord Compressor.app` and send the zip. It runs
on any Apple Silicon Mac as-is. (An Intel Mac needs its own build —
just run `build-mac.sh` on that Mac; the script builds for whatever
chip it runs on.)

One catch: the app is not Apple-signed (that needs a paid developer
account), so the first time a friend opens it, macOS will say the
developer cannot be verified. They right-click the app, choose Open,
and click Open in the dialog — after that it opens normally.

## Differences from the Linux version

- **File > Update dependencies** just reports the bundled ffmpeg and
  Pillow versions. A newer ffmpeg comes from re-running
  `build-mac.sh`, which re-bundles the latest Homebrew one.
- Settings are remembered the same way (macOS stores them in
  `~/Library/Preferences`).
- The "Close app after compressing" and "Convert PNGs without
  transparency to JPEG" checkboxes work exactly the same.

## Uninstall

Drag the app to the Trash. Settings live in
`~/Library/Preferences/com.Alex.DiscordCompressor.plist` — delete
that file too if you want a fully clean slate.
