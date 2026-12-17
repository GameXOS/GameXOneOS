#!/usr/bin/env bash
set -euo pipefail
BASE="$(cd "$(dirname "$0")" && pwd)"
ARCHIVE="$(realpath "${1:?Path to verified GameXOS review-v2 ZIP required}")"
WORK="$(realpath -m "${2:?New work directory required}")"
OUT="$(realpath -m "${3:?Output directory required}")"
mkdir -p "$WORK" "$OUT"
test "$WORK" != "$OUT"
test ! -e "$WORK/aosp/.repo"
for c in repo git java python3 unzip sha256sum gzip e2fsck debugfs df; do command -v "$c" >/dev/null; done
test "$(df -PB1 "$WORK" | awk 'NR==2{print $4}')" -ge 400000000000 || { echo "Need >=400 GB free for AOSP."; exit 1; }
echo "1416fdf239dcbc1a61ebedfa302e4c5c5c7e619bd6e61a83d620de3e6219b0a0  $ARCHIVE" | sha256sum -c -
unzip -q "$ARCHIVE" -d "$WORK/review"
PKG="$WORK/review/GameXOS-A37-Android17-build"
(cd "$PKG/inputs" && sha256sum -c SHA256SUMS)
SDK="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
: "${SDK:?Install the SDK required by the supplied ZFL project}"
SIGNER="$(find "$SDK/build-tools" -name apksigner -type f | sort -V | tail -1)"
test -x "$SIGNER"
mkdir -p "$WORK/launcher" "$WORK/aosp"
unzip -q "$PKG/inputs/GameXOS-ZFL-Launcher-0.3.1-source.zip" -d "$WORK/launcher"
ZFL="$WORK/launcher/GameXOS-ZFL-Launcher-0.3.1"
python3 "$PKG/scripts/prepare_launcher.py" "$ZFL"
# Debug-signed candidate only; no OneOS host APK.
(cd "$ZFL" && bash gradlew --no-daemon :app:assembleDebug)
ZAPK="$ZFL/app/build/outputs/apk/debug/app-debug.apk"
test -s "$ZAPK"
"$SIGNER" verify --verbose "$ZAPK"
for apk in "$PKG/inputs/GameXOS-Settings-0.6.apk" "$PKG/inputs/companion/"*.apk; do
  "$SIGNER" verify --verbose "$apk"
done
cd "$WORK/aosp"
repo init --partial-clone --no-use-superproject -u https://android.googlesource.com/platform/manifest -b android17-qpr2-release
repo sync -c -j"${SYNC_JOBS:-8}"
repo manifest -r -o "$OUT/aosp-manifest.xml"
python3 "$PKG/scripts/install_aosp_overlay.py" "$WORK/aosp" "$PKG/inputs" "$ZAPK"
set +u
source build/envsetup.sh
lunch "${GSI_LUNCH:-gsi_arm64-aosp_current-userdebug}"
m -j"${BUILD_JOBS:-8}" systemimage BOARD_SYSTEMIMAGE_FILE_SYSTEM_TYPE=ext4 TARGET_USERIMAGES_SPARSE_EXT_DISABLED=true
set -u
IMG="${ANDROID_PRODUCT_OUT:?}/system.img"
test -s "$IMG"
python3 "$PKG/scripts/verify_image.py" "$IMG"
# Record the raw hash and size before compressing; verify compressed contents.
RAW_HASH="$(sha256sum "$IMG" | awk '{print $1}')"
RAW_SIZE="$(stat -c %s "$IMG")"
gzip -n -c "$IMG" > "$OUT/GameXOS.img.gz.tmp"
gzip -t "$OUT/GameXOS.img.gz.tmp"
test "$(gzip -dc "$OUT/GameXOS.img.gz.tmp" | sha256sum | awk '{print $1}')" = "$RAW_HASH"
mv "$OUT/GameXOS.img.gz.tmp" "$OUT/GameXOS.img.gz"
(cd "$OUT" && sha256sum GameXOS.img.gz > SHA256SUMS)
printf '%s\n' "raw_sha256=$RAW_HASH" "raw_bytes=$RAW_SIZE" "gzip_bytes=$(stat -c %s "$OUT/GameXOS.img.gz")" "runtime_tested=false" "catalog_registered=false" > "$OUT/image-info.txt"
echo 'Validated ext4 image candidate; runtime integration and catalog review still required.'
