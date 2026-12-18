#!/usr/bin/env python3
"""Offline, exact-input Android 17 system-image experiment; never writes to a device."""
import argparse, gzip, hashlib, json, os, pathlib, re, shutil, subprocess, tempfile, zipfile

BASE_COMPRESSED = "20fdf29d8dae4579b28608b7d94b6355cc720964994a4c130d34bb6568354c33"
BASE_RAW = "f1ce7c1add2dae73c681b29ccb86068864d5f42886bc1c22d249891f3bdf6261"
BASE_SIZE = 2327068672
COMPANIONS = ("Photos","Files","Music","Calculator","Notes","Clock","Downloads","Controls","Browser","Phone")
APKS = {"GameXOSPCDesktop":"GameXOS-PC-Desktop.apk","GameXOSPCDeviceTools":"GameXOS-Device-Tools.apk"}
APKS.update({"GameXOSPC"+name:"GameXOS-"+name+"-0.3.apk" for name in COMPANIONS})
BOOT="GameXOS-PC-bootanimation.zip"
ASSETS=tuple(APKS.values())+(BOOT,)

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def run(*args, capture=False):
    return subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.PIPE if capture else None).stdout

def check_payload(folder):
    sums={}
    for line in (folder/"SHA256SUMS").read_text().splitlines():
        match=re.fullmatch(r"([a-f0-9]{64})  ([A-Za-z0-9.\-]+)",line)
        if not match or match[2] in sums: raise ValueError("invalid checksum manifest")
        sums[match[2]]=match[1]
    if set(sums)!=set(ASSETS):raise ValueError("missing/unexpected payload files")
    for name in ASSETS:
        path=folder/name
        if not path.is_file() or path.is_symlink() or sha(path)!=sums[name]:raise ValueError("payload checksum mismatch: "+name)
        with zipfile.ZipFile(path) as z:
            if z.testzip(): raise ValueError("invalid archive: "+name)
            if name.endswith(".apk") and not {"AndroidManifest.xml","classes.dex"} <= set(z.namelist()):
                raise ValueError("invalid APK: "+name)
            if name==BOOT and "desc.txt" not in z.namelist():raise ValueError("invalid boot animation")
    return sums

def debug(image,command,write=False):
    result=subprocess.run(["debugfs"]+(["-w"] if write else [])+["-R",command,str(image)],capture_output=True,text=True,check=True)
    error="\n".join(x for x in result.stderr.splitlines() if not x.startswith("debugfs "))
    if error.strip():raise RuntimeError(command+": "+error)
    return result.stdout

def exists(image,path):
    result=subprocess.run(["debugfs","-R","stat "+path,str(image)],capture_output=True,text=True)
    return "Inode:" in result.stdout

def extract(image,path,file):
    debug(image,"dump "+path+" "+str(file))
    if not file.is_file():raise ValueError("unable to extract "+path)

def label(image,path,output):
    debug(image,"ea_get -f "+str(output)+" "+path+" security.selinux")
    if not output.is_file() or not output.read_bytes().rstrip(b"\x00")==b"u:object_r:system_file:s0":
        raise ValueError("unexpected system SELinux label: "+path)

def mark(image,path,mode,ctx,tmp):
    for prop,val in (("mode",mode),("uid","0"),("gid","0")):
        debug(image,"set_inode_field "+path+" "+prop+" "+val,True)
    debug(image,"ea_set -f "+str(ctx)+" "+path+" security.selinux",True)
    check=tmp/"check.ctx";label(image,path,check)
    if check.read_bytes()!=ctx.read_bytes():raise ValueError("label mismatch")
    check.unlink()

def verify_apk(image,target,source,tmp):
    copy=tmp/"check.apk";extract(image,target,copy)
    if sha(copy)!=sha(source):raise ValueError("in-image bytes differ: "+target)
    copy.unlink()

def build(base,payload,out):
    check_payload(payload)
    if not base.is_file() or base.is_symlink() or sha(base)!=BASE_COMPRESSED:
        raise ValueError("expected exact pinned OneOS LineageOS 24 archive (authorized local copy)")
    if out.exists():raise ValueError("output directory must not exist")
    out.parent.mkdir(parents=True,exist_ok=True)
    # Temporary working image; input archive is immutable. Nothing touches a block device.
    with tempfile.TemporaryDirectory(prefix="gamexos-pc-",dir=out.parent) as wd:
        tmp=pathlib.Path(wd);image=tmp/"system.img"
        with gzip.open(base,"rb") as source,image.open("wb") as target:shutil.copyfileobj(source,target,1024*1024)
        if image.stat().st_size!=BASE_SIZE or sha(image)!=BASE_RAW:raise ValueError("raw base identity mismatch")
        run("e2fsck","-fn",str(image))
        root=next((r for r in ("/system","") if exists(image,r+"/app") and exists(image,r+"/framework/services.jar")),None)
        if root is None:raise ValueError("unknown Android system layout")
        props=debug(image,"cat "+root+"/build.prop")
        if not re.search(r"^ro\.(?:system\.)?build\.version\.(?:release=17|sdk=37)$",props,re.M):
            raise ValueError("expected Android 17 system")
        notices={}
        for suffix in ("/etc/NOTICE.xml.gz","/etc/NOTICE.html.gz","/etc/NOTICE.txt","/etc/licenses"):
            if exists(image,root+suffix):
                notices[root+suffix]=debug(image,"stat "+root+suffix).splitlines()[0]
        print("Base notice entries (redistribution not established):",notices,flush=True)
        framework=tmp/"framework.jar";extract(image,root+"/framework/services.jar",framework);framework_hash=sha(framework);framework.unlink()
        app_listing=debug(image,"ls -p "+root+"/app")
        ctx=tmp/"app.ctx";label(image,root+"/app",ctx)
        with image.open("r+b") as f:f.truncate(BASE_SIZE+384*1024*1024)
        run("resize2fs",str(image))
        for module,name in APKS.items():
            dest=root+"/app/"+module; source=tmp/name
            if exists(image,dest):raise ValueError("refusing replacement: "+dest)
            shutil.copyfile(payload/name,source)
            debug(image,"mkdir "+dest,True)
            path=dest+"/"+module+".apk"
            debug(image,"write "+str(source)+" "+path,True)
            mark(image,dest,"040755",ctx,tmp);mark(image,path,"0100644",ctx,tmp)
            verify_apk(image,path,source,tmp)
            print("Verified preinstalled original package",module,flush=True)
        # Replace artwork in the COPY only, preserving base media directory and system_file label.
        media=root+"/media"
        if not exists(image,media):
            debug(image,"mkdir "+media,True)
            mark(image,media,"040755",ctx,tmp)
            if not exists(image,media):raise ValueError("unable to create system media directory")
        bootctx=tmp/"boot.ctx";label(image,media,bootctx)
        target=media+"/bootanimation.zip"; before_boot=None
        if exists(image,target):
            old=tmp/"old-boot.zip";extract(image,target,old);before_boot=sha(old);old.unlink()
            debug(image,"rm "+target,True)
        animation=tmp/"bootanimation.zip";shutil.copyfile(payload/BOOT,animation)
        debug(image,"write "+str(animation)+" "+target,True);mark(image,target,"0100644",bootctx,tmp)
        verify_apk(image,target,animation,tmp)
        extract(image,root+"/framework/services.jar",framework)
        if sha(framework)!=framework_hash or debug(image,"cat "+root+"/build.prop")!=props:raise ValueError("base framework or props changed")
        new_listing=debug(image,"ls -p "+root+"/app")
        # Every original directory record (except changing . directory metadata) stays present.
        old_names={r.split("/")[5] for r in app_listing.splitlines() if len(r.split("/"))>5}
        new_names={r.split("/")[5] for r in new_listing.splitlines() if len(r.split("/"))>5}
        if not old_names<=new_names:raise ValueError("base app entry removed")
        run("e2fsck","-fn",str(image))
        raw=sha(image)
        candidate=tmp/"GameXOS-PC-System-Candidate.img.gz"
        with candidate.open("wb") as f:subprocess.run(["gzip","-n","-c",str(image)],stdout=f,check=True)
        run("gzip","-t",str(candidate))
        h=hashlib.sha256()
        with gzip.open(candidate,"rb") as f:
            for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
        if h.hexdigest()!=raw:raise ValueError("gzip round-trip mismatch")
        result={"schema":"gamexos.pc-image-candidate/1","base":"OneOS LineageOS 24 Android 17, OnePlus 15 base (not a tablet-specific guest)",
                "base_compressed_sha256":BASE_COMPRESSED,"base_raw_sha256":BASE_RAW,"raw_sha256":raw,
                "compressed_sha256":sha(candidate),"raw_bytes":image.stat().st_size,"compressed_bytes":candidate.stat().st_size,
                "notice_entries":notices,"payload_sha256":check_payload(payload),"packages":list(APKS.values()),"bootanimation_sha256":sha(animation),"previous_bootanimation_sha256":before_boot,
                "filesystem_verified":True,"framework_unchanged":True,"runtime_tested":False,"catalog_registered":False,
                "physical_tablet_boot_verified":False,"redistribution_of_base_verified":False}
        out.mkdir()
        shutil.move(candidate,out/candidate.name)
        (out/"image-info.json").write_text(json.dumps(result,indent=2)+"\n")
        (out/"SHA256SUMS").write_text(result["compressed_sha256"]+"  "+candidate.name+"\n")
        print("Verified real ext4 system image candidate; no boot or catalog registration.",flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--base",required=True,type=pathlib.Path,help="authorized exact base .img.gz, read-only")
    parser.add_argument("--payload",required=True,type=pathlib.Path,help="original builder payload directory")
    parser.add_argument("--out",required=True,type=pathlib.Path,help="new local output directory")
    args=parser.parse_args()
    build(args.base.resolve(),args.payload.resolve(),args.out.resolve())
