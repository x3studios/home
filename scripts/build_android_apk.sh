#!/usr/bin/env bash
# Build the standalone TurboSparx Android APK for phones and tablets with the
# Android SDK build-tools. The complete TurboSparx web UI is bundled into
# assets/www inside the APK so the app runs on-device without a PC.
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
  BUILD_TOOLS="$(find "$SDK_ROOT/build-tools" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | sort -V | tail -n 1 || true)"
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

WORK="$(mktemp -d "${TMPDIR:-/tmp}/turbosparx-android.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT

mkdir -p "$WORK/src/com/x3studios/turbosparx" "$WORK/res/mipmap" "$WORK/classes" "$WORK/dex" "$WORK/assets/www"
cp "$REPO_ROOT/packaging/android/src/com/x3studios/turbosparx/MainActivity.java" "$WORK/src/com/x3studios/turbosparx/MainActivity.java"
cp "$REPO_ROOT/TurboSparx/image.png" "$WORK/res/mipmap/ic_launcher.png"
sed -e "s/__VERSION_CODE__/$VERSION_CODE/g" -e "s/__VERSION__/$VERSION/g" \
  "$REPO_ROOT/packaging/android/AndroidManifest.xml" > "$WORK/AndroidManifest.xml"

echo "Bundling standalone TurboSparx web app..."
"$PYTHON_BIN" "$REPO_ROOT/scripts/build_mobile_bundle.py" "$WORK/assets/www"

echo "Compiling Android resources..."
"$BUILD_TOOLS/aapt2" compile --dir "$WORK/res" -o "$WORK/compiled-res.zip"

echo "Compiling Java sources..."
javac -source 8 -target 8 -Xlint:-options -encoding UTF-8 \
  -bootclasspath "$ANDROID_JAR" -d "$WORK/classes" \
  "$WORK/src/com/x3studios/turbosparx/MainActivity.java"

echo "Dexing classes..."
CLASS_FILES=()
while IFS= read -r class_file; do
  CLASS_FILES+=("$class_file")
done < <(find "$WORK/classes" -name '*.class' | sort)
if [ "${#CLASS_FILES[@]}" -eq 0 ]; then
  echo "No compiled Java classes found under $WORK/classes." >&2
  exit 1
fi
"$BUILD_TOOLS/d8" --release --min-api 24 --lib "$ANDROID_JAR" \
  --output "$WORK/dex" "${CLASS_FILES[@]}"

echo "Linking APK resources and bundled assets..."
"$BUILD_TOOLS/aapt2" link -o "$WORK/base.apk" -I "$ANDROID_JAR" \
  --manifest "$WORK/AndroidManifest.xml" -R "$WORK/compiled-res.zip" \
  -A "$WORK/assets" --auto-add-overlay

cp "$WORK/base.apk" "$WORK/unsigned.apk"
(cd "$WORK/dex" && zip -q -X "$WORK/unsigned.apk" classes.dex)

echo "Aligning and signing APK..."
"$BUILD_TOOLS/zipalign" -f -p 4 "$WORK/unsigned.apk" "$WORK/aligned.apk"
# Never sign an upgrade with an ephemeral key.
: "${ANDROID_KEYSTORE_BASE64:?Configure the persistent Android release keystore}"
: "${ANDROID_KEY_ALIAS:?Configure the signing alias}"
: "${ANDROID_STORE_PASSWORD:?Configure the keystore password}"
export ANDROID_KEY_PASSWORD="${ANDROID_KEY_PASSWORD:-$ANDROID_STORE_PASSWORD}"
umask 077
printf '%s' "$ANDROID_KEYSTORE_BASE64" | base64 --decode > "$WORK/release.keystore"
unset ANDROID_KEYSTORE_BASE64
"$BUILD_TOOLS/apksigner" sign --ks "$WORK/release.keystore" \
  --ks-pass env:ANDROID_STORE_PASSWORD --key-pass env:ANDROID_KEY_PASSWORD --ks-key-alias "$ANDROID_KEY_ALIAS" \
  --min-sdk-version 24 --out "$WORK/TurboSparx-$TAG-android.apk" "$WORK/aligned.apk"
"$BUILD_TOOLS/apksigner" verify --verbose --print-certs "$WORK/TurboSparx-$TAG-android.apk"
"$BUILD_TOOLS/aapt2" dump badging "$WORK/TurboSparx-$TAG-android.apk" | sed -n '1,5p'

echo "Verifying bundled mobile app assets in APK..."
APK_LISTING="$(unzip -l "$WORK/TurboSparx-$TAG-android.apk")"
for entry in classes.dex assets/www/index.html assets/www/turbosparx-mobile-bridge.js assets/www/image.png; do
  if ! printf '%s\n' "$APK_LISTING" | grep -q " $entry$"; then
    echo "APK verification failed: missing $entry" >&2
    exit 1
  fi
done
if ! printf '%s\n' "$APK_LISTING" | grep -q " assets/www/icons/"; then
  echo "APK verification failed: missing assets/www/icons/" >&2
  exit 1
fi

mkdir -p "$(dirname "$OUTPUT")"
cp "$WORK/TurboSparx-$TAG-android.apk" "$OUTPUT"
echo "Built Android APK: $OUTPUT ($(wc -c < "$OUTPUT") bytes)"
