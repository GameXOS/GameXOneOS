#!/usr/bin/env bash
set -euo pipefail
mkdir -p image-input island/payload out
base=https://github.com/GameXOS/OneiOS/releases/download/gamexos-system-a37-3
for f in GameXOS-preview.img.gz image-info.txt SHA256SUMS; do
  curl -fLsS --retry 3 "$base/$f" -o "image-input/$f"
done
echo '741ff8f20d5e10632f86ab029107668f10aa1b2ffe063b9b4e16196f981432b6  image-input/GameXOS-preview.img.gz' | sha256sum -c -
(cd image-input && sha256sum -c SHA256SUMS)
gzip -dc image-input/GameXOS-preview.img.gz > "$RUNNER_TEMP/gamexos-system3.raw"
img="$RUNNER_TEMP/gamexos-system3.raw"
raw=$(sha256sum "$img"|cut -d' ' -f1)
grep -Fx "raw_sha256=$raw" image-input/image-info.txt
e2fsck -fn "$img"
# Extract the exact signed payloads from the released system, read-only.
for name in GameXOSBrowser GameXOSCalculator GameXOSClock GameXOSDownloads GameXOSFiles GameXOSMusic GameXOSNotes GameXOSPhone GameXOSPhotos GameXOSSettings Island Chronotif ZFL; do
  debugfs -R "dump /system/app/$name/$name.apk island/payload/$name.apk" "$img"
  test -s "island/payload/$name.apk"
  "$ANDROID_HOME/build-tools/37.0.0/apksigner" verify "island/payload/$name.apk"
done
test "$(find island/payload -name '*.apk'|wc -l)" -eq 13
test "$(sha256sum "$img"|cut -d' ' -f1)" = "$raw"
# Repair a copy of the already verified image, not a phone.
python3 gamexos-nav/repair.py "$img" out
e2fsck -fn "$img"
gzip -1n -c "$img" > image-input/GameXOS-preview.img.gz
newraw=$(sha256sum "$img"|cut -d' ' -f1)
test "$(gzip -dc image-input/GameXOS-preview.img.gz|sha256sum|cut -d' ' -f1)" = "$newraw"
printf 'raw_sha256=%s\nraw_bytes=%s\npreview_only=true\nruntime_tested=false\nstatus=Experimental\n' "$newraw" "$(stat -c %s "$img")" > image-input/image-info.txt
(cd image-input && sha256sum GameXOS-preview.img.gz > SHA256SUMS)
python3 island/host.py upstream-oneos out
python3 island/check.py upstream-oneos out/GameXOS-devices.json
# Keep upstream checks; repin to the new, separately versioned release.
sed 's/gamexos-system-a37-3/gamexos-system-a37-4/g' island/catalog.py > "$RUNNER_TEMP/catalog4.py"
python3 "$RUNNER_TEMP/catalog4.py" upstream-oneos image-input/GameXOS-preview.img.gz out
python3 gamexos-card/patch.py upstream-oneos
python3 - <<'PY'
from pathlib import Path
p=Path("upstream-oneos/app-android/app/build.gradle.kts")
s=p.read_text()
assert s.count('versionName = "0.5.76-gamexos-experimental3-card"')==1
assert s.count("versionCode = 219")==1
p.write_text(s.replace('versionName = "0.5.76-gamexos-experimental3-card"','versionName = "0.5.76-gamexos-experimental4-navigation"').replace("versionCode = 219","versionCode = 220"))
PY
bash -n upstream-oneos/switcher/assets/guest_prepare.sh
bash -n upstream-oneos/app-android/app/src/full/assets/root/oneos_root.sh
