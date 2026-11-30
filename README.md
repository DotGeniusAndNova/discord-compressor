> ## ⚠️ VIBE-CODED — USE AT YOUR OWN RISK ⚠️
>
> This whole app was vibe-coded with an AI — the author doesn't write code. It works on his machines and it's tested there, but it comes with NO warranty of any kind. It shells out to ffmpeg, writes files into your Downloads folder, and (on Windows) adds a right-click menu entry. Read the code before you run it if that worries you — it's all here.

# discord-compress — v1.5.2

Fit any video or photo under Discord's 20 MB free limit, locally.
Videos: AV1 in WebM. Photos: JPEG (PNG stays PNG). No upload, no account.
Inspired by [halfsize](https://github.com/YKLovePython/halfsize).

## Get the app

- **Linux (Fedora):** the PyQt6 GUI in `gui/` — see `gui/README.md`.
  Needs `ffmpeg` (RPM Fusion, for libsvtav1) and `python3-pillow`.
- **macOS:** a fully self-contained `Discord Compressor.app` — see
  `mac/README-mac.md`. Unzip the Mac project and run
  `./mac/build-mac.sh`; it bundles Homebrew's ffmpeg into the app.
- **Windows:** download the zip from the
  [Releases page](https://github.com/DotGeniusAndNova/discord-compressor/releases),
  unzip, and run `Discord Compressor.exe`. No Python or ffmpeg install
  needed — ffmpeg.exe is bundled inside. Built by GitHub Actions on
  every push (see `.github/workflows/build-windows.yml`); a version tag
  (`v*`) attaches the zip to a Release. Unsigned, so Windows SmartScreen
  will ask once on first run.

## Photos (v1.5.0)

- **JPEG/WebP/BMP/TIFF in → JPEG out**, quality 95 first, full resolution
  kept. Only if it is somehow still over target does it step the quality
  down (95 → 90 → 85 → 80 → 75 → 70 → 60 → 50), and only if even that
  fails does it downscale. An 8K photo at quality 95 is about 9–10 MB,
  so this almost never happens.
- **PNG in → PNG out**, lossless, transparency kept exactly, optimized.
  A huge detailed PNG can still be over 20 MB (a noisy 8K test PNG was
  48 MB), so if it is over, it downscales until it fits (90% → 80% →
  70% …). PNGs are the only ones that downscale.
- **All metadata stripped**: EXIF, exposure data, GPS, camera model.
  EXIF orientation is applied *before* stripping, so a sideways phone
  photo cannot come out sideways. A photo with transparency that becomes
  a JPEG is flattened onto white, because JPEG has no alpha.
- **No camera RAW files** (.CR2/.NEF/.ARW/.DNG) — ffmpeg cannot read
  them. Photos need Pillow (`sudo dnf install python3-pillow`); videos
  do not.
- **v1.5.1 fix:** Pillow refuses images over ~179 megapixels ("decompression
  bomb") — the 21,600 × 10,800 Blue Marble is 233 megapixels, so it
  failed. The check is off in this app now: it only opens files you
  picked yourself, so there is nothing to attack.
- **v1.5.2 `--png-to-jpg`:** a PNG with no transparency becomes a JPEG
  instead (far smaller for photos/screenshots — a noisy 8K PNG went
  from 48 MB to a 15 MB JPEG at full 7680×4320, where the PNG path had
  to downscale to 5376×3024). A PNG with transparency always stays PNG.
- **Folders work**: pass a folder and it compresses every video and
  photo inside it, recursively. Output is `discord-<name>.jpg` / `.png`
  next to the input.

## Videos

How it works

1. **Probe** with ffprobe: duration, resolution, fps, audio.
   ffprobe is optional — without it, the script parses `ffmpeg -i`
   instead (same result). The Windows bundle ships ffmpeg.exe only,
   because each static Windows ffmpeg binary is ~170 MB and ffprobe
   would double that part of the download for no new capability.
2. **Budget:** total bitrate = target bytes × 8 ÷ duration, minus audio, minus 2% overhead.
   If that budget is under the 80 kbps floor (a 1-hour video at 19 MB is
   only ~41 kbps), it starts at the true budget bitrate and warns you —
   it does NOT force it up to 80 and give up, which was the v1.3 bug:
   a 1-hour timer video came out 23.3 MB and was saved anyway, with no
   step-down, because the old code broke the loop after one attempt.
   Now it steps down and lowers the bitrate like any other overshoot,
   and exits non-zero if it still cannot fit, so the GUI says so instead
   of calling it Done.
3. **Start at a capped resolution (v1.3):** `--start-at` caps the first try,
   1080 by default, up to 1440, or `source` for as high as it goes.
   It is a cap, not a forced size — a 720p source with `--start-at 1080`
   still starts at 720p (never upscales), a 4K source starts at 1920x1080,
   width always scaled from the source aspect ratio, so no stretching.
   A 1-hour video should not start at 1440 — set `--start-at 720` instead.
   The old bits-per-pixel pick (1080 → 720 → 540 → 480 → 360 → 240,
   AV1 floor 0.010 bpp) is still the fallback — use `--bpp-first` to
   start there instead. Keeping 1080p at 300 kbps will look softer
   than 720p at 300 kbps (same bits, more pixels), but the file size
   is the same, so if you prefer the resolution, keep it.
   It also strips everything that is not video + first audio:
   extra audio tracks, subtitles, chapters, cover art, and all
   metadata (`-map 0:v:0 -map 0:a:0 -map_metadata -1`).
4. **Encode once:** single-pass ABR with `libsvtav1`, WebM + AV1 + Opus.
   SVT-AV1's VBR + lookahead is designed for this, and ffmpeg 2-pass is
   broken on many distro builds (SVT 1.7 writes a 0-byte stats file).
   `--two-pass` tries the classic route and falls back automatically.
5. **Check** the result actually fits. If it came out over target,
   step down one resolution rung (2160 → 1440 → 1080 → 720 → 540 → 480 → 360 → 240) *and*
   lower the bitrate, and try again — up to 3 more times.
   Honest note: in ABR mode size is set by bitrate, not resolution,
   so dropping resolution alone wouldn't shrink the file. The loop
   lowers the bitrate to hit the size, and drops a rung at the same
   time, so the fewer bits go to fewer pixels instead of starving
   the big resolution.
6. **Real progress + early abort (v1.4):** ffmpeg runs with
   `-progress <tempfile>`, so the script prints
   `__COMPRESS_PROGRESS__ <pct> <so_far_bytes> <projected_bytes>` lines
   that a GUI can draw as a real bar (status "Compressing… N% —
   projected X MB"). At a few points in the encode (duration-scaled:
   under 30 min → 30%; 30–60 min → 20% then 30%; 60 min and over → 10%,
   20%, 30%) it checks the projected final size against the target and
   aborts the attempt early instead of encoding the whole video first —
   e.g. 10% done with 15% of the limit already used projects to 150%,
   so it aborts and steps down. `--no-early-abort` turns this off.
   Caveat: the output file stays 0 bytes until the encode finishes
   (ffmpeg/WebM buffering), and ffmpeg's `total_size` stays at the
   ~493-byte header until SVT-AV1's first 161-frame GOP (~5 s at 30 fps)
   lands — so the projection only becomes reliable after that first
   GOP, and checks before it are skipped. Early abort is meaningless
   for short clips (the whole encode takes seconds anyway) and is
   exactly for long videos, which is where it matters.

## alex's defaults (2026-11-26, tested)

- Target **19 MB** for Discord (safe under the 20 MB cap)
- **720p30**, AV1 300 kbps video + 64 kbps Opus for a ~7 min clip
- **Saturation 0.7** (`hue=s=0.7`) — keeps colour, flattens chroma a bit
- **Preset 8** — ~2–3× faster than preset 6 for ~1.5–2 VMAF less.
  Preset 10 is ~5× faster, preset 6 is best quality.
- Denoise on (`hqdn3d`), fps capped at 30

Test result: a 298 MB video became 1.1 MB and looked good at 0.7 saturation.

## Install (Fedora)

```bash
sudo dnf install ffmpeg python3-pillow   # ffmpeg is from RPM Fusion, for libsvtav1
python3 --version         # 3.9+
chmod +x discord-compress.py
```

No other Python packages needed; Pillow is only needed for photos.

## Use

```bash
# the normal one
python3 discord-compress.py clip.mp4 --for discord

# just show the plan, don't encode
python3 discord-compress.py clip.mp4 --to 2mb --dry-run

# fastest (preset 10)
python3 discord-compress.py clip.mp4 --preset 10

# start at up to 1440p, or at 720p for a long video
python3 discord-compress.py clip.mp4 --start-at 1440
python3 discord-compress.py clip.mp4 --start-at 720
python3 discord-compress.py clip.mp4 --start-at source

# try classic 2-pass (falls back to 1-pass if your SVT build is broken)
python3 discord-compress.py clip.mp4 --two-pass

# full colour, keep 60 fps
python3 discord-compress.py clip.mp4 --saturation 1.0 --fps 60

# several files at once — videos, photos, or a folder of them
python3 discord-compress.py a.mp4 b.mp4 --for discord
python3 discord-compress.py photo.jpg
python3 discord-compress.py ~/Pictures/trip/
```

Output is `clip.19mb.webm` next to the input for videos, and
`discord-<name>.jpg` (or `.png` for PNGs) for photos. WebM AV1 plays
inline on Discord — alex tested it.

## Flags

```
--to 19mb / 10mb / 500k     target size (default 19mb)
--for discord|nitro-basic|nitro
--start-at source|2160|1440|1080|720|540|480|360|240   starting cap (default 1080)
--preset 6|8|10             SVT-AV1 preset (default 8)
--two-pass                  try classic 2-pass, falls back to 1-pass
--no-early-abort            don't abort an attempt that projects over target
--saturation 0.0-1.0        default 0.7
--fps 30|60|0               cap fps (default 30, 0 = keep original)
--bpp 0.010                 resolution-ladder floor
--no-downscale              keep source resolution, will look softer
--no-denoise / --no-audio
--output / -o FILE
--dry-run
```

## What if it's still too big?

If even 80 kbps video would be over target, the script tells you the
smallest size that duration can hold. The honest fixes, in order:
trim the clip, drop the audio, or raise `--to`.

## macOS

There is a Mac build of the same app (v1.5.2): a fully self-contained
`Discord Compressor.app` — no Homebrew, no ffmpeg install needed to
run it. See `mac/README-mac.md`. On your Mac, unzip the Mac project
and run `./mac/build-mac.sh`; it bundles Homebrew's ffmpeg (which has
libsvtav1) into the app with dylibbundler.

## Windows

Same app, same features (drag files onto the pinned taskbar icon,
folders, photos, the lot) — the only difference is the packaging:
PyInstaller packs Python + PyQt6 + Pillow + ffmpeg.exe into one
folder (`discord-compressor.spec`; two exes share the folder, the
windowed GUI and the console script it runs per job). The build runs
on GitHub Actions (`windows-latest`), so no Windows PC is needed to
make it. The workflow downloads the BtbN static ffmpeg build, checks
it has libsvtav1, builds, and zips the folder.
