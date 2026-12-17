#!/usr/bin/env python3
"""Offline guest-image navigation repair; no device or host changes."""
import pathlib,subprocess,sys,re,json,hashlib,tempfile,os
img=pathlib.Path(sys.argv[1])
out=pathlib.Path(sys.argv[2])
def debug(cmd,write=False):
    p=subprocess.run(["debugfs"]+(["-w"] if write else [])+["-R",cmd,str(img)],capture_output=True,text=True,check=True)
    err="\n".join(x for x in p.stderr.splitlines() if not x.startswith("debugfs "))
    if err.strip(): raise RuntimeError(cmd+": "+err)
    return p.stdout
def sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
path="/system/etc/sysconfig/gamexos-home.xml"
before=debug("cat "+path)
import xml.etree.ElementTree as ET
config=ET.fromstring(before)
assert config.tag=="config" and len(config)==1
assert config[0].tag=="component-override" and config[0].attrib=={"package":"com.android.launcher3"}
assert len(config[0])==1 and config[0][0].attrib=={"class":"com.android.launcher3.uioverrides.QuickstepLauncher","enabled":"false"}
# Keep the original system launcher available to SystemUI, and leave ZFL installed.
# Only remove the override authored by GameXOS 3; do not alter Android permissions.
roots=["/system/priv-app","/system/app","/system/system_ext/priv-app","/system/product/priv-app","/system/system_ext/app","/system/product/app"]
found=[]
for root in roots:
    p=subprocess.run(["debugfs","-R","ls -p "+root,str(img)],capture_output=True,text=True)
    for name in re.findall(r"/([^/\n]*(?:Launcher3|Trebuchet|QuickStep|Quickstep)[^/\n]*)/",p.stdout,re.I):
        if name not in (".",".."): found.append(root+"/"+name)
assert found,"No native launcher found; refusing to publish an unverified repair"
aapt=pathlib.Path(os.environ["ANDROID_HOME"])/"build-tools/37.0.0/aapt2"
confirmed=None
with tempfile.TemporaryDirectory() as d:
    for folder in found:
        listing=debug("ls -p "+folder)
        for name in re.findall(r"/([^/\n]+\.apk)/",listing):
            target=pathlib.Path(d)/"launcher.apk"
            if target.exists():target.unlink()
            debug("dump "+folder+"/"+name+" "+str(target))
            p=subprocess.run([str(aapt),"dump","xmltree",str(target),"--file","AndroidManifest.xml"],capture_output=True,text=True,check=True)
            if "com.android.launcher3" in p.stdout and "QuickstepLauncher" in p.stdout:
                confirmed=folder+"/"+name
                break
        if confirmed:break
assert confirmed,"Native Quickstep manifest not found"
zfl="/system/app/ZFL/ZFL.apk"
assert "Inode:" in debug("stat "+zfl)
debug("rm "+path,True)
p=subprocess.run(["debugfs","-R","stat "+path,str(img)],capture_output=True,text=True)
assert "Inode:" not in p.stdout
assert "Inode:" in debug("stat "+confirmed)
assert "Inode:" in debug("stat "+zfl)
out.mkdir(exist_ok=True)
(out/"navigation-fix.json").write_text(json.dumps({"change":"Removed GameXOS-only Quickstep HOME disable override","native_launcher":confirmed,"zfl_retained":True,"systemui_unchanged":True,"physical_navigation_tested":False},indent=2)+"\n")
print("Confirmed native Quickstep APK; removed only GameXOS override; ZFL retained.")
