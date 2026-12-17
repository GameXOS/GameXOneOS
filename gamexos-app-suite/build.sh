#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
SDK="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
: "${SDK:?Android SDK required}"
TOOLS="$SDK/build-tools/35.0.0"
JAR="$SDK/platforms/android-35/android.jar"
for tool in aapt2 d8 zipalign apksigner; do test -x "$TOOLS/$tool"; done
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
  mkdir -p "$work/res/drawable"
  cat > "$work/AndroidManifest.xml" <<EOF
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="tr.gamex.apps.$id" android:versionCode="2" android:versionName="0.2">
<uses-sdk android:minSdkVersion="29" android:targetSdkVersion="34"/>
<uses-permission android:name="android.permission.INTERNET"/>
<queries><package android:name="tr.gamex.mobile"/></queries>
<application android:label="$label" android:icon="@drawable/icon" android:theme="@android:style/Theme.Material.Light.NoActionBar" android:allowBackup="false" android:usesCleartextTraffic="false">
<activity android:name="tr.gamex.suite.MainActivity" android:exported="true">
<intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter>
</activity></application></manifest>
EOF
  cat > "$work/res/drawable/icon.xml" <<EOF
<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
<path android:fillColor="#$color" android:pathData="M24,0 H84 Q108,0 108,24 V84 Q108,108 84,108 H24 Q0,108 0,84 V24 Q0,0 24,0 Z"/>
<path android:fillColor="#FFFFFF" android:pathData="$symbol"/>
</vector>
EOF
  cp ../island/res/drawable/gx.xml "$work/res/drawable/icon.xml"
  "$TOOLS/aapt2" compile --dir "$work/res" -o "$work/res.zip"
  "$TOOLS/aapt2" link -I "$JAR" --manifest "$work/AndroidManifest.xml" -o "$work/base.apk" "$work/res.zip"
  (cd build/dex && zip -q "../$id/base.apk" classes*.dex)
  "$TOOLS/zipalign" -f 4 "$work/base.apk" "$work/aligned.apk"
  "$TOOLS/apksigner" sign --ks "$KEY" --ks-key-alias androiddebugkey --ks-pass pass:android --key-pass pass:android --out "build/output/$file-0.1.apk" "$work/aligned.apk"
  "$TOOLS/apksigner" verify --verbose "build/output/$file-0.1.apk"
  "$TOOLS/aapt2" dump badging "build/output/$file-0.1.apk" | grep -F "package: name='tr.gamex.apps.$id'"
done <<'APPS'
photos|GameXOS Fotoğraflar|GameXOS-Photos|FF6B86|M22,26 H86 V82 H22 Z M28,76 H80 L62,49 L49,65 L39,56 Z
files|GameXOS Dosyalar|GameXOS-Files|168BFF|M20,36 H48 L56,44 H88 V80 H20 Z
music|GameXOS Müzik|GameXOS-Music|FA365D|M46,29 L79,23 V70 A11,11 0,1 1,70,59 V42 L55,45 V79 A11,11 0,1 1,46,68 Z
calculator|GameXOS Hesap Makinesi|GameXOS-Calculator|F79A21|M25,22 H83 V86 H25 Z M31,28 V44 H77 V28 Z M32,53 H44 V65 H32 Z M49,53 H61 V65 H49 Z M66,53 H78 V65 H66 Z M32,70 H44 V80 H32 Z M49,70 H61 V80 H49 Z M66,70 H78 V80 H66 Z
notes|GameXOS Notlar|GameXOS-Notes|E7B52C|M25,19 H83 V89 H25 Z M32,38 H76 V44 H32 Z M32,52 H76 V58 H32 Z M32,66 H68 V72 H32 Z
clock|GameXOS Saat|GameXOS-Clock|24262E|M54,19 A35,35 0,1 1,54,89 A35,35 0,1 1,54,19 M50,30 V58 H72 V51 H57 V30 Z
downloads|GameXOS İndirmeler|GameXOS-Downloads|3076EA|M48,21 H60 V55 H75 L54,77 L33,55 H48 Z M25,81 H83 V87 H25 Z
controls|GameXOS Denetim Merkezi|GameXOS-Controls|626775|M23,30 H85 V38 H23 Z M23,50 H85 V58 H23 Z M23,70 H85 V78 H23 Z M35,24 H47 V44 H35 Z M60,44 H72 V64 H60 Z M42,64 H54 V84 H42 Z
browser|GameXOS Tarayıcı|GameXOS-Browser|217BE5|M54,20 A34,34 0,1 1,54,88 A34,34 0,1 1,54,20 M75,33 L60,60 L33,75 L48,48 Z
phone|GameXOS Telefon|GameXOS-Phone|26C768|M29,25 L45,23 L54,43 L43,52 Q49,66 61,70 L70,59 L90,67 L87,82 Q85,90 74,88 Q38,85 24,49 Q20,36 29,25 Z
APPS
test "$(find build/output -name '*.apk' | wc -l)" -eq 10
(cd build/output && sha256sum *.apk > SHA256SUMS)
