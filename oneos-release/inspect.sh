#!/bin/bash
# Never execute, boot, mount or publish any file from the untrusted ISO.
set -euo pipefail
media=$1
test "$(stat -c %s "$media")" = 5554755584
echo "8cc7db18c182917e6feb69ae442354bf43fca02c  $media" | sha1sum -c -
mkdir -p evidence
sha256sum "$media" > evidence/iso.sha256
7z x -y -oinspect "$media" efi/boot/bootaa64.efi sources/boot.wim sources/install.wim
python3 - <<'PY'
from pathlib import Path
import sys
sys.path.insert(0,'oneos-pc')
from check import inspect_efi
print(inspect_efi(Path('inspect/efi/boot/bootaa64.efi')))
PY
for kind in boot install; do
  wim=inspect/sources/$kind.wim
  wimlib-imagex verify "$wim" > "$kind.log" || { tail -c 1600 "$kind.log"; exit 1; }
  wimlib-imagex info "$wim" --extract-xml="evidence/$kind.xml"
done
python3 - <<'PY'
import xml.etree.ElementTree as ET,json,pathlib
out={}
for kind in ('boot','install'):
    doc=ET.parse('evidence/'+kind+'.xml')
    rows=[dict(name=i.findtext('NAME'),architecture=i.findtext('WINDOWS/ARCH'),build=i.findtext('WINDOWS/VERSION/BUILD')) for i in doc.findall('IMAGE')]
    if not rows or not all(i['architecture']=='12' and int(i['build'])>=22000 for i in rows):raise ValueError(rows)
    out[kind]=rows
out.update(physical_boot=False,installation_allowed=False,compatibility_bypass_reported_by_publisher=True,source_authenticity_verified=False)
pathlib.Path('evidence/metadata.json').write_text(json.dumps(out,indent=2))
print(out)
PY
sha256sum inspect/efi/boot/bootaa64.efi inspect/sources/*.wim > evidence/payload.sha256
