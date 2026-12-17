#!/usr/bin/env bash
set -euo pipefail
mkdir -p image-input
cd island
for f in ../gamexos-app-suite/build/output/GameXOS-*.apk; do
 id=$(basename "$f" -0.1.apk | tr -d '-')
 if [[ "$id" != GameXOSControls ]]; then cp "$f" "payload/$id.apk"; fi
done
test "$(find payload -name '*.apk'|wc -l)" = 13
for f in payload/*.apk; do apksigner verify "$f"; done
python3 image.py work/system.img payload
e2fsck -fn work/system.img
cd ../image-input
gzip -1n -c ../island/work/system.img >GameXOS-preview.img.gz
raw=$(sha256sum ../island/work/system.img|cut -d' ' -f1)
test "$(gzip -dc GameXOS-preview.img.gz|sha256sum|cut -d' ' -f1)" = "$raw"
printf 'raw_sha256=%s\nraw_bytes=2595504128\npreview_only=true\nruntime_tested=false\nstatus=Experimental\n' "$raw" >image-info.txt
sha256sum GameXOS-preview.img.gz >SHA256SUMS
