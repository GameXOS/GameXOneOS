#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
SDK="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
: "${SDK:?Android SDK required}"
TOOLS="$(find "$SDK/build-tools" -mindepth 1 -maxdepth 1 -type d -name '[0-9]*' | sort -V | tail -1)"
JAR="$SDK/platforms/android-35/android.jar"
for tool in aapt aapt2 d8 zipalign apksigner; do test -x "$TOOLS/$tool"; done
test -f "$JAR"
rm -rf build
mkdir -p build/classes build/dex build/output
if [ -n "${ECJ:-}" ]; then compiler=(java -jar "$ECJ" -8 -proc:none); else compiler=(javac -encoding UTF-8 -source 8 -target 8); fi
"${compiler[@]}" -classpath "$JAR" -d build/classes src/tr/gamex/suite/MainActivity.java
find build/classes -name '*.class' -print0 | xargs -0 "$TOOLS/d8" --min-api 29 --lib "$JAR" --output build/dex
KEY="${GAMEXOS_KEYSTORE:-$HOME/.android/debug.keystore}"
mkdir -p "$(dirname "$KEY")"
if [[ ! -f "$KEY" ]]; then
  keytool -genkeypair -keystore "$KEY" -storepass android -keypass android -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 -dname 'CN=Android Debug,O=Android,C=US'
fi
while IFS='|' read -r id label file color symbol; do
  work="build/$id"
  mkdir -p "$work/res/drawable" "$work/res/mipmap-anydpi-v26"
  permission=""
  if [[ "$id" == downloads ]]; then permission='<uses-permission android:name="android.permission.INTERNET"/>'; fi
  cat > "$work/AndroidManifest.xml" <<EOF
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="tr.gamex.apps.$id" android:versionCode="3" android:versionName="0.3">
<uses-sdk android:minSdkVersion="29" android:targetSdkVersion="34"/>
$permission
<queries><package android:name="tr.gamex.mobile"/></queries>
<application android:label="$label" android:icon="@mipmap/icon" android:theme="@android:style/Theme.Material.Light.NoActionBar" android:allowBackup="false" android:usesCleartextTraffic="false">
<activity android:name="tr.gamex.suite.MainActivity" android:exported="true" android:resizeableActivity="true">
<intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter>
</activity></application></manifest>
EOF
  # Original adaptive icon backgrounds and distinct foreground glyphs. Never replace
  # the per-app resource with the shared brand logo.
  cat > "$work/res/drawable/icon_bg.xml" <<EOF
<vector xmlns:android="http://schemas.android.com/apk/res/android" xmlns:aapt="http://schemas.android.com/aapt" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
<path android:pathData="M0,0H108V108H0Z"><aapt:attr name="android:fillColor"><gradient android:startX="6" android:startY="0" android:endX="108" android:endY="108" android:startColor="#$color" android:endColor="#132139" android:type="linear"/></aapt:attr></path>
<path android:fillColor="#30FFFFFF" android:pathData="M0,0H108V24Q60,6 0,38Z"/>
</vector>
EOF
  cat > "$work/res/drawable/icon_fg.xml" <<EOF
<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
<path android:strokeColor="#ECFAFF" android:strokeWidth="4" android:strokeLineJoin="round" android:strokeLineCap="round" android:fillColor="#00000000" android:pathData="$symbol"/>
<path android:strokeColor="#A8F3DE" android:strokeWidth="2" android:strokeLineCap="round" android:pathData="M45,83H63" android:fillColor="#00000000"/>
</vector>
EOF
  cat > "$work/res/mipmap-anydpi-v26/icon.xml" <<EOF
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android"><background android:drawable="@drawable/icon_bg"/><foreground android:drawable="@drawable/icon_fg"/></adaptive-icon>
EOF
  "$TOOLS/aapt2" compile --dir "$work/res" -o "$work/res.zip"
  "$TOOLS/aapt2" link -I "$JAR" --manifest "$work/AndroidManifest.xml" -o "$work/base.apk" "$work/res.zip"
  (cd build/dex && zip -q "../$id/base.apk" classes*.dex)
  "$TOOLS/zipalign" -f -p 4 "$work/base.apk" "$work/aligned.apk"
  "$TOOLS/apksigner" sign --ks "$KEY" --ks-key-alias androiddebugkey --ks-pass pass:android --key-pass pass:android --out "build/output/$file-${GAMEXOS_SUITE_SUFFIX:-0.1}.apk" "$work/aligned.apk"
  "$TOOLS/apksigner" verify --verbose "build/output/$file-${GAMEXOS_SUITE_SUFFIX:-0.1}.apk"
    "$TOOLS/aapt" dump badging "build/output/$file-${GAMEXOS_SUITE_SUFFIX:-0.1}.apk" > "$work/badging.txt"
  grep -F "package: name='tr.gamex.apps.$id' versionCode='3' versionName='0.3'" "$work/badging.txt"
  "$TOOLS/zipalign" -c -p 4 "build/output/$file-${GAMEXOS_SUITE_SUFFIX:-0.1}.apk"
  unzip -tq "build/output/$file-${GAMEXOS_SUITE_SUFFIX:-0.1}.apk"
done <<'APPS'
photos|GameXOS Fotoğraflar|GameXOS-Photos|C65C89|M34,38H74V70H34Z M40,64L50,54L58,62L68,50L74,60 M63,44A3,3 0,1 1,63,50A3,3 0,1 1,63,44
files|GameXOS Dosyalar|GameXOS-Files|427FC7|M32,43V36H49L56,43H76V72H32Z M32,48H76
music|GameXOS Müzik|GameXOS-Music|A653C2|M48,65V37L71,32V61 M48,65A7,7 0,1 1,34,65A7,7 0,1 1,48,65 M71,61A7,7 0,1 1,57,61A7,7 0,1 1,71,61
calculator|GameXOS Hesap Makinesi|GameXOS-Calculator|C88647|M37,32H71V76H37Z M43,39H65V49H43Z M45,58H48 M58,58H61 M45,67H48 M58,67H61
notes|GameXOS Notlar|GameXOS-Notes|BA9B42|M36,33H70V75H36Z M43,44H63 M43,54H63 M43,64H56
clock|GameXOS Saat|GameXOS-Clock|56658C|M54,31A23,23 0,1 1,54,77A23,23 0,1 1,54,31 M54,40V54L66,61
downloads|GameXOS İndirmeler|GameXOS-Downloads|517FC7|M54,33V62 M43,51L54,62L65,51 M34,65V74H74V65
controls|GameXOS Denetim Merkezi|GameXOS-Controls|557F84|M33,40H75 M33,54H75 M33,68H75 M45,34V46 M63,48V60 M48,62V74
browser|GameXOS Tarayıcı|GameXOS-Browser|427BBA|M54,31A23,23 0,1 1,54,77A23,23 0,1 1,54,31 M66,42L59,59L42,66L49,49Z
phone|GameXOS Telefon|GameXOS-Phone|4AA784|M37,35L46,33L52,47L46,53Q50,63 60,65L66,59L77,66L74,75Q71,78 65,76Q40,69 33,43Z
APPS
test "$(find build/output -name '*.apk' | wc -l)" -eq 10
(cd build/output && sha256sum *.apk > SHA256SUMS)
