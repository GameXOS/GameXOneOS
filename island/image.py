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
if sha(image)!='b5be9dedcb1893e2e41ea2b8fa2475c94992b6115e4f86af054dcf3ab17453cb':raise SystemExit('Use preview 1 raw copy')
from PIL import Image
import zipfile,io,shutil
here=pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as d:
 tmp=pathlib.Path(d);ctx=tmp/'context'
 debug('ea_get -f '+str(ctx)+' '+root+'/app security.selinux')
 assert ctx.read_bytes().startswith(b'u:object_r:system_file:s0')
 def metadata(p,mode):
  for key,val in [('mode',mode),('uid','0'),('gid','0')]:debug('set_inode_field '+p+' '+key+' '+val,True)
  debug('ea_set -f '+str(ctx)+' '+p+' security.selinux',True)
  debug('ea_get -f '+str(tmp/'attr')+' '+p+' security.selinux')
  assert (tmp/'attr').read_bytes()==ctx.read_bytes()
  (tmp/'attr').unlink()
 def put(src,target):
  if exists(target):debug('rm '+target,True)
  debug('write '+str(src)+' '+target,True);metadata(target,'0100644')
  debug('dump '+target+' '+str(tmp/'check'))
  assert sha(tmp/'check')==sha(src)
  (tmp/'check').unlink();print('Verified',target,sha(src),flush=True)
 for apk in sorted(payload.glob('*.apk')):
  name=apk.stem;assert re.fullmatch('[A-Za-z0-9]+',name)
  dest=root+'/app/'+name
  if not exists(dest):debug('mkdir '+dest,True);metadata(dest,'040755')
  put(apk,dest+'/'+name+'.apk')
 for name in ['GameXOSControls']:
  p=root+'/app/'+name
  if exists(p+'/'+name+'.apk'):debug('rm '+p+'/'+name+'.apk',True);debug('rmdir '+p,True)
 with zipfile.ZipFile(tmp/'boot.zip','w') as z:
  z.writestr('desc.txt','720 1560 30\nc 1 0 part0\np 0 0 part1\n')
  subprocess.run(['ffmpeg','-v','error','-i',str(here/'intro.mp4'),'-frames:v','72','-vf','scale=720:1560',str(tmp/'%03d.png')],check=True)
  for n in range(1,73):z.write(tmp/('%03d.png'%n),'part0/%03d.png'%n)
  a=Image.open(here/'rings.webp');assert a.n_frames==60
  for j in range(a.n_frames):
   a.seek(j);b=io.BytesIO();a.convert('RGB').save(b,'PNG');z.writestr('part1/%03d.png'%j,b.getvalue())
 put(tmp/'boot.zip',root+'/product/media/bootanimation.zip')
 shutil.copy(tmp/'boot.zip',here/'work/bootanimation.zip')
 xml=tmp/'home.xml'
 xml.write_text('<config><component-override package="com.android.launcher3"><component class="com.android.launcher3.uioverrides.QuickstepLauncher" enabled="false"/></component-override></config>')
 put(xml,root+'/etc/sysconfig/gamexos-home.xml')
