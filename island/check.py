"""Test fallback routing using ordinary directories and no device."""
import pathlib,tempfile,subprocess,os,json,shutil,sys,hashlib
r=pathlib.Path(sys.argv[1])/'switcher/assets'
s=(r/'guest_prepare.sh').read_text()
chunk=s[s.index('OEM_FILES=""'):s.index('# End GameXOS')]
devices=json.load(open(sys.argv[2]))
assert len(devices)==len(set(p['id'] for p in devices))==94
with tempfile.TemporaryDirectory() as d:
 for p in r.glob('GX*.apk'):shutil.copyfile(p,pathlib.Path(d)/p.name)
 for prof in devices:
  out=subprocess.check_output(['bash','-ec',chunk+'\necho "$OEM_FILES"'],env={'PATH':'/usr/bin:/bin','ONEOS_PROFILE':prof['id'],'STAGE':d},text=True)
  assert len(out.split())==(13 if prof['mode']=='ui-on-original-guest' else 0),prof
 assert all(prof['status']=='Experimental' and not prof['device_tested'] for prof in devices)
print('94 profile staging decisions matched. No hardware boot test.')
