#!/usr/bin/env python3
"""
discord-compress.py -- fit a video under Discord's 20 MB limit, locally with FFmpeg.

Inspired by halfsize (https://github.com/YKLovePython/halfsize):
  1. Probe the file (duration, resolution, fps, audio)
  2. Budget: total bitrate = target bytes * 8 / duration, minus audio, minus 2% overhead
  3. Pick a starting resolution. v1.3, alex's ask 2026-11-28: a
     --start-at cap, 1080 by default, up to 1440, or "source" for as
     high as it goes. The cap is a cap, not a forced size: a 720p
     source with --start-at 1080 still starts at 720p (never upscale),
     a 4K source with --start-at 1080 starts at 1920x1080, width always
     scaled from the source aspect ratio, so no stretching.
     v1.2's source-first try is still underneath: try that starting
     resolution first, keep it if it fits. Only if that encode comes
     out over target does it step down.
     The old bits-per-pixel pick is still there as the fallback
     (--bpp-first), and as the sensible rung to land on after a
     big overshoot. Keeping 1080p at 300 kbps will look softer than
     720p at 300 kbps (same bits, more pixels), but the file size
     is the same, so if you prefer the resolution, keep it.
     Also strips everything that is not video+audio: extra audio
     tracks, subtitles, chapters, cover art, and all metadata
     (-map 0:v:0 -map 0:a:0 -map_metadata -1), so those bytes go
     to the picture instead.
  4. Encode once (single-pass ABR with libsvtav1), WebM + AV1 + Opus.
  4. Encode once (single-pass ABR with libsvtav1), WebM + AV1 + Opus.
     NOTE 2026-11-27, tested: ffmpeg's libsvtav1 2-pass is broken on
     many distro builds (SVT-AV1 1.7.0 here writes a 0-byte stats file,
     pass 2 then fails with "Invalid stats file size"). SVT-AV1's
     single-pass VBR with lookahead is what it is designed for, so
     that is the default. --two-pass tries the classic 2-pass and
     falls back to single-pass if it hits that error.
  5. Check the result actually fits. If it came out over target,
     step down one resolution rung AND lower the bitrate, and try
     again, up to 3 more times (2160 -> 1440 -> 1080 -> 720 -> 540 -> 480 ->
     360 -> 240). v1.1, alex's ask
     2026-11-28: "step down the resolution when it realizes it goes
     over 20MB".
     v1.4, alex's ask 2026-11-28: do not even wait for the whole encode
     to find that out. While encoding, ffmpeg's -progress file gives
     out_time_ms, so the script watches the output file grow, projects
     the final size (bytes so far / fraction done), and aborts the
     attempt at a checkpoint if the projection cannot fit. Checks are
     duration-scaled, with the benefit of the doubt early: under 30 min
     one check at 30% / 110% of target, 30-60 min at 20% / 125% then
     30% / 110%, an hour or more at 10% / 140%, 20% / 125%, 30% / 110%.
     Example alex gave: 10% done, 15% of the limit used -> 150%
     projected, abort. It also prints __COMPRESS_PROGRESS__ lines, so
     the GUI can draw a real progress bar instead of spinning.
     Honest note: in ABR mode size is set by bitrate, not resolution,
     so dropping resolution alone would not shrink the file. The loop
     lowers the bitrate to hit the size, and drops a rung at the same
     time, so the encoder spends those fewer bits on fewer pixels
     instead of starving the big resolution.

Differences from halfsize, tuned for alex (2026-11-26):
  - AV1 in WebM instead of H.264 in MP4. alex tested WebM AV1 and it plays
    inline on Discord for him, and AV1 is ~55% smaller than H.264 at the
    same quality, ~20% smaller than HEVC.
  - Saturation 0.7 by default (hue=s=0.7). 1.0 is normal colour, 0.0 is
    monochrome. 0.7 keeps colour but flattens the chroma planes a bit, so
    the encoder wastes fewer bits on colour. alex tested 0.7 on a
    298 MB -> 1.1 MB clip and loved how it looked.
  - FPS capped at 30 by default. 60 fps costs ~1.6x the bitrate of 30 fps
    at the same quality. Use --fps 60 if you really need 60.
  - Denoise on by default (hqdn3d). Grain/noise is pure bitrate poison
    at low bitrates.
  - Preset 8 by default. Preset 6 is the quality default, preset 8 is
    ~2-3x faster for ~1.5-2 VMAF less, preset 10 is ~5x faster for
    ~3-4 VMAF less. At 300 kbps for Discord that loss is barely visible.
  - AV1 bits-per-pixel floor 0.010, tuned from alex's test:
    720p30 at 300 kbps video = 300000 / (1280*720*30) = 0.0109 bpp,
    soft but watchable (VMAF ~80). halfsize uses 0.072 for H.264 and
    0.045 for H.265; AV1 needs far less per pixel.

No upload, no account, no dependencies beyond Python 3 + ffmpeg/ffprobe
with libsvtav1 and libopus (Fedora: sudo dnf install ffmpeg, from RPM Fusion;
macOS: run mac/build-mac.sh, which bundles Homebrew ffmpeg into a self-contained .app).

v1.5.0, alex's ask 2026-11-28: images too. Give it a photo and it strips
all metadata (EXIF, exposure data, GPS, camera model) and saves it back
at full resolution, under the same target:
  - JPEG/WebP/BMP/TIFF in -> JPEG out, quality 95 first, stepping down
    (95 -> 90 -> 85 -> 80 -> 75 -> 70 -> 60 -> 50) only if it is somehow
    still over target. No downscaling unless even quality 50 is over.
  - PNG in -> PNG out, lossless, transparency kept exactly, optimized.
    A huge detailed PNG can still be over 20 MB (a noisy 8K test PNG
    was 38 MB), so if it is over, it downscales until it fits —
    alex's call, 2026-11-28. PNGs are the only ones that downscale.
    v1.5.2, --png-to-jpg: a PNG with NO transparency becomes a JPEG
    instead (far smaller for photos/screenshots); a PNG with alpha
    always stays PNG, since JPEG cannot keep transparency.
  - EXIF orientation is applied BEFORE the metadata is stripped, so a
    phone photo taken sideways does not come out sideways.
  - A photo with transparency that becomes a JPEG (i.e. a non-PNG with
    an alpha channel) is flattened onto white, because JPEG has no alpha.
  - No camera RAW files (.CR2/.NEF/.ARW/.DNG): ffmpeg cannot read them,
    and alex said no need. Images need Pillow (Fedora: sudo dnf install
    python3-pillow); videos do not.
  - Folders work too: pass a folder and it compresses every video and
    photo inside it, recursively. Output is discord-<name>.jpg/.png next
    to the input, or --output for a single file.

Usage:
  python3 discord-compress.py clip.mp4
  python3 discord-compress.py clip.mp4 --for discord        # 19 MB, the default
  python3 discord-compress.py clip.mp4 --to 10mb
  python3 discord-compress.py clip.mp4 --to 2mb --dry-run    # just show the plan
  python3 discord-compress.py clip.mp4 --preset 10  # fastest preset
  python3 discord-compress.py clip.mp4 --start-at 1440  # start at up to 1440p
  python3 discord-compress.py clip.mp4 --start-at 720   # long video, skip the high tries
  python3 discord-compress.py clip.mp4 --start-at source  # as high as the source goes
  python3 discord-compress.py clip.mp4 --two-pass  # try classic 2-pass, falls back if broken
  python3 discord-compress.py clip.mp4 --saturation 1.0 --fps 60
  python3 discord-compress.py a.mp4 b.mp4 --for discord
  python3 discord-compress.py photo.jpg                     # image: discord-photo.jpg
  python3 discord-compress.py ~/Pictures/trip/             # a folder: every photo + video in it
"""

import argparse
import json
import math
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

# --- defaults, alex's tested sweet spot -----------------------------------
VERSION = "1.5.2"

# Which ffmpeg/ffprobe to run. Normally the ones on PATH. The macOS
# .app bundle (build-mac.sh) sets these env vars to the ffmpeg/ffprobe
# it bundled inside the app, so the app works on a Mac with no Homebrew
# and no ffmpeg installed. Same trick the GUI launcher uses.
FFMPEG = os.environ.get("DISCORD_COMPRESS_FFMPEG") or "ffmpeg"
FFPROBE = os.environ.get("DISCORD_COMPRESS_FFPROBE") or "ffprobe"
MAX_ATTEMPTS = 4                # initial encode + up to 3 step-down retries
DEFAULT_TARGET_BYTES = 19_000_000   # 19 MB decimal, safe under Discord's 20 MB cap
DEFAULT_START_AT = "1080"       # v1.3: starting-resolution cap, alex's ask 2026-11-28.
                                # "1080" by default, "source" for as high as it goes,
                                # up to 1440. A 1-hour video should not start at 1440.
DEFAULT_AUDIO_KBPS = 64             # Opus
LOW_AUDIO_KBPS = 32
MIN_VIDEO_KBPS = 80                 # below this, halfsize says nothing looks like video
OVERHEAD_FRAC = 0.02                # container overhead
DEFAULT_BPP = 0.010                 # AV1 bits-per-pixel floor (see header)
DEFAULT_PRESET = 8
DEFAULT_SATURATION = 0.7
DEFAULT_FPS_CAP = 30

# resolution ladder, by height. Width is scaled to keep aspect ratio.
# 2160 is in here now so a 4K source can be kept on the first try (v1.2),
# 1440 added in v1.3 for the --start-at cap.
LADDER_HEIGHTS = [2160, 1440, 1080, 720, 540, 480, 360, 240]
START_AT_CHOICES = ["source", "2160", "1440", "1080", "720", "540", "480", "360", "240"]

PRESETS = {
    "discord": 19_000_000,
    "nitro-basic": 48_000_000,
    "nitro": 500_000_000,
}

# --- images, v1.5.0 ---------------------------------------------------------
# JPEG quality ladder, highest first: as close to the original as JPEG
# gets. Only stepped down when a photo is somehow over target.
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
VIDEO_EXTS = {".mp4", ".mkv", ".mov", ".webm", ".avi", ".m4v", ".wmv",
              ".flv", ".ts", ".m2ts"}
JPEG_QUALITIES = [95, 90, 85, 80, 75, 70, 60, 50]
PNG_DOWNSCALES = [0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.25, 0.2]


def is_image(path):
    return os.path.splitext(path)[1].lower() in IMAGE_EXTS


def is_media(path):
    return os.path.splitext(path)[1].lower() in IMAGE_EXTS | VIDEO_EXTS


def _load_pil():
    """Pillow, imported lazily so video-only use never needs it."""
    try:
        from PIL import Image, ImageOps
        # BUGFIX v1.5.1 (alex, 2026-11-28): Pillow refuses to open any
        # image over ~179 megapixels, calling it a possible
        # "decompression bomb" — a real attack on web services that
        # accept uploads, where a tiny file expands into gigapixels and
        # eats all the RAM. This app only ever opens files alex picked
        # himself, on his own machine, so the check is turned off here.
        # A 21,600 x 10,800 Blue Marble is 233 megapixels and must open.
        Image.MAX_IMAGE_PIXELS = None
        return Image, ImageOps
    except ImportError:
        return None, None


def parse_size(text):
    """Parse '19mb', '10mib', '500k', '2gb', or plain bytes. Decimal like halfsize."""
    t = text.strip().lower()
    mult = 1
    for suffix, m in [("gib", 1024 ** 3), ("gb", 1000 ** 3),
                      ("mib", 1024 ** 2), ("mb", 1000 ** 2),
                      ("kib", 1024), ("kb", 1000), ("k", 1000),
                      ("b", 1)]:
        if t.endswith(suffix):
            mult = m
            t = t[: -len(suffix)]
            break
    try:
        return int(float(t) * mult)
    except ValueError:
        raise argparse.ArgumentTypeError(f"cannot parse size: {text!r}")


def fmt_size(n):
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f} MB"
    if n >= 1_000:
        return f"{n / 1_000:.1f} kB"
    return f"{n} B"


def fmt_time(s):
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d}"


def run(cmd, check=True):
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def _probe_with_ffmpeg(path):
    """Fallback probe using `ffmpeg -i` when ffprobe is missing.

    The Windows bundle ships ffmpeg.exe only: each static Windows
    ffmpeg binary is ~170 MB, so bundling ffprobe.exe as well would
    double that part of the download for no new capability — ffmpeg
    -i prints the same facts (duration, resolution, fps, audio) to
    stderr. Same result, slightly slower. Used automatically when
    ffprobe is not on PATH and no DISCORD_COMPRESS_FFPROBE is set.
    """
    import re as _re
    p = subprocess.run([FFMPEG, "-i", path], capture_output=True,
                       text=True, check=False)
    text = p.stderr or ""
    m = _re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", text)
    if not m:
        raise SystemExit(f"could not probe {path} (ffmpeg -i gave no Duration)")
    duration = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    v = _re.search(r"Stream #\d+:\d+[^:]*: Video:[^\n]*?,\s*(\d+)x(\d+)"
                   r"(?:\s*\[|,)[^\n]*?(?:,\s*([\d.]+)\s*fps)?", text)
    if not v:
        raise SystemExit(f"no video stream found in {path}")
    width, height = int(v.group(1)), int(v.group(2))
    fps = float(v.group(3)) if v.group(3) else 30.0
    # rotation: "rotate : 90" metadata, or "rotation of -90.00 degrees"
    rotate = 0
    rm = (_re.search(r"rotate\s*:\s*(\d+)", text)
          or _re.search(r"rotation of\s*(-?[\d.]+)", text))
    if rm:
        try:
            rotate = int(float(rm.group(1))) % 360
        except ValueError:
            rotate = 0
    if rotate in (90, 270):
        width, height = height, width
    has_audio = bool(_re.search(r"Stream #\d+:\d+[^:]*: Audio:", text))
    return {"duration": duration, "width": width, "height": height,
            "fps": fps, "has_audio": has_audio,
            "size": os.path.getsize(path)}


def probe(path):
    """Return dict with duration, width, height, fps, has_audio."""
    if shutil.which(FFPROBE) is None:
        return _probe_with_ffmpeg(path)
    try:
        cmd = [FFPROBE, "-v", "error", "-select_streams", "v:0",
               "-show_entries", "stream=width,height,r_frame_rate,avg_frame_rate,codec_name",
               "-show_entries", "format=duration,size",
               "-show_entries", "stream_tags=rotate",
               "-of", "json", path]
        out = run(cmd).stdout
        data = json.loads(out)
        streams = [s for s in data.get("streams", [])
                   if s.get("codec_type") == "video" or "width" in s]
        if not streams:
            raise SystemExit(f"no video stream found in {path}")
        v = streams[0]
        width = int(v["width"])
        height = int(v["height"])
        # rotation: 90/270 swaps width/height for the ladder
        rotate = 0
        tags = v.get("tags", {}) or {}
        try:
            rotate = int(tags.get("rotate", 0))
        except (TypeError, ValueError):
            rotate = 0
        if rotate in (90, 270):
            width, height = height, width
        fps_s = v.get("avg_frame_rate") or v.get("r_frame_rate") or "30/1"
        try:
            num, den = fps_s.split("/")
            fps = float(num) / float(den) if float(den) else 30.0
        except Exception:
            fps = 30.0
        duration = float(data["format"]["duration"])
        # has audio? probe again, cheap
        a = run([FFPROBE, "-v", "error", "-select_streams", "a",
                 "-show_entries", "stream=index", "-of", "csv=p=0", path],
                check=False)
        has_audio = bool(a.stdout.strip())
        return {"duration": duration, "width": width, "height": height,
                "fps": fps, "has_audio": has_audio,
                "size": int(data["format"].get("size", 0) or 0)}
    except (subprocess.CalledProcessError, json.JSONDecodeError,
            KeyError, ValueError, TypeError):
        # ffprobe present but unusable on this file — same fallback.
        # (SystemExit for "no video stream" is not caught: it means
        # the file really has no video, and ffmpeg -i would agree.)
        return _probe_with_ffmpeg(path)


def pick_resolution(src_w, src_h, src_fps, fps_cap, video_kbps, bpp, no_downscale):
    """Walk the ladder, return (out_w, out_h, out_fps, ladder_idx).

    ladder_idx is the index into LADDER_HEIGHTS, or None when
    --no-downscale was given (no stepping down allowed)."""
    out_fps = min(src_fps, fps_cap) if fps_cap else src_fps
    if no_downscale:
        return src_w, src_h, out_fps, None
    # never upscale: only consider heights <= source height
    for i, h in enumerate(LADDER_HEIGHTS):
        if h > src_h:
            continue
        w = int(round(src_w * h / src_h / 2.0)) * 2
        if w < 2:
            continue
        required_kbps = w * h * out_fps * bpp / 1000.0
        if video_kbps >= required_kbps:
            return w, h, out_fps, i
    # nothing fit, smallest rung
    h = LADDER_HEIGHTS[-1]
    w = int(round(src_w * h / src_h / 2.0)) * 2
    return max(w, 2), h, out_fps, len(LADDER_HEIGHTS) - 1


def next_resolution(src_w, src_h, ladder_idx):
    """One rung down the ladder, or None if already at 240p / not allowed."""
    if ladder_idx is None:
        return None
    nxt = ladder_idx + 1
    if nxt >= len(LADDER_HEIGHTS):
        return None
    h = LADDER_HEIGHTS[nxt]
    w = int(round(src_w * h / src_h / 2.0)) * 2
    return max(w, 2), h, nxt


def ladder_index_for_height(h):
    """Index of the first ladder rung at or below height h."""
    for i, lh in enumerate(LADDER_HEIGHTS):
        if lh <= h:
            return i
    return len(LADDER_HEIGHTS) - 1


def abort_checkpoints(duration):
    """Early-abort checks, v1.4, alex's ask 2026-11-28: (fraction done,
    projected-size limit as a multiple of target). The longer the video,
    the earlier the first check — and the earlier the check, the more
    benefit of the doubt it gets, because a busy opening can skew the
    projection. So an hour-long video gets three checks, each stricter
    than the last: 10% done / 140%, 20% / 125%, 30% / 110%.
    Under 30 min: only the 30% / 110% check. 30-60 min: 20% and 30%."""
    if duration >= 3600:
        return [(0.10, 1.40), (0.20, 1.25), (0.30, 1.10)]
    if duration >= 1800:
        return [(0.20, 1.25), (0.30, 1.10)]
    return [(0.30, 1.10)]


# Cancel support (1.5.2 fix, alex 2026-11-29): closing the GUI mid-job must
# kill ffmpeg too, or the orphan keeps the output file locked. The GUI
# asks the script to stop (SIGTERM on POSIX, taskkill /T on Windows);
# the handler kills the running ffmpeg first, then dies.
_FFMPEG_PROC = None


def _stop_ffmpeg():
    """Terminate the ffmpeg child if one is running; no-op otherwise."""
    global _FFMPEG_PROC
    proc = _FFMPEG_PROC
    if proc is None or proc.poll() is not None:
        return
    try:
        proc.terminate()
    except Exception:
        pass
    try:
        proc.wait(timeout=3)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
        try:
            proc.wait(timeout=3)
        except Exception:
            pass


def _handle_term(signum, _frame):
    _stop_ffmpeg()
    raise SystemExit(128 + signum)


def run_ffmpeg_progress(cmd, dest, duration, target, no_early_abort):
    """Run ffmpeg, watching its -progress file. Prints a machine-readable
    __COMPRESS_PROGRESS__ line (pct, bytes so far, projected bytes) as it
    goes, so the GUI can draw a real bar instead of spinning, and aborts
    an attempt early when the projection says it cannot fit — see
    abort_checkpoints(). Returns a SimpleNamespace like run() gives,
    plus .aborted and .projected (projected final bytes, or 0)."""
    checkpoints = [] if no_early_abort else abort_checkpoints(duration)
    global _FFMPEG_PROC
    passed = set()
    last_pct = -1
    projected = 0
    with tempfile.TemporaryDirectory(prefix="discord-compress-prog-") as td:
        prog_path = os.path.join(td, "progress.txt")
        err_path = os.path.join(td, "stderr.txt")
        full_cmd = cmd + ["-progress", prog_path, "-nostats"]
        with open(err_path, "wb") as errf:
            proc = subprocess.Popen(full_cmd, stdout=subprocess.DEVNULL,
                                    stderr=errf)
            _FFMPEG_PROC = proc
            while proc.poll() is None:
                time.sleep(0.25)
                try:
                    with open(prog_path, errors="replace") as f:
                        prog = f.read()
                except OSError:
                    continue
                # NOTE, found in testing 2026-11-28: do NOT use the output
                # file's size on disk — it stays 0 bytes until the encode
                # finishes (ffmpeg/WebM buffering), and SVT-AV1's 161-frame
                # GOP means the first encoded packet only arrives after
                # ~5s anyway. Use ffmpeg's own total_size from the
                # progress file instead. It is still ~493 bytes (header
                # only) until the first GOP lands, so an early checkpoint
                # simply sees too little data to abort — safe, just later.
                # For long videos (the ones that matter) many GOPs have
                # landed by the 10%/20%/30% checks, so the projection is
                # meaningful there.
                out_ms = 0
                total_size = 0
                for line in prog.splitlines():
                    if line.startswith("out_time_ms="):
                        try:
                            out_ms = int(line.split("=", 1)[1])
                        except ValueError:
                            pass
                    elif line.startswith("total_size="):
                        try:
                            total_size = int(line.split("=", 1)[1])
                        except ValueError:
                            pass
                if not out_ms or duration <= 0:
                    continue
                frac = (out_ms / 1_000_000.0) / duration
                pct = int(frac * 100)
                if pct != last_pct and pct % 2 == 0:
                    last_pct = pct
                    so_far = total_size
                    projected = int(so_far / frac) if frac > 0 else 0
                    print(f"__COMPRESS_PROGRESS__ {pct} {so_far} {projected}", flush=True)
                # Early abort: only at a checkpoint, only once per checkpoint.
                for i, (cp_frac, cp_limit) in enumerate(checkpoints):
                    if i in passed or frac < cp_frac:
                        continue
                    passed.add(i)
                    so_far = total_size
                    if so_far <= 1000:
                        # First GOP has not landed yet — not enough data
                        # to judge, give it the benefit of the doubt.
                        continue
                    projected = int(so_far / frac) if frac > 0 else 0
                    if projected > target * cp_limit:
                        proc.kill()
                        proc.wait()
                        with open(err_path, errors="replace") as f:
                            err_text = f.read()
                        print(f"  !! aborting this try at {pct}% — "
                              f"{fmt_size(so_far)} so far projects to "
                              f"{fmt_size(projected)}, over the "
                              f"{fmt_size(target)} target", flush=True)
                        return SimpleNamespace(returncode=-1, stderr=err_text,
                                              aborted=True, projected=projected)
            proc.wait()
            _FFMPEG_PROC = None
        with open(err_path, errors="replace") as f:
            err_text = f.read()
    return SimpleNamespace(returncode=proc.returncode, stderr=err_text,
                           aborted=False, projected=projected)


def build_filter(out_w, out_h, out_fps, src_fps, saturation, denoise):
    parts = [f"scale={out_w}:{out_h}"]
    if out_fps and src_fps > out_fps + 0.01:
        # fps filter wants an int or a fraction; use round value
        parts.append(f"fps={int(round(out_fps))}")
    if denoise:
        parts.append("hqdn3d")
    if saturation < 1.0:
        parts.append(f"hue=s={saturation:g}")
    parts.append("format=yuv420p")
    return ",".join(parts)


def compress_one(path, args):
    info = probe(path)
    duration = info["duration"]
    if duration <= 0:
        print(f"  !! cannot read duration for {path}, skipping")
        return False

    target = args.target_bytes
    total_kbps = target * 8 / duration / 1000.0

    # audio: drop to 32k, then to none, when the budget is tiny
    audio_kbps = DEFAULT_AUDIO_KBPS if info["has_audio"] else 0
    if info["has_audio"] and total_kbps < 200:
        audio_kbps = LOW_AUDIO_KBPS
    if info["has_audio"] and total_kbps < 120:
        audio_kbps = 0

    overhead_kbps = total_kbps * OVERHEAD_FRAC
    video_kbps = total_kbps - audio_kbps - overhead_kbps

    # BUGFIX v1.4 (alex, 2026-11-28): a 1-hour timer video came out
    # 23.3 MB at 720p and was saved anyway, with no step-down. Cause:
    # for a 1h video the honest budget is only ~41 kbps video, below
    # the 80 kbps floor, so the old code forced video_kbps up to 80 AND
    # broke out of the step-down loop after the first attempt
    # ("or too_small"), then returned True no matter what. Fix: do not
    # force the bitrate up, do not break the loop — start at the true
    # budget bitrate (it is the only way a 1h video fits 19 MB at all),
    # warn that quality will be very low, and let the loop step down
    # and lower the bitrate like any other overshoot.
    too_small = False
    if video_kbps < MIN_VIDEO_KBPS:
        too_small = True
        min_bytes = int((MIN_VIDEO_KBPS + audio_kbps) * duration * 1000 / 8)
        print(f"  !! budget very small: the honest video bitrate is only "
              f"{max(video_kbps, 0):.0f} kbps (under the {MIN_VIDEO_KBPS} kbps floor, "
              f"a {MIN_VIDEO_KBPS} kbps encode would be ~{fmt_size(min_bytes)}).")
        print(f"     starting at the true budget bitrate instead, and it will "
              f"step down if it still comes out over {fmt_size(target)} — "
              f"quality will be low, trim the clip or raise --to if you can.")
        video_kbps = max(video_kbps, 25.0)

    # Starting resolution, v1.3: --start-at caps the first try
    # (1080 by default). It is a cap, not a forced size, and the width
    # is always scaled from the source aspect ratio.
    # --bpp-first restores the old behaviour: start at the largest
    # resolution whose pixels fit the budget at 0.010 bpp, also capped.
    cap_h = info["height"] if args.start_at == "source" else int(args.start_at)
    start_h = min(info["height"], cap_h)
    bpp_w, bpp_h, _bpp_fps, bpp_idx = pick_resolution(
        info["width"], info["height"], info["fps"], args.fps_cap,
        video_kbps, args.bpp, args.no_downscale)
    out_fps = min(info["fps"], args.fps_cap) if args.fps_cap else info["fps"]
    if args.no_downscale:
        out_w, out_h, out_idx = info["width"], info["height"], None
        start_mode = "source (no downscale)"
    elif args.bpp_first:
        out_h = min(bpp_h, start_h)
        out_w = int(round(info["width"] * out_h / info["height"] / 2.0)) * 2
        out_idx = ladder_index_for_height(out_h)
        start_mode = f"bpp pick {out_w}x{out_h} (capped at {start_h}p)"
    else:
        # start_h, made even (AV1 needs even dimensions), width scaled
        # from the source aspect ratio, never upscaled
        out_h = start_h - (start_h % 2)
        out_w = int(round(info["width"] * out_h / info["height"] / 2.0)) * 2
        out_idx = ladder_index_for_height(out_h)
        start_mode = f"start-at {args.start_at} -> {out_w}x{out_h}"

    def make_vf(w, h):
        return build_filter(w, h, out_fps, info["fps"], args.saturation,
                            not args.no_denoise)

    base, _ext = os.path.splitext(path)
    if args.output:
        out_path = args.output
    else:
        suffix = f"{target // 1_000_000}mb" if target >= 1_000_000 else f"{target // 1000}k"
        out_path = f"{base}.{suffix}.webm"

    # --- plan, halfsize-style -------------------------------------------
    print(f"\n{os.path.basename(path)}")
    print(f"  source     {fmt_size(info['size'])}  {fmt_time(duration)}  "
          f"{info['width']}x{info['height']}  {info['fps']:.2f} fps")
    print(f"  target     {fmt_size(target)}"
          + (f"  ({args.for_preset})" if args.for_preset else ""))
    print(f"  plan       AV1  {out_w}x{out_h}  {video_kbps:.0f} kbps video"
          f"  audio {audio_kbps} kbps Opus  {'2-pass' if args.two_pass else '1-pass'}"
          f"  preset {args.preset}  ({start_mode})")
    print(f"  scale      {info['width']}x{info['height']} -> {out_w}x{out_h}"
          + (f"  fps {info['fps']:.0f} -> {out_fps:.0f}" if out_fps < info['fps'] else "")
          + (f"  saturation {args.saturation:g}" if args.saturation < 1.0 else ""))
    print(f"  step-down  if it comes out over {fmt_size(target)}, it drops a rung"
          f" (2160->1440->1080->720->540->480->360->240) and tries again, up to {MAX_ATTEMPTS - 1} times")
    print(f"  early-abort  v1.4: while encoding it watches the file grow — "
          f"at {', '.join(f'{int(f*100)}%/{int(l*100)}%' for f, l in abort_checkpoints(duration))} "
          f"it projects the final size and aborts if it cannot fit, instead of encoding the whole video first")
    print(f"  stripped   extra audio tracks, subtitles, chapters, cover art, metadata")
    print(f"  output     {out_path}")

    if args.dry_run:
        print("  dry run, not encoding")
        return True

    # --- encode, with step-down loop --------------------------------------
    # Single-pass is the default: SVT-AV1's VBR + lookahead is designed
    # for it, and ffmpeg 2-pass is broken on SVT 1.7.0 (0-byte stats file).
    # --two-pass tries the classic route and falls back on that exact error.
    def encode_once(v_kbps, vf, dest):
        video_k = f"{int(round(v_kbps))}k"
        # -map 0:v:0 / -map 0:a:0: only the first video + first audio,
        # no subtitles, extra audio, chapters or cover art.
        # -map_metadata -1: strip all metadata.
        cmd = [FFMPEG, "-y", "-i", path,
               "-map", "0:v:0"]
        if audio_kbps and info["has_audio"] and not args.no_audio:
            cmd += ["-map", "0:a:0"]
        cmd += ["-vf", vf,
                "-c:v", "libsvtav1", "-b:v", video_k,
                "-preset", str(args.preset)]
        if audio_kbps and info["has_audio"] and not args.no_audio:
            cmd += ["-c:a", "libopus", "-b:a", f"{audio_kbps}k"]
        else:
            cmd += ["-an"]
        cmd += ["-map_metadata", "-1", dest]
        return run_ffmpeg_progress(cmd, dest, duration, target, args.no_early_abort)

    def encode_two_pass(v_kbps, vf, dest):
        null = "/dev/null" if os.name != "nt" else "NUL"
        video_k = f"{int(round(v_kbps))}k"
        with tempfile.TemporaryDirectory(prefix="discord-compress-") as td:
            passlog = os.path.join(td, "ffmpeg2pass")
            base = [FFMPEG, "-y", "-i", path, "-map", "0:v:0", "-vf", vf,
                    "-c:v", "libsvtav1", "-b:v", video_k,
                    "-preset", str(args.preset)]
            p1 = base + ["-pass", "1", "-passlogfile", passlog,
                         "-an", "-f", "null", null]
            print("  pass 1/2 ...", flush=True)
            r1 = run(p1, check=False)
            if r1.returncode != 0:
                return SimpleNamespace(returncode=r1.returncode, stderr=r1.stderr,
                                       aborted=False, projected=0)
            p2 = [FFMPEG, "-y", "-i", path, "-map", "0:v:0"]
            if audio_kbps and info["has_audio"] and not args.no_audio:
                p2 += ["-map", "0:a:0"]
            p2 += ["-vf", vf, "-c:v", "libsvtav1", "-b:v", video_k,
                   "-preset", str(args.preset),
                   "-pass", "2", "-passlogfile", passlog]
            if audio_kbps and info["has_audio"] and not args.no_audio:
                p2 += ["-c:a", "libopus", "-b:a", f"{audio_kbps}k"]
            else:
                p2 += ["-an"]
            p2 += ["-map_metadata", "-1", dest]
            print("  pass 2/2 ...", flush=True)
            return run_ffmpeg_progress(p2, dest, duration, target, args.no_early_abort)

    cur_w, cur_h, cur_idx = out_w, out_h, out_idx
    cur_kbps = video_kbps
    out_size = 0
    final_w, final_h = out_w, out_h
    for attempt in range(1, MAX_ATTEMPTS + 1):
        vf_cur = make_vf(cur_w, cur_h)
        print(f"  attempt {attempt}/{MAX_ATTEMPTS}: {cur_w}x{cur_h} at "
              f"{cur_kbps:.0f} kbps video (this is the slow part, preset {args.preset})",
              flush=True)
        if args.two_pass and attempt == 1:
            r = encode_two_pass(cur_kbps, vf_cur, out_path)
            if r.returncode != 0 and "Invalid stats file size" in (r.stderr or ""):
                print("  !! 2-pass stats file was empty (SVT-AV1 1.7 bug), falling back to 1-pass")
                if os.path.exists(out_path):
                    os.remove(out_path)
                r = encode_once(cur_kbps, vf_cur, out_path)
        else:
            r = encode_once(cur_kbps, vf_cur, out_path)

        if getattr(r, "aborted", False):
            # Early abort: the projection said it cannot fit, so do not
            # wait for the whole encode — step down now, using the
            # projected size the way the overshoot path uses the real one.
            projected = getattr(r, "projected", 0) or target
            out_size = int(projected)
            final_w, final_h = cur_w, cur_h
            if attempt == MAX_ATTEMPTS:
                break
            scaled_kbps = cur_kbps * target / projected * 0.98
            cur_kbps = max(scaled_kbps, 10.0)
            nxt = next_resolution(info["width"], info["height"], cur_idx)
            if nxt:
                cur_w, cur_h, cur_idx = nxt
                print(f"  stepping down to {cur_w}x{cur_h} at {cur_kbps:.0f} kbps video ...", flush=True)
            else:
                print(f"  already at smallest resolution, retrying at {cur_kbps:.0f} kbps video ...", flush=True)
            if os.path.exists(out_path):
                os.remove(out_path)
            continue

        if r.returncode != 0:
            print((r.stderr or "")[-3000:])
            print("  !! encode failed")
            return False

        out_size = os.path.getsize(out_path)
        final_w, final_h = cur_w, cur_h
        if out_size <= target:
            break
        if attempt == MAX_ATTEMPTS:
            break
        # Over target: lower the bitrate to hit the size, AND step down
        # one rung, so the fewer bits go to fewer pixels.
        scaled_kbps = cur_kbps * target / out_size * 0.98
        cur_kbps = max(scaled_kbps, 10.0)
        nxt = next_resolution(info["width"], info["height"], cur_idx)
        if nxt:
            cur_w, cur_h, cur_idx = nxt
            print(f"  over by {fmt_size(out_size - target)}, stepping down to "
                  f"{cur_w}x{cur_h} at {cur_kbps:.0f} kbps video ...", flush=True)
        else:
            print(f"  over by {fmt_size(out_size - target)}, already at smallest "
                  f"resolution, retrying at {cur_kbps:.0f} kbps video ...", flush=True)

    ratio = info["size"] / out_size if out_size and info["size"] else 0
    under = (target - out_size) / target * 100
    print(f"  {fmt_size(info['size'])}  ->  {fmt_size(out_size)}"
          f"   {ratio:.1f}x smaller   {under:+.1f}% vs target"
          f"   final {final_w}x{final_h}")
    if out_size > target:
        print(f"  !! still over target by {fmt_size(out_size - target)} after "
              f"{MAX_ATTEMPTS} attempts (down to {final_w}x{final_h})."
              " try --to a bigger size, --no-audio, or trim the clip.")
    elif too_small:
        print("  note: budget was under the 80 kbps floor, quality will be low — see the warning above.")
    else:
        print("  fits Discord, drag it in :3" if out_size <= 20_971_520 else "  fits your target")
    return out_size <= target


def compress_image(path, args):
    """Fit a photo under target, v1.5.0. Full resolution kept, metadata
    stripped, PNG stays PNG (lossless, transparency kept), everything
    else becomes JPEG at quality 95, stepping down only if over target.
    A PNG that is still over target downscales until it fits — alex's
    call, 2026-11-28. Returns True when the result fits."""
    Image, ImageOps = _load_pil()
    if Image is None:
        print("  !! Pillow is needed for images: sudo dnf install python3-pillow")
        return False
    target = args.target_bytes
    ext = os.path.splitext(path)[1].lower()
    is_png = ext == ".png"

    try:
        im = Image.open(path)
        im.load()
    except Exception as e:
        print(f"  !! cannot open {path}: {e}")
        return False
    # Apply EXIF orientation FIRST, then strip everything: a phone photo
    # taken sideways would otherwise come out sideways once the EXIF
    # orientation tag is gone.
    im = ImageOps.exif_transpose(im)
    src_w, src_h = im.size
    src_size = os.path.getsize(path)
    icc = im.info.get("icc_profile")  # colour calibration, not metadata: keep it
    has_alpha = im.mode in ("RGBA", "LA") or (
        im.mode == "P" and "transparency" in im.info)

    # --png-to-jpg (v1.5.2, alex's ask 2026-11-28): a PNG with no
    # transparency becomes a JPEG, which is far smaller for photos and
    # screenshots. A PNG WITH alpha always stays PNG — JPEG cannot keep
    # transparency, so converting it would silently lose the alpha.
    as_jpeg = (not is_png) or (args.png_to_jpg and not has_alpha)

    # Normalise the mode so saving is predictable. PNG keeps its alpha;
    # anything going to JPEG gets flattened onto white (JPEG has no alpha).
    if im.mode == "CMYK" or im.mode in ("I;16", "I", "F"):
        im = im.convert("RGB")
    elif im.mode == "P":
        im = im.convert("RGBA" if "transparency" in im.info else "RGB")
    if not as_jpeg:
        work = im.convert("RGBA") if has_alpha else im.convert("RGB")
    else:
        if has_alpha:
            bg = Image.new("RGB", im.size, (255, 255, 255))
            alpha = im.convert("RGBA").split()[3]
            bg.paste(im.convert("RGBA"), mask=alpha)
            work = bg
        else:
            work = im.convert("RGB")

    base, _ = os.path.splitext(path)
    out_ext = ".jpg" if as_jpeg else ".png"
    if args.output:
        out_path = args.output
        # Keep the extension honest: a JPEG must not wear a .png name
        # (or the other way round) just because --output said so.
        if os.path.splitext(out_path)[1].lower() != out_ext:
            out_path = os.path.splitext(out_path)[0] + out_ext
    else:
        out_path = os.path.join(
            os.path.dirname(path), f"discord-{os.path.basename(base)}{out_ext}")

    if is_png and as_jpeg:
        fmt_note = "PNG, no transparency -> JPEG"
    elif is_png:
        fmt_note = "PNG, transparency kept"
    else:
        fmt_note = "-> JPEG, quality 95 first"
    print(f"\n{os.path.basename(path)}")
    print(f"  source     {fmt_size(src_size)}  {src_w}x{src_h}  {fmt_note}")
    print(f"  target     {fmt_size(target)}"
          + (f"  ({args.for_preset})" if args.for_preset else ""))
    print(f"  stripped   EXIF, exposure data, GPS, camera model — "
          f"orientation applied first, so it cannot come out rotated")
    print(f"  output     {out_path}")

    if args.dry_run:
        print("  dry run, not saving")
        return True

    tmp_dir = os.path.dirname(out_path) or "."
    fd, tmp_path = tempfile.mkstemp(prefix=".discord-img-", dir=tmp_dir)
    os.close(fd)
    out_size = 0
    final_w, final_h = src_w, src_h
    final_q = None
    try:
        def try_save(img, quality=None):
            kw = {"optimize": True}
            if icc:
                kw["icc_profile"] = icc
            if not as_jpeg:
                img.save(tmp_path, "PNG", **kw)
            else:
                img.save(tmp_path, "JPEG", quality=quality, **kw)
            return os.path.getsize(tmp_path)

        if not as_jpeg:
            out_size = try_save(work)
            if out_size > target:
                print(f"  over by {fmt_size(out_size - target)} at full size, "
                      f"downscaling the PNG until it fits ...", flush=True)
                for scale in PNG_DOWNSCALES:
                    w = max(2, int(src_w * scale))
                    h = max(2, int(src_h * scale))
                    small = work.resize((w, h), Image.LANCZOS)
                    out_size = try_save(small)
                    final_w, final_h = w, h
                    print(f"    {scale:.0%} -> {w}x{h}: {fmt_size(out_size)}", flush=True)
                    if out_size <= target:
                        break
        else:
            for quality in JPEG_QUALITIES:
                out_size = try_save(work, quality)
                final_q = quality
                if out_size <= target:
                    break
                print(f"    quality {quality}: {fmt_size(out_size)} — over, trying lower ...",
                      flush=True)
            if out_size > target:
                # Last resort, almost never happens: quality 50 still over.
                print(f"  still over at quality 50, downscaling until it fits ...", flush=True)
                for scale in PNG_DOWNSCALES:
                    w = max(2, int(src_w * scale))
                    h = max(2, int(src_h * scale))
                    small = work.resize((w, h), Image.LANCZOS)
                    out_size = try_save(small, 85)
                    final_w, final_h = w, h
                    final_q = 85
                    print(f"    {scale:.0%} -> {w}x{h}: {fmt_size(out_size)}", flush=True)
                    if out_size <= target:
                        break
        os.replace(tmp_path, out_path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    ratio = src_size / out_size if out_size and src_size else 0
    under = (target - out_size) / target * 100
    detail = f"final {final_w}x{final_h}"
    if final_q is not None:
        detail += f"  quality {final_q}"
    print(f"  {fmt_size(src_size)}  ->  {fmt_size(out_size)}"
          f"   {ratio:.1f}x smaller   {under:+.1f}% vs target   {detail}")
    if out_size > target:
        print(f"  !! still over target by {fmt_size(out_size - target)} after "
              f"every try. It is saved anyway — send it as-is, or try --to a bigger size.")
    else:
        print("  fits Discord, drag it in :3" if out_size <= 20_971_520 else "  fits your target")
    return out_size <= target


def expand_inputs(paths):
    """Files stay files; a folder expands, recursively, to every video
    and photo inside it. Duplicates dropped, order kept."""
    out = []
    for p in paths:
        if os.path.isdir(p):
            for root, _dirs, files in os.walk(p):
                for f in sorted(files):
                    fp = os.path.join(root, f)
                    if is_media(fp):
                        out.append(fp)
        elif os.path.isfile(p):
            out.append(p)
        else:
            print(f"error: no such file: {p}")
    seen, res = set(), []
    for f in out:
        if f not in seen:
            seen.add(f)
            res.append(f)
    return res


def main():
    # Cancel support: SIGTERM/SIGINT (GUI closing mid-job) kills ffmpeg
    # first — see _handle_term. Harmless where the signal never arrives
    # (Windows taskkill /F /T kills the whole tree directly).
    try:
        signal.signal(signal.SIGTERM, _handle_term)
        signal.signal(signal.SIGINT, _handle_term)
    except (ValueError, OSError, AttributeError):
        pass
    p = argparse.ArgumentParser(
        description="Fit a video or photo under Discord's 20 MB limit, locally.",
        epilog="Example: python3 discord-compress.py clip.mp4 --for discord")
    p.add_argument("inputs", nargs="+",
                   help="video/photo file(s), or folder(s) of them, to compress")
    p.add_argument("--to", dest="to", default=None,
                   help="target size, e.g. 19mb, 10mb, 500k (default: 19mb)")
    p.add_argument("--for", dest="for_preset", default=None,
                   choices=list(PRESETS),
                   help="preset target: discord=19mb, nitro-basic=48mb, nitro=500mb")
    p.add_argument("--preset", type=int, default=DEFAULT_PRESET,
                   help="SVT-AV1 preset, lower=slower+better, higher=faster (default 8, try 10 for speed, 6 for quality)")
    p.add_argument("--start-at", dest="start_at", default=DEFAULT_START_AT,
                   choices=START_AT_CHOICES,
                   help="starting resolution cap in height: source, 2160, 1440, 1080, 720, 540, 480, 360, 240 (default 1080; never upscales, width keeps aspect ratio)")
    p.add_argument("--bpp-first", action="store_true",
                   help="start at the bits-per-pixel pick instead of the source resolution (old v1.0/1.1 behaviour)")
    p.add_argument("--two-pass", action="store_true",
                   help="try classic 2-pass, falls back to 1-pass if SVT stats are broken")
    p.add_argument("--single-pass", action="store_true",
                   help="no-op now, single-pass is the default")
    p.add_argument("--saturation", type=float, default=DEFAULT_SATURATION,
                   help="colour saturation 0.0-1.0 (default 0.7, alex's sweet spot)")
    p.add_argument("--fps", dest="fps_cap", type=float, default=DEFAULT_FPS_CAP,
                   help="cap fps at this (default 30, use 60 to keep 60fps, 0 to keep original)")
    p.add_argument("--bpp", type=float, default=DEFAULT_BPP,
                   help="AV1 bits-per-pixel floor for the resolution ladder (default 0.010)")
    p.add_argument("--no-early-abort", action="store_true",
                   help="disable the v1.4 early abort — always encode the whole video before checking")
    p.add_argument("--png-to-jpg", action="store_true",
                   help="v1.5.2: a PNG with no transparency becomes a JPEG instead (much smaller for photos/screenshots); a PNG with transparency always stays PNG")
    p.add_argument("--no-downscale", action="store_true",
                   help="keep the source resolution, come what may (will look softer)")
    p.add_argument("--no-denoise", action="store_true", help="skip hqdn3d denoise")
    p.add_argument("--no-audio", action="store_true", help="drop the audio track")
    p.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    p.add_argument("--output", "-o", default=None, help="output file (only with one input)")
    p.add_argument("--dry-run", action="store_true", help="show the plan, do not encode")
    args = p.parse_args()

    if args.output and len(args.inputs) != 1:
        p.error("--output only works with one input file")

    if args.for_preset:
        args.target_bytes = PRESETS[args.for_preset]
    elif args.to:
        args.target_bytes = parse_size(args.to)
    else:
        args.target_bytes = DEFAULT_TARGET_BYTES
        args.for_preset = "discord"

    if not (0.0 <= args.saturation <= 1.0):
        p.error("--saturation must be 0.0-1.0")
    if args.fps_cap == 0:
        args.fps_cap = None

    # A folder expands to every video + photo inside it (v1.5).
    files = expand_inputs(args.inputs)
    if not files:
        return 1
    if args.output and len(files) != 1:
        p.error("--output only works with one input file")

    has_video = any(not is_image(f) for f in files)
    has_image = any(is_image(f) for f in files)
    if has_video:
        # ffprobe is optional now: without it, probe() falls back to
        # parsing `ffmpeg -i` (the Windows bundle ships ffmpeg.exe
        # only, to keep the download small). Only ffmpeg is required.
        if shutil.which(FFMPEG) is None:
            print(f"error: {FFMPEG} not found. Fedora: sudo dnf install ffmpeg (from RPM Fusion);")
            print("       macOS: run build-mac.sh, it bundles ffmpeg into the app;")
            print("       Windows: the app bundles ffmpeg.exe — re-download it if this shows up")
            return 1
        if shutil.which(FFPROBE) is None:
            print("note: ffprobe not found — probing with ffmpeg -i instead (same result).")
    if has_image and _load_pil()[0] is None:
        print("error: Pillow is needed for images. Fedora: sudo dnf install python3-pillow")
        return 1

    ok = True
    for path in files:
        try:
            if is_image(path):
                if not compress_image(path, args):
                    ok = False
            elif not compress_one(path, args):
                ok = False
        except SystemExit as e:
            print(f"  !! {e}")
            ok = False
        except subprocess.CalledProcessError as e:
            print(f"  !! ffmpeg/ffprobe failed: {e}")
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
