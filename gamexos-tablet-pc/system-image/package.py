#!/usr/bin/env python3
"""Publish original additions only: reproducible builder and a real ext4 source layer."""
import hashlib, pathlib, shutil, subprocess, sys, tempfile, zipfile, gzip, json
from compose import APKS, ASSETS, BOOT, sha, check_payload
HERE=pathlib.Path(__file__).resolve().parent
folder=pathlib.Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix="gx-layer-") as td:
    temp=pathlib.Path(td);payload=temp/"payload";payload.mkdir()
    for name in ASSETS:shutil.copyfile(folder/name,payload/name)
    (payload/"SHA256SUMS").write_text("".join(sha(payload/name)+"  "+name+"\n" for name in ASSETS))
    check_payload(payload)
    kit=folder/"GameXOS-PC-System-Builder.zip"
    with zipfile.ZipFile(kit,"w",zipfile.ZIP_STORED) as z:
        for name in ("compose.py","README.md"):z.write(HERE/name,name)
        for p in sorted(payload.iterdir()):z.write(p,"payload/"+p.name)
    with zipfile.ZipFile(kit) as z:
        if z.testzip():raise ValueError("bad builder zip")
    root=temp/"root";root.mkdir()
    for module,name in APKS.items():
        dest=root/"app"/module;dest.mkdir(parents=True);shutil.copyfile(payload/name,dest/(module+".apk"))
    (root/"media").mkdir();shutil.copyfile(payload/BOOT,root/"media"/"bootanimation.zip")
    (root/"README-ORIGINAL-LAYER.txt").write_text("GameXOS original additions only; not a bootable system partition, no base firmware. Use the offline builder.\n")
    image=temp/"additions.img"
    # Real ext4 archive of original product assets, separate from full Android candidate.
    with image.open("wb") as f:f.truncate(128*1024*1024)
    subprocess.run(["mke2fs","-q","-t","ext4","-F","-d",str(root),str(image)],check=True)
    subprocess.run(["e2fsck","-fn",str(image)],check=True)
    for module,name in APKS.items():
        target=temp/"verify.apk"
        subprocess.run(["debugfs","-R",f"dump /app/{module}/{module}.apk {target}",str(image)],check=True)
        if sha(target)!=sha(payload/name):raise ValueError("ext4 layer APK mismatch")
        target.unlink()
    target=temp/"verify.zip"
    subprocess.run(["debugfs","-R",f"dump /media/bootanimation.zip {target}",str(image)],check=True)
    if sha(target)!=sha(payload/BOOT):raise ValueError("ext4 layer animation mismatch")
    out=folder/"GameXOS-PC-Original-System-Layer.img.gz"
    with out.open("wb") as f:subprocess.run(["gzip","-n","-c",str(image)],stdout=f,check=True)
    subprocess.run(["gzip","-t",str(out)],check=True)
    h=hashlib.sha256()
    with gzip.open(out,"rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    if h.hexdigest()!=sha(image):raise ValueError("original layer gzip round-trip mismatch")
    print("Verified actual original-only ext4 system layer:",out)
