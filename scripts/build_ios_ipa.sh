#!/usr/bin/env bash
# Build the standalone TurboSparx iOS IPA for iPhone and iPad.
#
# On macOS it compiles packaging/ios/Sources/main.swift with Xcode command
# line tools. On Linux it cross-compiles packaging/ios/Sources/main.m with
# clang and ld64.lld against an open iPhoneOS SDK, then ad-hoc signs the IPA
# with zsign. The Linux path keeps releases fast when macOS runners are busy.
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

build_with_xcode() {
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
  codesign --verify --strict --verbose=2 "$APP"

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
}

build_on_linux() {
  for tool in clang zip unzip curl git; do
    if ! command -v "$tool" >/dev/null 2>&1; then
      echo "Required tool not found on PATH: $tool" >&2
      exit 1
    fi
  done
  LLD64="$(command -v ld64.lld || true)"
  if [ -z "$LLD64" ]; then
    echo "ld64.lld not found. Install lld first (Ubuntu/Debian: sudo apt-get install -y lld)." >&2
    exit 1
  fi

  SDK="${TURBOSPARX_IOS_SDK:-}"
  if [ -z "$SDK" ]; then
    SDK_CACHE="${TURBOSPARX_IOS_SDK_CACHE:-${RUNNER_TEMP:-${TMPDIR:-/tmp}}/turbosparx-ios-sdk}"
    SDK_REPO="$SDK_CACHE/sdks"
    SDK="$SDK_REPO/iPhoneOS18.6.sdk"
    if [ ! -d "$SDK/System/Library/Frameworks/UIKit.framework" ]; then
      rm -rf "$SDK_REPO"
      mkdir -p "$SDK_CACHE"
      echo "Fetching iPhoneOS 18.6 SDK headers and link stubs..."
      git clone --quiet --depth 1 --filter=blob:none --sparse https://github.com/xybp888/iOS-SDKs.git "$SDK_REPO"
      git -C "$SDK_REPO" sparse-checkout set iPhoneOS18.6.sdk
    fi
  fi
  if [ ! -d "$SDK/System/Library/Frameworks/UIKit.framework" ]; then
    echo "iPhoneOS SDK not found at $SDK." >&2
    exit 1
  fi

  ZSIGN="${TURBOSPARX_ZSIGN:-}"
  if [ -z "$ZSIGN" ]; then
    ZSIGN_CACHE="${TURBOSPARX_ZSIGN_CACHE:-${RUNNER_TEMP:-${TMPDIR:-/tmp}}/turbosparx-zsign}"
    ZSIGN="$ZSIGN_CACHE/zsign"
    if [ ! -x "$ZSIGN" ]; then
      mkdir -p "$ZSIGN_CACHE"
      echo "Fetching zsign ad-hoc signer..."
      curl -fsSL "https://github.com/zhlynn/zsign/releases/download/v1.1.3/zsign-linux-musl-static.tar.gz" | tar -xz -C "$ZSIGN_CACHE"
      if [ -f "$ZSIGN_CACHE/zsign-musl" ]; then
        mv "$ZSIGN_CACHE/zsign-musl" "$ZSIGN"
      fi
      chmod +x "$ZSIGN"
    fi
  fi
  if [ ! -x "$ZSIGN" ]; then
    echo "zsign signer is not available." >&2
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

  echo "Compiling TurboSparx for iOS (arm64) with clang..."
  RESOURCE_DIR="$(clang -print-resource-dir)"
  clang -c \
    -target arm64-apple-ios15.0 -isysroot "$SDK" -nostdinc -isystem "$SDK/usr/include" -isystem "$RESOURCE_DIR/include" \
    -F "$SDK/System/Library/Frameworks" \
    -fno-modules -fno-implicit-modules -fno-implicit-module-maps -fobjc-arc -fblocks -O2 -w \
    -o "$WORK/main.o" "$REPO_ROOT/packaging/ios/Sources/main.m"
  "$LLD64" -arch arm64 -platform_version ios 15.0 15.0 -syslibroot "$SDK" -L "$SDK/usr/lib" \
    -F "$SDK/System/Library/Frameworks" -framework Foundation -framework UIKit -framework WebKit \
    -lobjc -lSystem -o "$APP/TurboSparx" "$WORK/main.o"

  echo "Signing app ad-hoc for sideloading..."
  (cd "$WORK" && zip -qry "$WORK/unsigned.ipa" Payload)
  "$ZSIGN" -a -f -o "$WORK/TurboSparx-$TAG-ios.ipa" "$WORK/unsigned.ipa" >/dev/null

  IPA_LISTING="$(unzip -l "$WORK/TurboSparx-$TAG-ios.ipa")"
  printf '%s\n' "$IPA_LISTING"
  if ! printf '%s\n' "$IPA_LISTING" | grep -q "Payload/TurboSparx.app/TurboSparx$"; then
    echo "IPA verification failed: missing app executable" >&2
    exit 1
  fi
  for asset in Payload/TurboSparx.app/Info.plist Payload/TurboSparx.app/_CodeSignature/CodeResources Payload/TurboSparx.app/www/index.html Payload/TurboSparx.app/www/turbosparx-mobile-bridge.js Payload/TurboSparx.app/www/image.png; do
    if ! printf '%s\n' "$IPA_LISTING" | grep -q " $asset$"; then
      echo "IPA verification failed: missing $asset" >&2
      exit 1
    fi
  done
  if ! printf '%s\n' "$IPA_LISTING" | grep -q " Payload/TurboSparx.app/www/icons/"; then
    echo "IPA verification failed: missing Payload/TurboSparx.app/www/icons/" >&2
    exit 1
  fi
  mkdir -p "$(dirname "$OUTPUT")"
  cp "$WORK/TurboSparx-$TAG-ios.ipa" "$OUTPUT"
}

if command -v xcrun >/dev/null 2>&1; then
  build_with_xcode
elif command -v clang >/dev/null 2>&1; then
  build_on_linux
else
  echo "No iOS build toolchain found. On macOS install Xcode command line tools. On Linux install clang and lld." >&2
  exit 1
fi

echo "Built iOS IPA: $OUTPUT ($(wc -c < "$OUTPUT" | tr -d ' ') bytes)"
