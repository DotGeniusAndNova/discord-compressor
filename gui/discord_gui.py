#!/usr/bin/env python3
# Discord Compressor — Linux (KDE/Fedora) GUI, v1.5.0.
# Mirrors the YouTube Downloader Linux app (ytdl_gui.py): same dark theme,
# same Save-to row, same drag-onto-icon flow, same QSettings persistence.
# The actual compressing is done by discord-compress.py (v1.5.0, in the
# folder above this one, or next to this file when installed), run as a
# subprocess; this window reads its output and draws its own bar.
#
# alex's five asks, 2026-11-28:
#  1. "Start at" is remembered across close/reopen (QSettings).
#  2. Save path is remembered too.
#  3. File > Update dependencies checks/updates ffmpeg (pkexec dnf on
#     Fedora, with the plain command logged if pkexec is not there).
#     On macOS the ffmpeg is bundled inside the app, so the menu item
#     just reports the bundled versions — a newer ffmpeg comes from
#     re-running build-mac.sh, which re-bundles the latest Homebrew one.
#  4. A file dragged onto the taskbar/dock icon launches the app and
#     starts compressing immediately (argv file path, like ytdl's URL).
#  5. Output is named discord-<name>.webm, e.g. clip.mp4 ->
#     discord-clip.webm in the save folder, numbered up on collision.
#     (webm, not mp4: the file is WebM AV1, so the extension has to say so.)
#
# macOS (v1.5.2): the .app launcher sets DISCORD_COMPRESS_FFMPEG /
# DISCORD_COMPRESS_FFPROBE to the bundled binaries, so the app runs on
# a Mac with no Homebrew and no ffmpeg installed.
#
# Windows (v1.5.2, GitHub Actions build): PyInstaller packs this GUI
# and discord-compress.py into one folder, with ffmpeg.exe next to
# them (BtbN static build, has libsvtav1; ffprobe.exe is NOT bundled
# — the script probes with `ffmpeg -i` when ffprobe is missing, so
# the download stays ~half the size). A frozen app finds both itself:
# sys.executable is the GUI, not a Python interpreter, so the script
# runs as a sibling exe (discord-compress.exe) and ffmpeg comes from
# the same folder. No Python or ffmpeg install needed on the machine.
# Dragging files onto the pinned taskbar icon works the same as on
# Linux: Windows passes the dropped files as argv.
#
# v1.5.2, alex's ask 2026-11-28: "Convert PNGs without transparency
# to JPEG" checkbox (remembered, on by default). A PNG with alpha always
# stays PNG; the checkbox only converts the ones with nothing to lose.
# v1.5.1: Pillow's decompression-bomb limit is off in the script, so the
# 21,600 x 10,800 Blue Marble (233 megapixels) opens.
#  - "Choose files…" picks several files at once, photos and videos
#    together (no separate "choose folder" button — he said multi-select
#    is the middle ground: go inside a folder and select all).
#  - Drag & drop takes files AND folders, onto the window or the taskbar
#    icon; the app sorts out what each thing is.
#  - A folder becomes a folder: discord-<foldername> in the save folder,
#    with every compressed file inside it.
#  - A bunch of loose files becomes one folder: "discord compressed images".
#  - One single file goes straight into the save folder, as before.
#  - Photos: JPEG out at quality 95 (PNG stays PNG, transparency kept);
#    the script does the work, this window just runs it per file.
#
# Each launch is one window; files passed on the command line (or dropped
# onto the window / taskbar icon) fill the file box and start compressing.
# Finished windows close themselves ~1.2s after Done, unless a compress
# failed or a file came out over target.
import os
import re
import sys
import urllib.parse

from PyQt6.QtCore import QEvent, QProcess, QProcessEnvironment, QSettings, Qt, QTimer, QUrl
from PyQt6.QtGui import QAction, QFont, QIcon
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QLabel,
    QLineEdit, QMainWindow, QPushButton, QProgressBar,
    QTextEdit, QVBoxLayout, QWidget,
)

INSTALL_DIR = os.path.dirname(os.path.abspath(__file__))
# discord-compress.py lives next to the gui folder in the project, and
# next to this file in the installed layout — try both.
SCRIPT = os.path.join(INSTALL_DIR, "discord-compress.py")
if not os.path.isfile(SCRIPT):
    SCRIPT = os.path.join(os.path.dirname(INSTALL_DIR), "discord-compress.py")
UPDATER = os.path.join(INSTALL_DIR, "update-deps.sh")
if not os.path.isfile(UPDATER):
    UPDATER = os.path.join(os.path.dirname(INSTALL_DIR), "gui", "update-deps.sh")

IS_MAC = sys.platform == "darwin"
IS_WINDOWS = sys.platform == "win32"
IS_FROZEN = getattr(sys, "frozen", False)  # PyInstaller one-dir bundle (Windows)
# Frozen bundle layout: the exe lives next to discord-compress.exe and
# ffmpeg.exe, so the app finds them without anything installed — the
# same idea as the macOS .app's bundled binaries.
BUNDLE_DIR = os.path.dirname(os.path.abspath(sys.executable)) if IS_FROZEN else None


def _bundled_ffmpeg():
    """ffmpeg bundled with a frozen app (Windows .exe, or the Linux
    test bundle), else the env var the macOS launcher sets, else None
    (fall back to PATH). PyInstaller 6 one-dir builds put collected
    binaries in _internal/ next to the exe, so check both places."""
    if IS_FROZEN and BUNDLE_DIR:
        for sub in ("", "_internal"):
            for name in ("ffmpeg.exe", "ffmpeg"):
                p = os.path.join(BUNDLE_DIR, sub, name)
                if os.path.isfile(p):
                    return p
    return os.environ.get("DISCORD_COMPRESS_FFMPEG")


def _bundled_icon():
    """icon.png for the window/taskbar icon. Frozen: PyInstaller 6
    puts datas under _internal/; source tree: next to this file."""
    candidates = []
    if IS_FROZEN and BUNDLE_DIR:
        candidates += [
            os.path.join(BUNDLE_DIR, "_internal", "gui", "icon.png"),
            os.path.join(BUNDLE_DIR, "gui", "icon.png"),
            os.path.join(BUNDLE_DIR, "icon.png"),
        ]
    candidates.append(os.path.join(INSTALL_DIR, "icon.png"))
    for p in candidates:
        if os.path.isfile(p):
            return p
    return None


APP_USER_MODEL_ID = "DotGeniusAndNova.DiscordCompressor"


def _set_windows_app_id():
    """Tell Windows who this app is, before any window exists. Without
    an explicit AppUserModelID, Windows shows no icon on the taskbar
    button, offers no Pin to taskbar, and refuses drags onto the
    taskbar (alex's report 2026-11-29, Parallels)."""
    if not IS_WINDOWS:
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except Exception:
        pass

BG = "#1F1F1F"
FIELD_BG = "#292929"
TEXT = "#E0E0E0"
DIM = "#C7C7C7"
PLACEHOLDER = "#8A8A8A"
ACCENT = "#0A84FF"

START_AT_ITEMS = ["1080", "1440", "Source", "720", "540", "360", "240"]
TARGET_ITEMS = ["Discord — 19 MB", "Nitro Basic — 48 MB", "Custom — 10 MB"]
TARGET_VALUES = {"Discord — 19 MB": "discord",
                 "Nitro Basic — 48 MB": "nitro-basic",
                 "Custom — 10 MB": "10mb"}
PRESET_ITEMS = ["8 — Balanced", "10 — Fast", "6 — Quality"]
PRESET_VALUES = {"8 — Balanced": "8", "10 — Fast": "10", "6 — Quality": "6"}

VIDEO_EXTS = (".mp4", ".mkv", ".mov", ".webm", ".avi", ".m4v", ".wmv", ".flv", ".ts", ".m2ts")
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff")
MEDIA_EXTS = VIDEO_EXTS + IMAGE_EXTS
BATCH_FOLDER_NAME = "discord compressed images"


class CompressWindow(QMainWindow):
    def __init__(self, file_paths=None, launch_argv=None):
        super().__init__()
        self.setWindowTitle("Discord Compressor")
        self.setMinimumSize(480, 470)
        self.resize(560, 580)
        self.isCompressing = False
        self.process = None
        self.updateProcess = None
        self._closing = False
        self.closeTimer = QTimer(self)
        self.closeTimer.setSingleShot(True)
        self.closeTimer.timeout.connect(self.close)
        self.settings = QSettings("Alex", "DiscordCompressor")
        self._loading = False
        self.setAcceptDrops(True)
        # v1.5: a queue of (src, out_path) jobs, not one file. Built by
        # _collect_jobs from picked files, dropped things, or argv.
        self.jobs = []
        self._job_index = 0
        self._job_results = []  # (src, out_path or "", status) per finished job
        self._build_ui()
        self._load_settings()
        self._log_ffmpeg_version()
        self._log_pillow_version()
        if file_paths:
            self.jobs = self._collect_jobs(file_paths)
            self._show_jobs()
            self._save_settings()
            self.startCompress()
        elif launch_argv and len(launch_argv) > 1:
            raw_lines = [f"arg[{i}]: {a!r}" for i, a in enumerate(launch_argv)]
            self.logView.append("Couldn't pull a file or folder out of what the app was launched with:")
            for line in raw_lines:
                self.logView.append("  " + line)
            self.statusLabel.setText("Couldn't understand that file — see the log.")

    def _build_ui(self):
        central = QWidget(self)
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # --- files: videos and photos, one or many, or a folder --------
        layout.addWidget(QLabel("Files:"))
        fileRow = QHBoxLayout()
        self.fileField = QLineEdit(self)
        self.fileField.setPlaceholderText("Pick files, or drop files or a folder here…")
        self.fileField.returnPressed.connect(self.startCompressFromInput)
        fileRow.addWidget(self.fileField, 1)
        chooseBtn = QPushButton("Choose files…", self)
        chooseBtn.clicked.connect(self._choose_files)
        fileRow.addWidget(chooseBtn)
        layout.addLayout(fileRow)

        # --- target / start at / preset -----------------------------------
        optRow = QHBoxLayout()
        optRow.addWidget(QLabel("Target:"))
        self.targetCombo = QComboBox(self)
        self.targetCombo.addItems(TARGET_ITEMS)
        self.targetCombo.currentTextChanged.connect(self._save_settings)
        optRow.addWidget(self.targetCombo)
        optRow.addWidget(QLabel("Start at:"))
        self.startAtCombo = QComboBox(self)
        self.startAtCombo.addItems(START_AT_ITEMS)
        self.startAtCombo.setCurrentText("1080")
        self.startAtCombo.currentTextChanged.connect(self._save_settings)
        optRow.addWidget(self.startAtCombo)
        optRow.addWidget(QLabel("Preset:"))
        self.presetCombo = QComboBox(self)
        self.presetCombo.addItems(PRESET_ITEMS)
        self.presetCombo.currentTextChanged.connect(self._save_settings)
        optRow.addWidget(self.presetCombo)
        optRow.addStretch(1)
        layout.addLayout(optRow)
        hint = QLabel("Start at is a cap, not a forced size — a 720p source still starts at 720p, "
                      "a 4K source starts at 1080p. Width keeps the aspect ratio.")
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {DIM}; font-size: 11px;")
        layout.addWidget(hint)

        # --- save to, exactly like the downloader's save row --------------
        saveRow = QHBoxLayout()
        saveRow.addWidget(QLabel("Save to:"))
        self.saveField = QLineEdit(self)
        saveRow.addWidget(self.saveField, 1)
        saveChooseBtn = QPushButton("Choose…", self)
        saveChooseBtn.clicked.connect(self._choose_folder)
        saveRow.addWidget(saveChooseBtn)
        layout.addLayout(saveRow)

        self.compressBtn = QPushButton("Compress", self)
        self.compressBtn.clicked.connect(self.startCompressFromInput)
        layout.addWidget(self.compressBtn)

        # v1.4, alex's ask 2026-11-28: choose whether the app closes
        # itself after a compress, so he can check the logs when he
        # wants to. Remembered across close/reopen, like everything else.
        self.closeCheck = QCheckBox("Close app after compressing", self)
        self.closeCheck.setChecked(True)
        self.closeCheck.stateChanged.connect(self._save_settings)
        layout.addWidget(self.closeCheck)

        # v1.5.2, alex's ask 2026-11-28: a PNG with no transparency
        # becomes a JPEG instead (much smaller for photos/screenshots).
        # A PNG WITH transparency always stays PNG — JPEG cannot keep
        # alpha, so converting it would silently lose it. Remembered,
        # on by default.
        self.pngToJpgCheck = QCheckBox("Convert PNGs without transparency to JPEG", self)
        self.pngToJpgCheck.setChecked(True)
        self.pngToJpgCheck.stateChanged.connect(self._save_settings)
        layout.addWidget(self.pngToJpgCheck)

        self.progressBar = QProgressBar(self)
        self.progressBar.setRange(0, 100)
        self.progressBar.setValue(0)
        self.progressBar.setTextVisible(False)
        layout.addWidget(self.progressBar)

        self.statusLabel = QLabel("Ready.", self)
        layout.addWidget(self.statusLabel)

        self.logView = QTextEdit(self)
        self.logView.setReadOnly(True)
        self.logView.setFont(QFont("monospace", 9))
        layout.addWidget(self.logView, 1)

        # Menu: File > Update dependencies, File > Close Window.
        menu = self.menuBar()
        fileMenu = menu.addMenu("File")
        updateAct = QAction("Update dependencies", self)
        updateAct.triggered.connect(self._update_deps)
        fileMenu.addAction(updateAct)
        fileMenu.addSeparator()
        closeAct = QAction("Close Window", self)
        closeAct.setShortcut("Ctrl+W")
        closeAct.triggered.connect(self.close)
        fileMenu.addAction(closeAct)

        self._apply_dark_theme()

    def _apply_dark_theme(self):
        self.setStyleSheet(
            f"QMainWindow, QWidget {{ background: {BG}; color: {TEXT}; }}"
            f"QLineEdit, QComboBox, QTextEdit {{ background: {FIELD_BG}; color: {TEXT};"
            f" border: 1px solid #555555; border-radius: 5px; padding: 4px; }}"
            f"QLineEdit:disabled {{ color: #888888; }}"
            f"QPushButton {{ background: #3A3A3A; color: {TEXT}; border: 1px solid #555555;"
            f" border-radius: 5px; padding: 5px 12px; }}"
            f"QPushButton:hover {{ background: #4A4A4A; }}"
            f"QPushButton:disabled {{ color: #888888; }}"
            f"QProgressBar {{ background: #3A3A3A; border: 1px solid #555555;"
            f" border-radius: 5px; height: 8px; }}"
            f"QProgressBar::chunk {{ background: {ACCENT}; border-radius: 5px; }}"
            f"QMenuBar, QMenu {{ background: {BG}; color: {TEXT}; }}"
            f"QMenu::item:selected {{ background: #3A3A3A; }}"
        )

    # --- settings: remembered across close/reopen -------------------------
    def _load_settings(self):
        # Block saves while loading: setting a combo fires
        # currentTextChanged -> _save_settings, which would save the
        # still-empty save path over the stored one. (Caught by the
        # headless test: save path came back empty on the second window.)
        self._loading = True
        try:
            out = self.settings.value("outputPath", os.path.expanduser("~/Downloads"))
            self.saveField.setText(out or os.path.expanduser("~/Downloads"))
            target = self.settings.value("target", TARGET_ITEMS[0])
            if target in TARGET_ITEMS:
                self.targetCombo.setCurrentText(target)
            start_at = self.settings.value("startAt", "1080")
            if start_at in START_AT_ITEMS:
                self.startAtCombo.setCurrentText(start_at)
            preset = self.settings.value("preset", PRESET_ITEMS[0])
            if preset in PRESET_ITEMS:
                self.presetCombo.setCurrentText(preset)
            close_after = self.settings.value("closeAfterCompress", True, type=bool)
            self.closeCheck.setChecked(bool(close_after))
            png_to_jpg = self.settings.value("pngToJpg", True, type=bool)
            self.pngToJpgCheck.setChecked(bool(png_to_jpg))
        finally:
            self._loading = False
        self.fileField.setFocus()

    def _save_settings(self):
        if getattr(self, "_loading", False):
            return
        self.settings.setValue("closeAfterCompress", self.closeCheck.isChecked())
        self.settings.setValue("pngToJpg", self.pngToJpgCheck.isChecked())
        self.settings.setValue("target", self.targetCombo.currentText())
        self.settings.setValue("startAt", self.startAtCombo.currentText())
        self.settings.setValue("preset", self.presetCombo.currentText())
        self.settings.setValue("outputPath", self.saveField.text())
        # Flush to disk now, so a second window (or a relaunch a second
        # later) sees the new values, not a stale cached copy.
        self.settings.sync()

    def _log_ffmpeg_version(self):
        # Cheap version check at startup, so a missing ffmpeg is obvious
        # in the log instead of failing silently at Compress time.
        # macOS: the launcher points this at the bundled ffmpeg first.
        # Windows (frozen): ffmpeg.exe sits next to the app exe.
        import shutil, subprocess
        ffmpeg = _bundled_ffmpeg() or shutil.which("ffmpeg")
        if not ffmpeg:
            if IS_MAC:
                self.logView.append("ffmpeg not found. Re-run build-mac.sh — it bundles ffmpeg into the app.")
            elif IS_FROZEN:
                self.logView.append("ffmpeg.exe not found next to the app — re-download the app.")
            else:
                self.logView.append("ffmpeg not found. Fedora: sudo dnf install ffmpeg (from RPM Fusion).")
            self.statusLabel.setText("ffmpeg is missing — see the log.")
            return
        try:
            # Windows: ffmpeg.exe is a console app — without this flag
            # it flashes a console window at startup, before the app
            # window appears (alex's report 2026-11-29). QProcess
            # launches (the per-job worker) already hide theirs.
            no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            out = subprocess.run([ffmpeg, "-version"], capture_output=True,
                                 text=True, timeout=10,
                                 creationflags=no_window).stdout.splitlines()
            if out:
                self.logView.append(out[0])
        except Exception:
            pass

    def _log_pillow_version(self):
        # v1.5: images need Pillow. Videos still work without it, so this
        # is a log line, not a blocker.
        try:
            import PIL
            self.logView.append(f"Pillow {PIL.__version__} — photos work.")
        except ImportError:
            if IS_MAC:
                self.logView.append("Pillow not found, so photos won't work yet. "
                                    "Re-run build-mac.sh (videos still work).")
            elif IS_FROZEN:
                self.logView.append("Pillow not found, so photos won't work yet. "
                                    "Re-download the app (videos still work).")
            else:
                self.logView.append("Pillow not found, so photos won't work yet. "
                                    "Fedora: sudo dnf install python3-pillow (videos still work).")

    def _choose_files(self):
        # v1.5, alex's call: one button, multi-select, photos and videos
        # together — no separate "choose folder" button. Go inside a
        # folder and select all, or drag the whole folder in.
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Choose files",
            os.path.dirname(self.fileField.text()) or os.path.expanduser("~/Pictures"),
            "Media files (*.mp4 *.mkv *.mov *.webm *.avi *.m4v *.wmv *.flv *.ts *.m2ts "
            "*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff);;"
            "Videos (*.mp4 *.mkv *.mov *.webm *.avi *.m4v *.wmv *.flv *.ts *.m2ts);;"
            "Images (*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff);;"
            "All files (*)")
        if paths:
            self.jobs = self._collect_jobs(paths)
            self._show_jobs()
            self._save_settings()

    def _choose_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Choose save folder", self.saveField.text())
        if folder:
            self.saveField.setText(folder)
            self._save_settings()

    def _set_options_enabled(self, enabled):
        self.fileField.setEnabled(enabled)
        self.targetCombo.setEnabled(enabled)
        self.startAtCombo.setEnabled(enabled)
        self.presetCombo.setEnabled(enabled)
        self.saveField.setEnabled(enabled)
        self.compressBtn.setEnabled(enabled)
        self.closeCheck.setEnabled(enabled)
        self.pngToJpgCheck.setEnabled(enabled)

    # --- drag and drop ------------------------------------------------------
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() or event.mimeData().hasText():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        # v1.5: drop files AND folders, one or many. The app sorts out
        # what each thing is — a folder becomes discord-<name>, loose
        # files go into "discord compressed images".
        paths = []
        md = event.mimeData()
        if md.hasUrls():
            for u in md.urls():
                p = u.toLocalFile() or urllib.parse.unquote(u.toString())
                if p and (os.path.isfile(p) or os.path.isdir(p)):
                    paths.append(p)
        elif md.hasText():
            for line in md.text().strip().splitlines():
                p = line.strip().strip("\"'")
                if p and (os.path.isfile(p) or os.path.isdir(p)):
                    paths.append(p)
        if paths:
            self.jobs = self._collect_jobs(paths)
            self._show_jobs()
            self._save_settings()
            self.startCompress()
        event.acceptProposedAction()

    # --- jobs: what goes where ----------------------------------------------
    def _is_media(self, path):
        return os.path.splitext(path)[1].lower() in MEDIA_EXTS

    def _collect_jobs(self, paths):
        """Turn picked/dropped/launched paths into (src, out_path) jobs.

        - one single file -> straight into the save folder, as before.
        - a folder -> save folder / discord-<foldername> / ..., every
          video and photo inside it, recursively.
        - several loose files -> save folder / "discord compressed images" / ...
        - a mix: folders keep their own discord-<name> folder, loose
          files share the batch folder.
        Output names: video -> discord-<name>.webm, PNG -> discord-<name>.png,
        other photo -> discord-<name>.jpg. Numbered up on collision."""
        save_dir = self.saveField.text().strip() or os.path.expanduser("~/Downloads")
        save_dir = os.path.expanduser(save_dir)
        loose = []
        groups = []  # (folder label, [src, ...])
        for p in paths:
            p = p.strip().strip("\"'")
            if os.path.isdir(p):
                found = []
                for root, _dirs, files in os.walk(p):
                    for f in sorted(files):
                        fp = os.path.join(root, f)
                        if self._is_media(fp):
                            found.append(fp)
                if found:
                    label = os.path.basename(os.path.normpath(p))
                    groups.append((label, found))
                else:
                    self.logView.append(f"nothing to compress in folder: {p}")
            elif os.path.isfile(p) and self._is_media(p):
                loose.append(p)
            elif os.path.isfile(p):
                self.logView.append(f"not a video or photo, skipping: {p}")
        jobs = []
        if len(paths) == 1 and len(loose) == 1 and not groups:
            jobs.append((loose[0], self._output_path(loose[0], save_dir)))
        else:
            if loose:
                folder = os.path.join(save_dir, BATCH_FOLDER_NAME)
                for src in loose:
                    jobs.append((src, self._output_path(src, folder)))
            for label, files in groups:
                folder = os.path.join(save_dir, f"discord-{label}")
                for src in files:
                    jobs.append((src, self._output_path(src, folder)))
        return jobs

    def _show_jobs(self):
        if not self.jobs:
            self.fileField.setText("")
            return
        if len(self.jobs) == 1:
            self.fileField.setText(self.jobs[0][0])
        else:
            self.fileField.setText(f"{len(self.jobs)} files")

    # --- compress -----------------------------------------------------------
    def _png_has_alpha(self, path):
        # v1.5.2: the output name has to match what the script will do —
        # a PNG without alpha becomes .jpg when the checkbox is on, a
        # PNG with alpha stays .png. Pillow reads only the header here,
        # so this is cheap. If it cannot be read, assume it has alpha
        # (keep PNG): the safe side, never a JPEG wearing the wrong name.
        try:
            from PIL import Image
            with Image.open(path) as im:
                return im.mode in ("RGBA", "LA") or (
                    im.mode == "P" and "transparency" in im.info)
        except Exception:
            return True

    def _output_path(self, src_path, out_dir):
        stem = os.path.splitext(os.path.basename(src_path))[0]
        ext = os.path.splitext(src_path)[1].lower()
        if ext in VIDEO_EXTS:
            out_ext = ".webm"
        elif ext == ".png" and self.pngToJpgCheck.isChecked() and not self._png_has_alpha(src_path):
            out_ext = ".jpg"
        elif ext == ".png":
            out_ext = ".png"
        else:
            out_ext = ".jpg"
        # discord-<name>.<ext>, numbered up on collision, never overwriting.
        candidate = os.path.join(out_dir, f"discord-{stem}{out_ext}")
        n = 2
        while os.path.exists(candidate):
            candidate = os.path.join(out_dir, f"discord-{stem}-{n}{out_ext}")
            n += 1
        return candidate

    def handle_open_files(self, paths):
        """Files opened with the app after launch — on macOS, files
        dropped onto the Dock icon (see CompressorApp below). Same flow
        as launch argv: folders expand, loose files group, then it
        starts compressing. If a batch is already running, the new jobs
        join its queue — _run_next_job reads len(self.jobs) live, so
        appended jobs get picked up. If idle, the new drop replaces
        whatever finished batch is still sitting in self.jobs, so a
        second drop does not re-compress the first one."""
        new_jobs = self._collect_jobs(paths)
        if not new_jobs:
            return
        if self.isCompressing:
            self.jobs.extend(new_jobs)
            self._show_jobs()
        else:
            self.jobs = new_jobs
            self._show_jobs()
            self._save_settings()
            self.startCompress()

    def startCompressFromInput(self):
        if self.isCompressing:
            return
        if not self.jobs and self.fileField.text().strip():
            # A path typed in by hand: treat it as one job (file or folder).
            self.jobs = self._collect_jobs([self.fileField.text().strip()])
            self._show_jobs()
        if self.jobs:
            self.startCompress()

    def startCompress(self):
        if not self.jobs or self.isCompressing:
            return
        self._save_settings()
        self.isCompressing = True
        self._set_options_enabled(False)
        self._job_index = 0
        self._job_results = []
        self.logView.clear()
        self._run_next_job()

    def closeEvent(self, event):
        # Closing mid-job cancels the compression: kill the whole job
        # tree (script + its ffmpeg child) so nothing keeps running
        # in the background holding the output file locked. 1.5.2 fix,
        # alex 2026-11-29: closing the window used to orphan ffmpeg.
        self._closing = True
        self._stop_job_tree()
        if (self.updateProcess is not None
                and self.updateProcess.state() != QProcess.ProcessState.NotRunning):
            self.updateProcess.terminate()
        event.accept()

    def _stop_job_tree(self):
        proc = self.process
        if proc is None or proc.state() == QProcess.ProcessState.NotRunning:
            return
        pid = proc.processId()
        if IS_WINDOWS and pid:
            # taskkill /T kills the whole tree: the script AND the
            # ffmpeg it spawned. Killing the script alone would orphan
            # ffmpeg (its grandchild) — that was the bug.
            QProcess.execute("taskkill", ["/F", "/T", "/PID", str(pid)])
        else:
            # POSIX: SIGTERM reaches the script, whose handler kills
            # ffmpeg before dying (see _handle_term).
            proc.terminate()
        if not proc.waitForFinished(3000):
            proc.kill()
            proc.waitForFinished(2000)

    def _run_next_job(self):
        if self._job_index >= len(self.jobs):
            self._all_jobs_done()
            return
        src, out_path = self.jobs[self._job_index]
        is_img = os.path.splitext(src)[1].lower() in IMAGE_EXTS
        total = len(self.jobs)
        self.progressBar.setRange(0, 100)
        self.progressBar.setValue(int(self._job_index / total * 100))
        self.statusLabel.setText(
            f"Compressing {self._job_index + 1} of {total} — {os.path.basename(src)}…")
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        target = TARGET_VALUES[self.targetCombo.currentText()]
        start_at = self.startAtCombo.currentText().lower()  # "source" stays "source"
        preset = PRESET_VALUES[self.presetCombo.currentText()]
        args = [src, "--start-at", start_at, "--preset", preset,
                "--output", out_path]
        if self.pngToJpgCheck.isChecked():
            args += ["--png-to-jpg"]
        if target == "10mb":
            args += ["--to", "10mb"]
        else:
            args += ["--for", target]

        self.logView.append(f"Compressing {self._job_index + 1}/{total}: {os.path.basename(src)}")
        if not is_img:
            self.logView.append(f"  start at: {self.startAtCombo.currentText()}  "
                                f"target: {self.targetCombo.currentText()}  preset: {preset}")
        self.logView.append(f"  output: {out_path}")
        self._out_path = out_path

        self.process = QProcess(self)
        self.process.readyReadStandardOutput.connect(self._read_output)
        self.process.readyReadStandardError.connect(self._read_output)
        self.process.finished.connect(self._compress_finished)
        if IS_FROZEN:
            # PyInstaller: the script is a second exe next to this one,
            # and sys.executable is this GUI, not a Python interpreter —
            # running it with the script path would just open another
            # GUI window. Point the script at the bundled ffmpeg too.
            script_exe = os.path.join(
                BUNDLE_DIR, "discord-compress.exe" if IS_WINDOWS else "discord-compress")
            env = QProcessEnvironment.systemEnvironment()
            ffmpeg = _bundled_ffmpeg()
            if ffmpeg:
                env.insert("DISCORD_COMPRESS_FFMPEG", ffmpeg)
            self.process.setProcessEnvironment(env)
            self.process.start(script_exe, args)
        else:
            self.process.start(sys.executable or "python3", [SCRIPT] + args)

    def _read_output(self):
        if self.process is None or self._closing:
            return
        for stream in (self.process.readAllStandardOutput(),
                       self.process.readAllStandardError()):
            text = bytes(stream).decode("utf-8", "replace")
            for line in text.splitlines():
                if line.startswith("__COMPRESS_PROGRESS__"):
                    # v1.4: real progress from the script — "pct so_far projected"
                    try:
                        _, pct, _so_far, projected = line.split()
                        pct = int(pct)
                        self.progressBar.setRange(0, 100)
                        self.progressBar.setValue(pct)
                        self.statusLabel.setText(
                            f"Compressing… {pct}% — projected "
                            f"{int(projected) / 1_000_000:.1f} MB")
                    except ValueError:
                        pass
                    continue
                if line.startswith("  attempt"):
                    self.statusLabel.setText(line.strip())
                self.logView.append(line)

    def _compress_finished(self, exitCode, exitStatus):
        if self._closing:
            # Window is going away (cancel path) — do not start the
            # next job or touch the UI.
            return
        src, out_path = self.jobs[self._job_index]
        if exitCode == 0 and os.path.isfile(out_path):
            size = os.path.getsize(out_path)
            self._job_results.append((src, out_path, "ok"))
            self.logView.append(f"Saved: {out_path} ({size / 1_000_000:.1f} MB)")
        elif os.path.isfile(out_path):
            # v1.4 bugfix: the script now exits non-zero when the file is
            # still over target (the 1-hour bug). The file exists, so say
            # so, and keep going with the rest of the batch.
            size = os.path.getsize(out_path)
            self._job_results.append((src, out_path, "over"))
            self.logView.append(f"Still over target: {out_path} ({size / 1_000_000:.1f} MB)")
        else:
            self._job_results.append((src, "", "failed"))
            self.logView.append(f"Failed, nothing saved for: {src}")
        self._job_index += 1
        if self._job_index < len(self.jobs):
            self._run_next_job()
        else:
            self._all_jobs_done()

    def _all_jobs_done(self):
        self.isCompressing = False
        self._set_options_enabled(True)
        self.progressBar.setRange(0, 100)
        ok = [r for r in self._job_results if r[2] == "ok"]
        over = [r for r in self._job_results if r[2] == "over"]
        failed = [r for r in self._job_results if r[2] == "failed"]
        n = len(self._job_results)
        if failed or over:
            self.progressBar.setValue(0)
            bits = []
            if ok:
                bits.append(f"{len(ok)} saved")
            if over:
                bits.append(f"{len(over)} still over target")
            if failed:
                bits.append(f"{len(failed)} failed")
            self.statusLabel.setText(f"Done — {', '.join(bits)}. Check the log.")
            # Stay open so the log can be read — same rule as v1.4.
            return
        self.progressBar.setValue(100)
        if n == 1:
            self.statusLabel.setText(
                f"Done — {os.path.basename(self._job_results[0][1])} "
                f"({os.path.getsize(self._job_results[0][1]) / 1_000_000:.1f} MB).")
        else:
            self.statusLabel.setText(f"Done — {n} files saved.")
        # v1.4: only auto-close if the checkbox says so — sometimes
        # he wants to stay and check the logs.
        if self.closeCheck.isChecked():
            self.closeTimer.start(1200)

    # --- update dependencies --------------------------------------------------
    def _update_deps(self):
        # macOS: ffmpeg/ffprobe are bundled inside the .app, so there is
        # nothing to update in place. Report what is bundled and point
        # at the rebuild — build-mac.sh re-bundles the latest Homebrew
        # ffmpeg, which is how a Mac user gets a newer one.
        if IS_MAC:
            self.statusLabel.setText("Bundled dependencies — see the log.")
            self.logView.append("On macOS, ffmpeg is bundled inside the app — there is nothing to update in place.")
            self._log_ffmpeg_version()
            self._log_pillow_version()
            self.logView.append("For a newer ffmpeg, re-run build-mac.sh: it bundles the latest Homebrew ffmpeg.")
            return
        if IS_FROZEN:
            # Windows bundle: ffmpeg.exe is packed inside the app
            # folder, so there is nothing to update in place. Report
            # what is bundled; a newer ffmpeg comes from a fresh build
            # (GitHub Actions rebuilds the whole folder).
            self.statusLabel.setText("Bundled dependencies — see the log.")
            self.logView.append("ffmpeg is bundled inside the app — there is nothing to update in place.")
            self._log_ffmpeg_version()
            self._log_pillow_version()
            self.logView.append("For a newer ffmpeg, grab a fresh build from the GitHub release.")
            return
        if self.updateProcess is not None and self.updateProcess.state() != QProcess.ProcessState.NotRunning:
            return
        self.statusLabel.setText("Updating dependencies…")
        self.logView.append("Updating dependencies (ffmpeg / ffprobe)…")
        self.updateProcess = QProcess(self)
        self.updateProcess.readyReadStandardOutput.connect(self._read_update_output)
        self.updateProcess.readyReadStandardError.connect(self._read_update_output)
        self.updateProcess.finished.connect(self._update_done)
        self.updateProcess.start(UPDATER, [INSTALL_DIR])

    def _read_update_output(self):
        if self.updateProcess is None:
            return
        for stream in (self.updateProcess.readAllStandardOutput(),
                       self.updateProcess.readAllStandardError()):
            text = bytes(stream).decode("utf-8", "replace")
            for line in text.splitlines():
                self.logView.append(line)

    def _update_done(self, code, status):
        self.statusLabel.setText("Dependencies updated." if code == 0 else "Dependency update finished — see the log.")
        self._log_ffmpeg_version()


def extract_files_from_args(argv):
    """Pull file/folder paths out of the command-line arguments, however
    they arrived: plain paths, file:// URLs from a dock/taskbar drop, or
    paths with spaces split across arguments. v1.5: returns a list, and
    folders count — dropping a folder on the taskbar icon launches with
    the folder path, and dropping several files passes several paths."""
    found = []
    for a in argv[1:]:
        p = a.strip().strip("\"'")
        if p.startswith("file://"):
            p = urllib.parse.urlparse(p).path
            p = urllib.parse.unquote(p)
        if p and (os.path.isfile(p) or os.path.isdir(p)):
            found.append(p)
    if found:
        return found
    # Fallback: join everything and look for known media extensions.
    text = " ".join(argv[1:])
    for m in re.finditer(r"([^\s\"']+\.(?:mp4|mkv|mov|webm|avi|m4v|wmv|flv|ts|m2ts|jpg|jpeg|png|webp|bmp|tif|tiff))",
                         text, re.IGNORECASE):
        if os.path.isfile(m.group(1)):
            found.append(m.group(1))
    return found


def _log_launch_args(argv):
    try:
        log_path = os.path.join(INSTALL_DIR, "last-launch.txt")
        with open(log_path, "w") as f:
            for i, a in enumerate(argv):
                f.write(f"arg[{i}]: {a!r}\n")
            f.write("joined: " + " ".join(argv[1:]) + "\n")
    except OSError:
        pass


def main():
    _set_windows_app_id()
    app = CompressorApp(sys.argv)
    app.setApplicationName("Discord Compressor")
    icon = _bundled_icon()
    if icon:
        app.setWindowIcon(QIcon(icon))
    _log_launch_args(sys.argv)
    file_paths = extract_files_from_args(sys.argv)
    win = CompressWindow(file_paths, launch_argv=sys.argv)
    app.set_window(win)
    win.show()
    sys.exit(app.exec())


class CompressorApp(QApplication):
    """QApplication that catches files dropped onto the macOS Dock icon.

    On macOS, dropping files onto the Dock icon does NOT pass them as
    command-line arguments — macOS sends an Apple Event instead, which
    Qt delivers as a QFileOpenEvent, one per file. A plain QApplication
    swallows those, so the app just opened and did nothing (alex's
    report 2026-11-28). This subclass catches them and hands them to
    the window the same way argv files are handled. On Linux and
    Windows no such events arrive, so this is a no-op there — the
    taskbar-icon drop still comes in as argv, as before."""

    def __init__(self, argv):
        super().__init__(argv)
        self.window = None
        self._pending_open_files = []
        # A multi-file drop arrives as one event per file, so wait a
        # beat and deliver them as one batch — the same grouping the
        # argv path gives several files at once.
        self._open_files_timer = QTimer(self)
        self._open_files_timer.setSingleShot(True)
        self._open_files_timer.timeout.connect(self._flush_open_files)

    def set_window(self, window):
        self.window = window
        self._flush_open_files()

    def event(self, ev):
        if ev.type() == QEvent.Type.FileOpen:
            # Duck-typed on purpose (not isinstance): Qt delivers a real
            # QFileOpenEvent on macOS, and this also stays testable with
            # a stand-in event, since QFileOpenEvent cannot be built
            # by hand in PyQt6.
            path = ev.file() if hasattr(ev, "file") else ""
            if path:
                self._pending_open_files.append(path)
                self._open_files_timer.start(300)
            return True
        return super().event(ev)

    def _flush_open_files(self):
        # Events can arrive before the window exists (during startup):
        # keep them until set_window() hands the window over.
        if self.window is None or not self._pending_open_files:
            return
        paths, self._pending_open_files = self._pending_open_files, []
        self.window.handle_open_files(paths)


if __name__ == "__main__":
    main()
