#!/usr/bin/env bash
# Build the ordinary permission-free GameX Device Tools APK with installed Android SDK.
# No guest image, privileged service, or device modification is performed.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
OUT=${1:?usage: build.sh OUTPUT_DIRECTORY}
mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
SDK=${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}
: "${SDK:?Android SDK is required}"
PLATFORM="$SDK/platforms/android-35/android.jar"
[[ -f "$PLATFORM" ]] || { echo 'Android platform 35 not installed' >&2; exit 1; }
BUILD_TOOLS=$(find "$SDK/build-tools" -mindepth 1 -maxdepth 1 -type d -name '[0-9]*' | sort -V | tail -n1)
for tool in aapt aapt2 d8 zipalign apksigner; do [[ -x "$BUILD_TOOLS/$tool" ]] || { echo "Missing $tool" >&2; exit 1; }; done
for tool in javac java jar zip unzip keytool sha256sum; do command -v "$tool" >/dev/null; done
WORK=$(mktemp -d); trap 'rm -rf -- "$WORK"' EXIT
mkdir "$WORK/host-tests" "$WORK/classes" "$WORK/dex"
javac -source 8 -target 8 -d "$WORK/host-tests" "$ROOT/src/main/java/com/gamexos/devicetools/Diagnostics.java" "$ROOT/tests/DiagnosticsTest.java"
java -cp "$WORK/host-tests" com.gamexos.devicetools.DiagnosticsTest
mapfile -t sources < <(find "$ROOT/src/main/java" -name '*.java' -type f | sort)
javac -source 8 -target 8 -classpath "$PLATFORM" -d "$WORK/classes" "${sources[@]}"
jar cf "$WORK/classes.jar" -C "$WORK/classes" .
"$BUILD_TOOLS/d8" --min-api 26 --lib "$PLATFORM" --output "$WORK/dex" "$WORK/classes.jar"
"$BUILD_TOOLS/aapt2" compile --dir "$ROOT/src/main/res" -o "$WORK/resources.zip"
"$BUILD_TOOLS/aapt2" link -I "$PLATFORM" --manifest "$ROOT/src/main/AndroidManifest.xml" -o "$WORK/base.apk" "$WORK/resources.zip"
(cd "$WORK/dex"; zip -q "$WORK/base.apk" classes*.dex)
"$BUILD_TOOLS/zipalign" -f -p 4 "$WORK/base.apk" "$WORK/aligned.apk"
keytool -genkeypair -noprompt -keystore "$WORK/preview.jks" -storepass android -keypass android -alias preview -keyalg RSA -keysize 2048 -validity 3650 -dname 'CN=GameXOS preview' >/dev/null 2>&1
APK="$WORK/GameXOS-Device-Tools.apk"
"$BUILD_TOOLS/apksigner" sign --ks "$WORK/preview.jks" --ks-pass pass:android --key-pass pass:android --out "$APK" "$WORK/aligned.apk"
"$BUILD_TOOLS/apksigner" verify --verbose "$APK"
"$BUILD_TOOLS/zipalign" -c -p 4 "$APK"
unzip -tq "$APK"
"$BUILD_TOOLS/aapt" dump badging "$APK" > "$WORK/badging.txt"
grep -F "package: name='com.gamexos.devicetools'" "$WORK/badging.txt" || { echo "Device Tools package identity mismatch" >&2; exit 1; }
# No broad permissions or network access in this diagnostic utility.
if "$BUILD_TOOLS/aapt" dump permissions "$APK" | grep -q 'uses-permission:'; then echo 'Unexpected permission' >&2; exit 1; fi
install -m 0644 "$APK" "$OUT/GameXOS-Device-Tools.apk"
(cd "$OUT"; sha256sum GameXOS-Device-Tools.apk > GameXOS-Device-Tools.apk.sha256)
echo 'APK built, signed with a temporary preview key, structurally verified; no hardware execution performed.'
