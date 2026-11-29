# Discord Compressor — GUI (Linux, Fedora/KDE), v1.5.0

The same compressor as `discord-compress.py`, with a window like the
YouTube Downloader app: pick files, pick a save folder, hit Compress.
Videos and photos, one or many, or a whole folder.

## Install (Fedora)

```bash
sudo dnf install python3-PyQt6 ffmpeg python3-pillow   # ffmpeg is from RPM Fusion
./gui/install.sh
```

That installs to `~/.local/share/discord-compressor` and adds it to the
app menu, so you can pin it to the taskbar. Unpin the old icon and
re-pin it from the app menu after installing, or the pin will keep
pointing at the old shortcut.

## Use

- Open the app, **Choose files…** — pick several at once, photos and
  videos together — or drop files or a whole folder onto the window or
  the taskbar icon. The app sorts out what each thing is.
- A folder becomes a folder: `discord-<foldername>` in your save folder,
  with every compressed file inside it. A bunch of loose files becomes
  one folder called `discord compressed images`. One single file goes
  straight into the save folder, as before.
- Videos come out `discord-<name>.webm`, photos `discord-<name>.jpg`
  (PNG stays PNG, transparency kept). Numbered up on collision.
- Photos are JPEG quality 95 at full resolution, metadata stripped;
  PNGs stay lossless and only downscale if one is over 20 MB.
  **v1.5.2:** a "Convert PNGs without transparency to JPEG" checkbox
  (on by default, remembered) — a PNG with no alpha becomes a JPEG,
  a PNG with transparency always stays PNG.
- **Start at** (default 1080, up to 1440, or Source) is a cap, not a
  forced size. A 720p source still starts at 720p, a 4K source starts
  at 1080p, width keeps the aspect ratio. It is remembered, and so is
  the save path, the target, and the preset — close the app, reopen it,
  they are all still where you left them.
- **File > Update dependencies** checks ffmpeg/ffprobe and Pillow, and
  updates ffmpeg with `pkexec dnf update -y ffmpeg` (it asks for your
  password graphically). If pkexec is not there, it tells you the
  terminal command instead. If Pillow is missing it tells you
  `sudo dnf install python3-pillow` — photos need it, videos don't.
- **Progress + early abort (v1.4):** the bar shows real ffmpeg
  progress ("Compressing… 42% — projected 8.1 MB"). For long videos
  the script aborts an attempt that projects over the target and
  steps down early, instead of encoding the whole video first —
  that is what fixes the 1-hour bug, where v1.3 encoded the full
  hour at 80 kbps, came out 23.3 MB, and saved it anyway. If a run
  still can't fit, the GUI says "Still over target — <name> is X MB.
  Check the log." and stays open instead of calling it Done.
- **Close app after compressing** (default on, remembered): when it's
  off, the window stays open after a run so you can check the log.

## What was tested here (this VM, Ubuntu, synthetic clips — not Fedora)

- Headless PyQt6 test: Start at 720 saved, reopened still 720, save
  path still `~/Downloads`; restored to 1080 after the test. Caught a
  real bug that way: loading the settings used to save an empty save
  path over the stored one — fixed with a loading guard + sync.
- Drag-onto-icon flow: launching with a file argument auto-started,
  produced `discord-clip720.webm`, AV1 1280×720, and the window closed
  itself after Done.
- Update script: prints ffmpeg/ffprobe versions; on this VM pkexec is
  missing, so it prints `sudo dnf update ffmpeg` and exits 2 — on
  Fedora/KDE pkexec is present, so it will run the update for real.

Fedora / real-footage testing is still alex's job — that's the real check.

## v1.5 test notes (this VM, Ubuntu, synthetic clips — not Fedora)

- Script level: a noisy 8K PNG (48 MB) downscaled 90% → 80% → 70%
  (5376×3024, 16.9 MB, fits); an RGBA PNG kept its alpha gradient
  (0–255) at full size; a JPEG with EXIF orientation 6 came out
  correctly rotated with an empty EXIF; a 20 MB 8K JPEG with a 2 MB
  target stepped quality 95 → 50 then downscaled to 3840×2160 at
  1.85 MB. A folder argument compressed every photo in it.
- GUI headless test: launching with a folder + a loose photo + a loose
  3 s video produced 4 jobs — loose files into
  `discord compressed images/`, the folder into `discord-trip2/` —
  all four saved, status "Done — 4 files saved." The 20 MB 8K photo
  came out 15.2 MB at quality 95.
- The VM's apt lists were empty, so libEGL had to be fetched as a .deb
  before Qt would start at all — that is a VM quirk, not the app's:
  on Fedora `python3-PyQt6` pulls in everything Qt needs.
