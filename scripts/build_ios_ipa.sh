#!/usr/bin/env bash
# Build the standalone TurboSparx iOS IPA for iPhone and iPad on macOS with
# Xcode command line tools. The complete TurboSparx web UI is bundled into
# Payload/TurboSparx.app/www so the app runs on-device without a PC.
# Usage: scripts/build_ios_ipa.sh <tag> <output.ipa>
set -euo pipefail

if [ "$#" -ne 2 ]; then
  echo "Usage: $0 <tag> <output.ipa>" >&2
  exit 2
fi

TAG="$1"
OUTPUT="$2"
if ! [[ "$TAG" =~ ^v([0-9]+)\.([0-9]+)\.([0-9]+)(\.([0-9]+))?$ ]]; then
  echo "Tag must look like v1.2.3 or v1.2.3.4 (got: $TAG)" >&2
  exit 2
fi
MAJOR="${BASH_REMATCH[1]}"
MINOR="${BASH_REMATCH[2]}"
PATCH="${BASH_REMATCH[3]}"
BUILD="${BASH_REMATCH[5]:-0}"
VERSION="$MAJOR.$MINOR.$PATCH"
BUILD_NUMBER=$((10#$MAJOR * 1000000 + 10#$MINOR * 10000 + 10#$PATCH * 100 + 10#$BUILD))

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if ! command -v xcrun >/dev/null 2>&1; then
  echo "xcrun not found. Build the iOS IPA on macOS with Xcode command line tools installed." >&2
  exit 1
fi

PYTHON_BIN=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info[0] >= 3 else 1)' >/dev/null 2>&1; then
    PYTHON_BIN="$candidate"
    break
  fi
done
if [ -z "$PYTHON_BIN" ]; then
  echo "Python 3 is required to bundle the standalone TurboSparx web app." >&2
  exit 1
fi

SDK_PATH="$(xcrun --sdk iphoneos --show-sdk-path)"
if [ -z "$SDK_PATH" ] || [ ! -d "$SDK_PATH" ]; then
  echo "iPhoneOS SDK not found. Install Xcode and run: sudo xcode-select -s /Applications/Xcode.app" >&2
  exit 1
fi

WORK="$(mktemp -d "${TMPDIR:-/tmp}/turbosparx-ios.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT
APP="$WORK/Payload/TurboSparx.app"
mkdir -p "$APP" "$APP/www"

echo "Bundling standalone TurboSparx web app..."
"$PYTHON_BIN" "$REPO_ROOT/scripts/build_mobile_bundle.py" "$APP/www"

sed -e "s/__VERSION__/$VERSION/g" -e "s/__BUILD__/$BUILD_NUMBER/g" "$REPO_ROOT/packaging/ios/Info.plist" > "$APP/Info.plist"
cp "$REPO_ROOT/TurboSparx/image.png" "$APP/AppIcon.png"

echo "Compiling TurboSparx for iOS (arm64)..."
xcrun --sdk iphoneos swiftc \
  -target arm64-apple-ios15.0 \
  -sdk "$SDK_PATH" \
  -module-name TurboSparx \
  -framework Foundation -framework UIKit -framework WebKit \
  -Xlinker -rpath -Xlinker /usr/lib/swift \
  -o "$APP/TurboSparx" \
  "$REPO_ROOT/packaging/ios/Sources/main.swift"

echo "Signing app ad-hoc for sideloading..."
codesign --force --sign - --timestamp=none "$APP"
codesign --verify --verbose=2 "$APP" || true

mkdir -p "$(dirname "$OUTPUT")"
rm -f "$WORK/TurboSparx-$TAG-ios.ipa"
(cd "$WORK" && zip -qry "$WORK/TurboSparx-$TAG-ios.ipa" Payload)

IPA_LISTING="$(unzip -l "$WORK/TurboSparx-$TAG-ios.ipa")"
printf '%s\n' "$IPA_LISTING"
if ! printf '%s\n' "$IPA_LISTING" | grep -q "Payload/TurboSparx.app/TurboSparx$"; then
  echo "IPA verification failed: missing app executable" >&2
  exit 1
fi
for asset in Payload/TurboSparx.app/Info.plist Payload/TurboSparx.app/www/index.html Payload/TurboSparx.app/www/turbosparx-mobile-bridge.js Payload/TurboSparx.app/www/image.png; do
  if ! printf '%s\n' "$IPA_LISTING" | grep -q " $asset$"; then
    echo "IPA verification failed: missing $asset" >&2
    exit 1
  fi
done
if ! printf '%s\n' "$IPA_LISTING" | grep -q " Payload/TurboSparx.app/www/icons/"; then
  echo "IPA verification failed: missing Payload/TurboSparx.app/www/icons/" >&2
  exit 1
fi
cp "$WORK/TurboSparx-$TAG-ios.ipa" "$OUTPUT"
echo "Built iOS IPA: $OUTPUT ($(wc -c < "$OUTPUT" | tr -d ' ') bytes)"
