#!/bin/bash
# Discord Compressor — Linux (KDE/Fedora) installer, v1.5.0.
# Installs the GUI app to ~/.local/share/discord-compressor and adds it
# to the app menu (so you can pin it to the taskbar).
# Run it from EITHER place — this was the v1.3.0 bug, it only worked
# from the project root:
#   ./gui/install.sh        (from the project folder)
#   ./install.sh            (from inside the gui folder)
# Drag a video or a photo (or a whole folder of them) onto the taskbar
# icon and it launches and starts compressing straight away; output is
# discord-<name>.webm / .jpg / .png in ~/Downloads (or whatever save
# folder you picked — that choice is remembered).
set -euo pipefail

# Wherever this script lives is the gui folder; the project root is its
# parent (unless someone flattened the layout, then it is the same dir).
GUI_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$GUI_DIR")"
[[ -f "$GUI_DIR/discord-compress.py" ]] && PROJECT_DIR="$GUI_DIR"
INSTALL_DIR="$HOME/.local/share/discord-compressor"
DESKTOP_DIR="$HOME/.local/share/applications"

fail() { echo "ERROR: $*" >&2; exit 1; }

echo "== Discord Compressor install (Linux) =="
echo "Project: $PROJECT_DIR"
echo "Target:  $INSTALL_DIR"
echo ""

[[ $(uname -m) == "x86_64" ]] || fail "This installer is for x86_64 Linux only."
for tool in python3; do
  command -v "$tool" >/dev/null 2>&1 || fail "$tool not found. Install it and re-run."
done
python3 -c "import PyQt6" 2>/dev/null || fail "PyQt6 not found. Install it (sudo dnf install python3-PyQt6) and re-run."
[[ -f "$GUI_DIR/discord_gui.py" ]] || fail "discord_gui.py is missing from $GUI_DIR."
[[ -f "$PROJECT_DIR/discord-compress.py" ]] || fail "discord-compress.py is missing from $PROJECT_DIR."
[[ -f "$GUI_DIR/update-deps.sh" ]] || fail "update-deps.sh is missing from $GUI_DIR."
[[ -f "$GUI_DIR/icon.png" ]] || fail "icon.png is missing from $GUI_DIR."

if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
  echo "WARNING: ffmpeg/ffprobe not found. Install them first (sudo dnf install ffmpeg, from RPM Fusion),"
  echo "         or use File > Update dependencies in the app once it is installed."
else
  echo "ffmpeg: $(ffmpeg -version 2>/dev/null | head -1)"
fi
if ! python3 -c "import PIL" 2>/dev/null; then
  echo "WARNING: Pillow not found, so photos won't work (videos still will)."
  echo "         Install it with: sudo dnf install python3-pillow"
else
  echo "Pillow: $(python3 -c "import PIL; print(PIL.__version__)" 2>/dev/null)"
fi

echo "Installing to $INSTALL_DIR..."
rm -rf "$INSTALL_DIR"
mkdir -p "$INSTALL_DIR"
cp "$GUI_DIR/discord_gui.py" "$INSTALL_DIR/discord_gui.py"
cp "$PROJECT_DIR/discord-compress.py" "$INSTALL_DIR/discord-compress.py"
cp "$GUI_DIR/update-deps.sh" "$INSTALL_DIR/update-deps.sh"
cp "$GUI_DIR/icon.png" "$INSTALL_DIR/icon.png"
chmod +x "$INSTALL_DIR/discord_gui.py" "$INSTALL_DIR/update-deps.sh" "$INSTALL_DIR/discord-compress.py"

cat > "$INSTALL_DIR/discord-compressor" <<'EOF'
#!/bin/bash
# Discord Compressor launcher — runs the PyQt6 GUI, passing any dropped file along.
exec python3 "$(dirname "$(readlink -f "$0")")/discord_gui.py" "$@"
EOF
chmod +x "$INSTALL_DIR/discord-compressor"

# --- desktop file (app menu + taskbar pin + drag-and-drop) ------------------
# Exec uses %F (multiple files, NOT %f): %f launches once per dropped
# item, %F launches once with everything, like the downloader's %U fix.
# MimeType video/* + image/* tells KDE this app takes videos and photos,
# so dropping one on the taskbar icon offers it instead of KIOExec complaining.
echo "Installing the desktop file..."
mkdir -p "$DESKTOP_DIR"
cat > "$DESKTOP_DIR/discord-compressor.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Discord Compressor
Comment=Fit a video or photo under Discord's 20 MB limit
Exec=python3 $INSTALL_DIR/discord_gui.py %F
Icon=$INSTALL_DIR/icon.png
Terminal=false
Categories=AudioVideo;Video;Graphics;
MimeType=video/mp4;video/x-matroska;video/quicktime;video/webm;video/x-msvideo;video/x-m4v;image/jpeg;image/png;image/webp;image/bmp;image/tiff;
StartupWMClass=Discord Compressor
EOF
chmod +x "$DESKTOP_DIR/discord-compressor.desktop"
grep -q "discord_gui.py %F" "$DESKTOP_DIR/discord-compressor.desktop" || fail "Desktop file is missing %F — not installing a broken shortcut."
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true
fi
if command -v kbuildsycoca6 >/dev/null 2>&1; then
  kbuildsycoca6 2>/dev/null || true
fi
if command -v kbuildsycoca5 >/dev/null 2>&1; then
  kbuildsycoca5 2>/dev/null || true
fi

echo ""
echo "== Done =="
echo "Run it from the app menu (Discord Compressor), or: $INSTALL_DIR/discord-compressor"
echo "IMPORTANT: unpin the old taskbar icon, then pin it again from the"
echo "app menu — the pin caches the shortcut, and re-pinning is what makes"
echo "it use the new one. Then drag a video, a photo, or a whole folder onto"
echo "the icon (or onto the window) to compress it. Output is discord-<name>.webm"
echo "for videos, discord-<name>.jpg for photos (PNG stays PNG) in your save folder."
echo "To uninstall: rm -rf $INSTALL_DIR $DESKTOP_DIR/discord-compressor.desktop"
