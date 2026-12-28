#!/usr/bin/env bash
# Install TurboSparx for the current user on Linux or ChromeOS (Linux container).
set -euo pipefail

SOURCE="${TURBOSPARX_PACKAGE_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
TARGET="$DATA_HOME/turbosparx"
APPS_DIR="$DATA_HOME/applications"

if [ "$SOURCE" != "$TARGET" ]; then
  mkdir -p "$TARGET"
  # Replace only the application files. Saved profiles, API keys, bookwork
  # data and runtime/ stay in place when installing an update.
  rm -rf "$TARGET/app" "$TARGET/launcher" "$TARGET/icons"
  cp -R "$SOURCE/." "$TARGET/"
fi

chmod +x "$TARGET/start-turbosparx.sh" "$TARGET/launcher/unix/start.sh" "$TARGET/launcher/unix/bootstrap.py" 2>/dev/null || true
mkdir -p "$APPS_DIR" "$HOME/Desktop" 2>/dev/null || true

DESKTOP_FILE="$APPS_DIR/turbosparx.desktop"
cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=TurboSparx
Comment=TurboSparx study assistant
Exec=/bin/bash "$TARGET/launcher/unix/start.sh"
Path=$TARGET
Icon=$TARGET/image.png
Terminal=false
Categories=Education;
StartupNotify=true
EOF
chmod +x "$DESKTOP_FILE"
if [ -d "$HOME/Desktop" ]; then
  cp "$DESKTOP_FILE" "$HOME/Desktop/turbosparx.desktop" 2>/dev/null || true
  chmod +x "$HOME/Desktop/turbosparx.desktop" 2>/dev/null || true
fi

echo "TurboSparx installed to $TARGET"
echo "Open TurboSparx from your app launcher, or run:"
echo "  bash \"$TARGET/launcher/unix/start.sh\""
