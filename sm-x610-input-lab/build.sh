#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sdk="${ANDROID_HOME:?Android SDK is required}"
test -f "$sdk/platforms/android-35/android.jar" || sdkmanager 'platforms;android-35'
jar="$sdk/platforms/android-35/android.jar"
bt="$(find "$sdk/build-tools" -mindepth 1 -maxdepth 1 -type d -name '[0-9]*' | sort -V | tail -1)"
test -x "$bt/aapt2" && test -x "$bt/d8" && test -x "$bt/apksigner"
ndk="${ANDROID_NDK_LATEST_HOME:-}"
if [ ! -f "$ndk/source.properties" ]; then
  ndk="$(find "$sdk/ndk" -mindepth 1 -maxdepth 1 -type d -name '[0-9]*' | sort -V | tail -1)"
fi
test -f "$ndk/source.properties"
cat "$ndk/source.properties"
toolchain="$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
core="../oneos-pc/porting/input"
mkdir -p out
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/classes" "$tmp/dex" "$tmp/package/lib/arm64-v8a" "$tmp/package/lib/x86_64"
cc -std=c11 -Wall -Wextra -Werror -pedantic -fsanitize=undefined \
  "$core/x610_hid.c" "$core/x610_mt.c" "$core/test_input.c" -o "$tmp/core-test"
"$tmp/core-test"
for abi in arm64-v8a x86_64; do
  case "$abi" in arm64-v8a) target=aarch64-linux-android26;; x86_64) target=x86_64-linux-android26;; esac
  "$toolchain/clang" --target="$target" -std=c11 -Wall -Wextra -Werror -O2 -fPIC -shared \
    -Wl,-z,max-page-size=16384 -Wl,--no-undefined -I"$core" \
    native.c "$core/x610_hid.c" -o "$tmp/package/lib/$abi/libx610input.so"
  "$toolchain/llvm-readelf" -h "$tmp/package/lib/$abi/libx610input.so"
  "$toolchain/llvm-readelf" -Ws "$tmp/package/lib/$abi/libx610input.so" | grep -F 'Java_tr_gamexos_x610inputlab_LabActivity_touchCore'
done
"$toolchain/llvm-readelf" -h "$tmp/package/lib/arm64-v8a/libx610input.so" | grep -F AArch64
"$toolchain/llvm-readelf" -h "$tmp/package/lib/x86_64/libx610input.so" | grep -F 'Advanced Micro Devices X86-64'
javac -encoding UTF-8 --release 11 -classpath "$jar" -d "$tmp/classes" LabActivity.java
jar cf "$tmp/app.jar" -C "$tmp/classes" .
"$bt/d8" --lib "$jar" --min-api 26 --output "$tmp/dex" "$tmp/app.jar"
"$bt/aapt2" link -I "$jar" --manifest AndroidManifest.xml -o "$tmp/base.apk"
(cd "$tmp/dex"; zip -q "$tmp/base.apk" classes.dex)
(cd "$tmp/package"; zip -q -r "$tmp/base.apk" lib)
"$bt/zipalign" -f 4 "$tmp/base.apk" "$tmp/aligned.apk"
keytool -genkeypair -keystore "$tmp/lab.jks" -keyalg RSA -alias lab -validity 3650 -dname 'CN=GameXOS Input Lab' -storepass android -keypass android
apk=out/GameXOS-SM-X610-Input-Lab-0.1.apk
"$bt/apksigner" sign --ks "$tmp/lab.jks" --ks-pass pass:android --out "$apk" "$tmp/aligned.apk"
"$bt/apksigner" verify --verbose "$apk"
"$bt/aapt" dump permissions "$apk" > "$tmp/permissions.txt"
cat "$tmp/permissions.txt"
if grep -q 'uses-permission' "$tmp/permissions.txt"; then echo 'Unexpected permissions'; exit 1; fi
unzip -tq "$apk"
unzip -Z1 "$apk" > "$tmp/files"
grep -Fx 'lib/arm64-v8a/libx610input.so' "$tmp/files"
grep -Fx 'lib/x86_64/libx610input.so' "$tmp/files"
(cd out; sha256sum GameXOS-SM-X610-Input-Lab-0.1.apk > SHA256SUMS)
echo 'APK build/signature and embedded native cores verified; physical Windows dualboot NOT tested.'
