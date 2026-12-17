#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
mkdir -p work/{classes,dex} payload
cp Home.stub work/Home.java
if [ -n "${ECJ:-}" ];then
 java -jar "$ECJ" -8 -proc:none -classpath "$JAR" -d work/classes work/Home.java Hub.java
else
 javac -encoding UTF-8 -source 8 -target 8 -classpath "$JAR" -d work/classes work/Home.java Hub.java
fi
d8 --min-api 31 --lib "$JAR" --output work/dex work/classes/tr/gamex/mobile/Hub*.class
aapt2 compile --dir res -o work/res.zip
aapt2 link -I "$JAR" --manifest AndroidManifest.xml -o work/base.apk work/res.zip
python3 - <<'PY'
import zipfile as z
with z.ZipFile('work/base.apk','a') as a,z.ZipFile('seed.zip') as seed,z.ZipFile('work/touchHLE.apk') as sdk:
 for n in seed.namelist():a.writestr(n,seed.read(n),8)
 for n in sdk.namelist():
  if n.startswith(('lib/','assets/')):a.writestr(n,sdk.read(n),0 if n.startswith('lib/') else 8)
 for i,n in enumerate(['classes.dex','classes2.dex','classes3.dex']):a.writestr('classes%d.dex'%(i+2),sdk.read(n),8)
 a.write('work/dex/classes.dex','classes5.dex',compress_type=8)
PY
zipalign -P 16 -f 4 work/base.apk work/aligned.apk
[ -f work/test.jks ] || keytool -genkeypair -keystore work/test.jks -storepass changeit -keypass changeit -alias gx -keyalg RSA -validity 3650 -dname CN=GameXOS-Preview
apksigner sign --ks work/test.jks --ks-pass pass:changeit --out payload/GameXOSSettings.apk work/aligned.apk
apksigner verify --verbose payload/GameXOSSettings.apk
