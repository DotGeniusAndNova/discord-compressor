#!/bin/bash
# Discord Compressor — update dependencies (ffmpeg / ffprobe, Pillow), v1.5.0.
# Run by the GUI's File > Update dependencies. On Fedora, ffmpeg comes
# from RPM Fusion, so the update is `dnf update ffmpeg`. pkexec prompts
# for the password graphically (polkit, KDE style); if pkexec is not
# there, print the plain command instead of failing silently.
# Pillow (for photos) is only checked, not updated — dnf update
# python3-pillow would do it, and the command is printed if it is missing.
set -u

echo "ffmpeg: $(ffmpeg -version 2>/dev/null | head -1 || echo 'not found')"
echo "ffprobe: $(ffprobe -version 2>/dev/null | head -1 || echo 'not found')"
if python3 -c "import PIL; print('Pillow:', PIL.__version__)" 2>/dev/null; then
  :
else
  echo "Pillow: not found — photos won't work. Install it with: sudo dnf install python3-pillow"
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "ffmpeg is missing. Install it with: sudo dnf install ffmpeg   (from RPM Fusion)"
  exit 1
fi

if command -v pkexec >/dev/null 2>&1; then
  echo "Updating ffmpeg via pkexec dnf update -y ffmpeg …"
  pkexec dnf update -y ffmpeg
  code=$?
  echo "ffmpeg: $(ffmpeg -version 2>/dev/null | head -1 || echo 'not found')"
  if [[ $code -eq 0 ]]; then
    echo "DONE: dependencies are up to date."
  else
    echo "Update exited with code $code. Try in a terminal: sudo dnf update ffmpeg"
  fi
  exit $code
fi

echo "pkexec not found, so I can't ask for your password graphically."
echo "Run this in a terminal instead: sudo dnf update ffmpeg"
exit 2
