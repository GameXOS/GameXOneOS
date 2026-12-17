#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="$(realpath -m "$1")"
mkdir -p "$out"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
bt="$ANDROID_HOME/build-tools/37.0.0"
jar="$ANDROID_HOME/platforms/android-37.0/android.jar"
if [ ! -s "$jar" ]; then
  jar="$ANDROID_HOME/platforms/android-37/android.jar"
fi
if [ ! -s "$jar" ]; then
  echo "Android 37 SDK android.jar missing" >&2
  ls -1 "$ANDROID_HOME/platforms" >&2
  exit 1
fi
test -x "$bt/aapt2"
echo "Using SDK jar: $jar"
"$bt/aapt2" compile --dir "$here/res" -o "$tmp/res.zip"
"$bt/aapt2" link -I "$jar" --manifest "$here/AndroidManifest.xml" -o "$tmp/base.apk" "$tmp/res.zip"
mkdir -p "$tmp/classes" "$tmp/dex"
javac -source 8 -target 8 -bootclasspath "$jar" -d "$tmp/classes" "$here/Bar.java" "$here/Setup.java"
"$bt/d8" --min-api 33 --lib "$jar" --output "$tmp/dex" $(find "$tmp/classes" -name '*.class')
(cd "$tmp/dex" && zip -q "$tmp/base.apk" classes.dex)
"$bt/zipalign" -f 4 "$tmp/base.apk" "$tmp/aligned.apk"
keytool -genkeypair -keystore "$tmp/key.jks" -storepass android -keypass android -alias gamexos -keyalg RSA -keysize 2048 -validity 3650 -dname 'CN=GameXOS Preview' >/dev/null 2>&1
"$bt/apksigner" sign --ks "$tmp/key.jks" --ks-pass pass:android --key-pass pass:android --out "$out/GameXOSGestures.apk" "$tmp/aligned.apk"
"$bt/apksigner" verify --verbose "$out/GameXOSGestures.apk"
