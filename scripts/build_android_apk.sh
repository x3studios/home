#!/usr/bin/env bash
# Build the TurboSparx Android companion APK with the Android SDK build-tools.
# Usage: scripts/build_android_apk.sh <tag> <output.apk>
set -euo pipefail

if [ "$#" -ne 2 ]; then
  echo "Usage: $0 <tag> <output.apk>" >&2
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
VERSION="${TAG#v}"
VERSION_CODE=$((10#$MAJOR * 1000000 + 10#$MINOR * 10000 + 10#$PATCH * 100 + 10#$BUILD))

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SDK_ROOT="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
if [ -z "$SDK_ROOT" ] || [ ! -d "$SDK_ROOT" ]; then
  for candidate in "$HOME/Android/Sdk" "$HOME/android-sdk" /usr/local/lib/android/sdk /opt/android-sdk; do
    if [ -d "$candidate" ]; then SDK_ROOT="$candidate"; break; fi
  done
fi
if [ -z "$SDK_ROOT" ] || [ ! -d "$SDK_ROOT" ]; then
  echo "Android SDK not found. Set ANDROID_HOME or ANDROID_SDK_ROOT." >&2
  exit 1
fi

BUILD_TOOLS="${ANDROID_BUILD_TOOLS:-}"
if [ -z "$BUILD_TOOLS" ]; then
  BUILD_TOOLS="$(find "$SDK_ROOT/build-tools" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | sort -V | tail -n 1)"
fi
if [ -z "$BUILD_TOOLS" ] || [ ! -d "$BUILD_TOOLS" ]; then
  echo "Android build-tools not found under $SDK_ROOT/build-tools." >&2
  exit 1
fi

ANDROID_JAR="${ANDROID_JAR:-}"
if [ -z "$ANDROID_JAR" ]; then
  for candidate in "$SDK_ROOT/platforms/android-34/android.jar" $(find "$SDK_ROOT/platforms" -mindepth 2 -maxdepth 2 -name android.jar 2>/dev/null | sort -V -r); do
    if [ -f "$candidate" ]; then ANDROID_JAR="$candidate"; break; fi
  done
fi
if [ -z "$ANDROID_JAR" ] || [ ! -f "$ANDROID_JAR" ]; then
  echo "Android platform android.jar not found under $SDK_ROOT/platforms." >&2
  exit 1
fi

for tool in java javac keytool zip unzip; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "Required tool not found on PATH: $tool" >&2
    exit 1
  fi
done
for tool in aapt2 d8 apksigner zipalign; do
  if [ ! -x "$BUILD_TOOLS/$tool" ]; then
    echo "Required Android build-tool not found: $BUILD_TOOLS/$tool" >&2
    exit 1
  fi
done

WORK="$(mktemp -d "${TMPDIR:-/tmp}/turbosparx-android.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT

mkdir -p "$WORK/src/com/x3studios/turbosparx" "$WORK/res/mipmap" "$WORK/classes" "$WORK/dex"
cp "$REPO_ROOT/packaging/android/src/com/x3studios/turbosparx/MainActivity.java" "$WORK/src/com/x3studios/turbosparx/MainActivity.java"
cp "$REPO_ROOT/TurboSparx/image.png" "$WORK/res/mipmap/ic_launcher.png"
sed -e "s/__VERSION_CODE__/$VERSION_CODE/g" -e "s/__VERSION__/$VERSION/g" \
  "$REPO_ROOT/packaging/android/AndroidManifest.xml" > "$WORK/AndroidManifest.xml"

echo "Compiling Android resources..."
"$BUILD_TOOLS/aapt2" compile --dir "$WORK/res" -o "$WORK/compiled-res.zip"

echo "Compiling Java sources..."
javac -source 8 -target 8 -Xlint:-options -encoding UTF-8 \
  -bootclasspath "$ANDROID_JAR" -d "$WORK/classes" \
  "$WORK/src/com/x3studios/turbosparx/MainActivity.java"

echo "Dexing classes..."
"$BUILD_TOOLS/d8" --release --min-api 24 --lib "$ANDROID_JAR" \
  --output "$WORK/dex" "$WORK/classes/com/x3studios/turbosparx/MainActivity.class"

echo "Linking APK resources..."
"$BUILD_TOOLS/aapt2" link -o "$WORK/base.apk" -I "$ANDROID_JAR" \
  --manifest "$WORK/AndroidManifest.xml" -R "$WORK/compiled-res.zip" --auto-add-overlay

cp "$WORK/base.apk" "$WORK/unsigned.apk"
(cd "$WORK/dex" && zip -q -X "$WORK/unsigned.apk" classes.dex)

echo "Aligning and signing APK..."
"$BUILD_TOOLS/zipalign" -f -p 4 "$WORK/unsigned.apk" "$WORK/aligned.apk"
keytool -genkeypair -keystore "$WORK/debug.keystore" -storetype PKCS12 \
  -storepass android -keypass android -alias androiddebugkey \
  -keyalg RSA -keysize 2048 -validity 10000 \
  -dname "CN=TurboSparx, OU=Mobile, O=x3studios, L=London, C=GB" >/dev/null 2>&1
"$BUILD_TOOLS/apksigner" sign --ks "$WORK/debug.keystore" \
  --ks-pass pass:android --key-pass pass:android --ks-key-alias androiddebugkey \
  --min-sdk-version 24 --out "$WORK/TurboSparx-$TAG-android.apk" "$WORK/aligned.apk"
"$BUILD_TOOLS/apksigner" verify --verbose --print-certs "$WORK/TurboSparx-$TAG-android.apk"
"$BUILD_TOOLS/aapt2" dump badging "$WORK/TurboSparx-$TAG-android.apk" | head -n 5

mkdir -p "$(dirname "$OUTPUT")"
cp "$WORK/TurboSparx-$TAG-android.apk" "$OUTPUT"
echo "Built Android APK: $OUTPUT ($(wc -c < "$OUTPUT") bytes)"
