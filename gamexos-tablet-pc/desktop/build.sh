#!/usr/bin/env bash
# SDK-only build: compile, align, locally sign and verify an actual preview APK.
# Output: GameXOS-PC-Desktop.apk and GameXOS-PC-Desktop.apk.sha256.
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
out="${1:-$here/out}"
mkdir -p "$out"
out="$(cd -- "$out" && pwd)"
sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
test -n "$sdk" || { echo "ANDROID_HOME or ANDROID_SDK_ROOT is required." >&2; exit 1; }

# Android 35 is the compilation baseline. A newer installed platform is OK;
# target SDK remains 35 as declared in the manifest.
if [[ -f "$sdk/platforms/android-35/android.jar" ]]; then
  platform="$sdk/platforms/android-35/android.jar"
else
  platform=""
  while IFS= read -r folder; do
    version="${folder##*/android-}"
    if [[ "$version" =~ ^[0-9]+$ ]] && (( 10#$version >= 35 )) && [[ -f "$folder/android.jar" ]]; then
      platform="$folder/android.jar"; break
    fi
  done < <(find "$sdk/platforms" -maxdepth 1 -type d -name 'android-*' -print | sort -Vr)
fi
test -f "$platform" || { echo "Install an Android SDK platform 35+." >&2; exit 1; }

bt=""
while IFS= read -r folder; do
  if [[ -x "$folder/aapt" && -x "$folder/aapt2" && -x "$folder/d8" && -x "$folder/zipalign" && -x "$folder/apksigner" ]]; then
    v="${folder##*/}"; major="${v%%.*}"
    if [[ "$major" =~ ^[0-9]+$ ]] && (( 10#$major >= 35 )); then
      bt="$folder"; break
    fi
  fi
done < <(find "$sdk/build-tools" -maxdepth 1 -mindepth 1 -type d -print | sort -Vr)
test -n "$bt" || { echo "Install Android build-tools 35+." >&2; exit 1; }

for tool in javac jar keytool zip unzip sha256sum; do
  command -v "$tool" >/dev/null || { echo "Missing required tool: $tool" >&2; exit 1; }
done

work="$(mktemp -d)"
cleanup() { rm -rf -- "$work"; }
trap cleanup EXIT
mkdir -p "$work/generated" "$work/classes" "$work/dex"

"$bt/aapt2" compile --dir "$here/src/main/res" -o "$work/resources.zip"
"$bt/aapt2" link -I "$platform" --manifest "$here/src/main/AndroidManifest.xml" \
  --java "$work/generated" --min-sdk-version 26 --target-sdk-version 35 \
  -o "$work/unsigned.apk" "$work/resources.zip"

mapfile -d '' -t java_sources < <(find "$here/src/main/java" "$work/generated" -type f -name '*.java' -print0)
test "${#java_sources[@]}" -ge 3 || { echo "Missing generated resource class or source files." >&2; exit 1; }
javac -encoding UTF-8 -source 8 -target 8 -classpath "$platform" -d "$work/classes" "${java_sources[@]}"
jar cf "$work/classes.jar" -C "$work/classes" .
"$bt/d8" --release --min-api 26 --lib "$platform" --output "$work/dex" "$work/classes.jar"
test -s "$work/dex/classes.dex"
(
  cd "$work/dex"
  zip -q -j "$work/unsigned.apk" classes*.dex
)
"$bt/zipalign" -f -p 4 "$work/unsigned.apk" "$work/aligned.apk"

# Preview-only signing: ephemeral debug key, never written into outputs.
# A caller may use an existing *local debug* keystore for update continuity.
keystore="${GAMEXOS_DEBUG_KEYSTORE:-$work/debug.keystore}"
if [[ ! -f "$keystore" ]]; then
  if [[ -n "${GAMEXOS_DEBUG_KEYSTORE:-}" ]]; then
    echo "Specified debug keystore is missing." >&2; exit 1
  fi
  keytool -genkeypair -keystore "$keystore" -storepass android -keypass android \
    -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 \
    -dname "CN=GameXOS Preview,O=GameXOS Desktop,C=US" >/dev/null
fi
"$bt/apksigner" sign --ks "$keystore" --ks-key-alias androiddebugkey \
  --ks-pass pass:android --key-pass pass:android \
  --out "$work/GameXOS-PC-Desktop.apk" "$work/aligned.apk"
"$bt/apksigner" verify --verbose "$work/GameXOS-PC-Desktop.apk"
"$bt/zipalign" -c -p 4 "$work/GameXOS-PC-Desktop.apk"
unzip -tq "$work/GameXOS-PC-Desktop.apk"
"$bt/aapt" dump badging "$work/GameXOS-PC-Desktop.apk" > "$work/badging.txt"
# Use the legacy aapt badging format consistently and record actual fields.
grep -E '^(package:|launchable-activity:|sdkVersion:|minSdkVersion:|targetSdkVersion:|uses-permission)' "$work/badging.txt" || true
require_badging() { grep -Eq "$1" "$work/badging.txt" || { echo "APK manifest validation failed: $2" >&2; exit 1; }; }
require_badging "^package: name='com.gamexos.desktop'" 'package name'
# Some aapt versions omit optional badging records for HOME-capable apps.
# Verify the binary manifest itself as a second source instead of accepting a missing check.
"$bt/aapt" dump xmltree "$work/GameXOS-PC-Desktop.apk" AndroidManifest.xml > "$work/manifest.txt"
if ! grep -Eq "^launchable-activity: name='com.gamexos.desktop.DesktopActivity'" "$work/badging.txt"; then
  grep -Eq 'android:name.*="(com\.gamexos\.desktop)?\.DesktopActivity"' "$work/manifest.txt" &&
  grep -q 'android.intent.action.MAIN' "$work/manifest.txt" &&
  grep -q 'android.intent.category.LAUNCHER' "$work/manifest.txt" || { echo 'Launcher activity absent in binary manifest' >&2; exit 1; }
fi
if ! grep -Eq "^(minSdkVersion|sdkVersion):'26'" "$work/badging.txt"; then
  grep -Eq 'android:minSdkVersion.*(0x1a|=26)' "$work/manifest.txt" || { echo 'Minimum SDK 26 not verified' >&2; exit 1; }
fi
if ! grep -Eq "^targetSdkVersion:'35'" "$work/badging.txt"; then
  grep -Eq 'android:targetSdkVersion.*(0x23|=35)' "$work/manifest.txt" || { echo 'Target SDK 35 not verified' >&2; exit 1; }
fi
# No Android permissions, just package visibility queries.
if grep -q '^uses-permission' "$work/badging.txt"; then
  echo "Unexpected Android permission in preview manifest." >&2; exit 1
fi
mv -f "$work/GameXOS-PC-Desktop.apk" "$out/GameXOS-PC-Desktop.apk"
(
  cd "$out"
  sha256sum GameXOS-PC-Desktop.apk > GameXOS-PC-Desktop.apk.sha256
  sha256sum -c GameXOS-PC-Desktop.apk.sha256
)
echo "Verified desktop preview APK: $out/GameXOS-PC-Desktop.apk"
