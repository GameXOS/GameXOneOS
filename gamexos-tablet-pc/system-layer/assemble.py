#!/usr/bin/env python3
"""Create an offline source-product bundle only from real verified build outputs."""
import hashlib
import pathlib
import subprocess
import sys
import tempfile
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
FILES = ("GameXOS-PC-Desktop.apk", "GameXOS-Device-Tools.apk", "GameXOS-PC-bootanimation.zip") + tuple(
    "GameXOS-"+name+"-0.3.apk" for name in ("Photos","Files","Music","Calculator","Notes","Clock","Downloads","Controls","Browser","Phone"))
SOURCE = ("Android.bp", "product.mk", "bootanimation.mk", "README.md")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def package(folder, output):
    assets = {}
    for name in FILES:
        path = folder / name
        if not path.is_file() or not path.stat().st_size:
            raise ValueError("missing real build output: " + name)
        if name.endswith(".apk"):
            with zipfile.ZipFile(path) as apk:
                if apk.testzip() or "AndroidManifest.xml" not in apk.namelist() or "classes.dex" not in apk.namelist():
                    raise ValueError("invalid APK ZIP")
        else:
            subprocess.run(["node", str(HERE.parent/"bootanimation"/"verify.mjs"), str(path)], check=True)
        assets[name] = path.read_bytes()
    prefix = "vendor/gamexos/pc/"
    payload = {prefix+name:(HERE/name).read_bytes() for name in SOURCE}
    payload.update({prefix+"prebuilts/"+name:content for name,content in assets.items()})
    payload[prefix+"SHA256SUMS"] = "".join(digest(content)+"  "+name[len(prefix):]+"\n"
        for name,content in sorted(payload.items())).encode()
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        temp = pathlib.Path(tmp)/output.name
        with zipfile.ZipFile(temp, "w", zipfile.ZIP_STORED) as archive:
            for name, content in sorted(payload.items()):
                info = zipfile.ZipInfo(name, (2026,1,1,0,0,0))
                info.external_attr = 0o100644 << 16
                archive.writestr(info, content)
        with zipfile.ZipFile(temp) as archive:
            if archive.testzip() or set(archive.namelist()) != set(payload):
                raise ValueError("archive validation failed")
            for name, content in payload.items():
                if digest(archive.read(name)) != digest(content):
                    raise ValueError("archive digest mismatch: "+name)
        temp.replace(output)
    print(f"Verified source-product layer: {output} ({output.stat().st_size} bytes); no system image built.")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: assemble.py VERIFIED_BUILD_FOLDER")
    folder = pathlib.Path(sys.argv[1]).resolve(strict=True)
    package(folder, folder/"GameXOS-PC-Android-Product-Layer.zip")
