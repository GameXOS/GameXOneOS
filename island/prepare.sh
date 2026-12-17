#!/usr/bin/env bash
set -euo pipefail
export PATH="$ANDROID_HOME/build-tools/35.0.0:$PATH"
export JAR="$ANDROID_HOME/platforms/android-35/android.jar"
bash gamexos-app-suite/build.sh
mkdir -p island/work island/payload
(
 cd island
 echo '7eba08f00edeb85827b9522f4155e59d1606fb14b1b066298af401f6110602d3  seed.zip'|sha256sum -c -
 python3 fetch.py
 curl -fLsS --retry 3 'https://github.com/touchHLE/touchHLE/releases/download/v0.3.0/touchHLE_v0.3.0_Android_AArch64.zip' -o work/engine.zip
 echo '0e0e699f89c49b65ccdad020145d6fa34e431ab2bd5737d34a77e03b6a0cc60d  work/engine.zip'|sha256sum -c -
 unzip -qo work/engine.zip -d work
 bash build.sh
 curl -fLsS --retry 3 'https://github.com/GameXOS/OneiOS/releases/download/gamexos-a37-preview-1/GameXOS-preview.img.gz' -o work/base.gz
 echo '8964ac181e9d249822a7c11e706d5a7865b56470d6be6244d154edbc6f05d43b  work/base.gz'|sha256sum -c -
 gzip -dc work/base.gz > work/system.img
)
bash island/make-image.sh
