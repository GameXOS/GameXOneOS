#!/usr/bin/env python3
"""Build an offline OneOS image preview; never modifies a device."""
import hashlib, os, pathlib, re, subprocess, sys, tempfile
image=pathlib.Path(sys.argv[1]).resolve()
payload=pathlib.Path(sys.argv[2]).resolve()
def run(*args):
    return subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout
def debug(command, write=False):
    args=['debugfs']+(['-w'] if write else [])+['-R',command,str(image)]
    p=subprocess.run(args,check=True,text=True,capture_output=True)
    err='\n'.join(s for s in p.stderr.splitlines() if not s.startswith('debugfs '))
    if err.strip(): raise RuntimeError(command+': '+err)
    return p.stdout
def exists(path):
    p=subprocess.run(['debugfs','-R','stat '+path,str(image)],text=True,capture_output=True)
    return 'Inode:' in p.stdout
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
with image.open('rb') as f:
    f.seek(1080)
    if f.read(2)!=b'\x53\xef': raise SystemExit('Expected raw ext4')
root=next((r for r in ('/system','') if exists(r+'/app') and exists(r+'/framework/services.jar')),None)
if root is None: raise SystemExit('Unknown OneOS root layout')
props=debug('cat '+root+'/build.prop')
if not re.search(r'^ro\.(?:system\.)?build\.version\.(?:release=17|sdk=37)$',props,re.M):
    raise SystemExit('Expected Android 17 system properties')
apks=sorted(payload.glob('GameXOS-*-0.1.apk'))
if len(apks)!=10:raise SystemExit('Expected ten verified companion APKs')
with tempfile.TemporaryDirectory(prefix='gamexos-') as d:
    tmp=pathlib.Path(d)
    ctx=tmp/'selinux'
    debug('ea_get -f '+str(ctx)+' '+root+'/app security.selinux')
    if not ctx.is_file() or not ctx.read_bytes().startswith(b'u:object_r:system_file:s0'):
        raise SystemExit('Unexpected system/app SELinux context; manual review required')
    for apk in apks:
        name=apk.stem.replace('-0.1','').replace('-','')
        if not re.fullmatch(r'[A-Za-z0-9]+',name):raise SystemExit('Invalid module name')
        dest=root+'/app/'+name
        if exists(dest):raise SystemExit('Existing app path: '+dest)
        debug('mkdir '+dest,True)
        src=tmp/(name+'.apk')
        src.write_bytes(apk.read_bytes())
        target=dest+'/'+name+'.apk'
        debug('write '+str(src)+' '+target,True)
        for p,mode in ((dest,'040755'),(target,'0100644')):
            debug('set_inode_field '+p+' mode '+mode,True)
            debug('set_inode_field '+p+' uid 0',True)
            debug('set_inode_field '+p+' gid 0',True)
            debug('ea_set -f '+str(ctx)+' '+p+' security.selinux',True)
            attrs=tmp/'check-context'
            debug('ea_get -f '+str(attrs)+' '+p+' security.selinux')
            if attrs.read_bytes()!=ctx.read_bytes():raise SystemExit('SELinux verification failed '+p)
            attrs.unlink()
        extracted=tmp/'verify.apk'
        debug('dump '+target+' '+str(extracted))
        if sha(extracted)!=sha(apk):raise SystemExit('APK content mismatch '+target)
        extracted.unlink()
        print('Verified',target,flush=True)
print('All ten APK payloads verified; no runtime test performed.')
