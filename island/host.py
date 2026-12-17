import json,shutil,sys,re,pathlib
root=pathlib.Path(sys.argv[1]).resolve()
out=pathlib.Path(sys.argv[2]); out.mkdir(exist_ok=True)
here=pathlib.Path(__file__).resolve().parent
phones=json.loads((root/'docs/devices.json').read_text())['phones']
shell=root/'app-android/app/src/full/assets/root/oneos_root.sh'
profiles=[]
fallback=[]
for p in phones:
 if not p['enabled']:continue
 full=any(i['image']=='lineage24-infiniti' and i['set'] in ('lineage','lineage-a16') for i in p['systems'])
 if not full:fallback.append(p['id'])
 profiles.append({'id':p['id'],'device':p['label'],'model':p['model'],'mode':'guest-image' if full else 'ui-on-original-guest','status':'Experimental','device_tested':False})
assert len(profiles)==94 and len(fallback)==19 and all(re.fullmatch('[a-z0-9-]+',i) for i in fallback)
(out/'GameXOS-devices.json').write_text(json.dumps(profiles,indent=2))
print('Experimental profiles',len(profiles),'UI-only',len(fallback))
assets=root/'switcher/assets'
names=[]
for apk in sorted((here/'payload').glob('*.apk')):
 name='GX'+apk.name
 shutil.copyfile(apk,assets/name); names.append(name)
assert len(names)==13
def replace(path,old,new):
 s=path.read_text();assert s.count(old)==1,(path,old,s.count(old));path.write_text(s.replace(old,new))
for n in ['RootScript.kt','StageAuditTest.kt']:
 replace(next((root/'app-android').rglob(n)),'"OneOSGalleryStub.apk"',', '.join('"'+k+'"' for k in names+['OneOSGalleryStub.apk']))
replace(shell,'OneOSGalleryStub.apk',' '.join(names+['OneOSGalleryStub.apk']))
g=root/'app-android/app/build.gradle.kts'
replace(g,'    "OneOSGalleryStub.apk" to',''.join('    "'+k+'" to File(repoRoot, "switcher/assets/'+k+'"),\n' for k in names)+'    "OneOSGalleryStub.apk" to')
replace(assets/'guest_prepare.sh','OEM_FILES=""','''OEM_FILES=""
# GameXOS Experimental. Keep these profiles on their own upstream packages.
case "${ONEOS_PROFILE:-}" in
    '''+'|'.join(fallback)+''')
        for gxapk in '''+' '.join(names)+'''; do
            gxname=${gxapk%.apk}
            gxd="$STAGE/oem/app/$gxname"
            [ -s "$STAGE/$gxapk" ] &&
                mkdir -p "$gxd" &&
                cp "$STAGE/$gxapk" "$gxd/$gxapk" &&
                chmod 755 "$STAGE/oem" "$STAGE/oem/app" "$gxd" &&
                chmod 644 "$gxd/$gxapk" &&
                OEM_FILES="$OEM_FILES app/$gxname/$gxapk" ||
                echo "GameXOS optional UI unavailable: $gxapk"
        done ;;
esac
# End GameXOS''')
for folder in ['app/src/full','guest/src/main']:
 dst=root/'app-android'/folder/'res/drawable/ic_launcher_foreground.xml'
 shutil.copyfile(here/'res/drawable/gx.xml',dst)
replace(root/'app-android/app/src/full/res/values/strings.xml','<string name="app_name">OneOS</string>','<string name="app_name">GameXOS Experimental</string>')
# The guest's return screen reads the same system_name as the startup overlay.
replace(assets/'boot_status.sh',"lineage*) oneos_boot_name='LineageOS 24'","lineage*) oneos_boot_name='GameXOS'")
from PIL import Image,ImageDraw
icon=Image.new('RGBA',(1000,1000),(0,0,0,0))
draw=ImageDraw.Draw(icon)
draw.rounded_rectangle((0,0,999,999),radius=226,fill='#070B19')
for radius,start,end,color in [(306,242,380,'#4c92ff'),(263,117,258,'#9975ff'),(220,0,140,'#6addff')]:
 draw.arc((500-radius,500-radius,500+radius,500+radius),start,end,fill=color,width=46)
draw.line((545,500,718,500),fill='#6addff',width=46)
icon.resize((500,500),Image.Resampling.LANCZOS).save(assets/'oneos_boot_icon.png')
