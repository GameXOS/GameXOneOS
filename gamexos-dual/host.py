#!/usr/bin/env python3
import pathlib,sys,shutil,json
root=pathlib.Path(sys.argv[1])
asset=root/'switcher/assets'
apk=pathlib.Path(sys.argv[2])
name='GXGameXOSGestures.apk'
shutil.copyfile(apk,asset/name)
def replace(p,a,b):
 s=p.read_text()
 assert s.count(a)==1,(p,a,s.count(a))
 p.write_text(s.replace(a,b))
for n in ['RootScript.kt','StageAuditTest.kt']:
 replace(next((root/'app-android').rglob(n)),'"OneOSGalleryStub.apk"','"'+name+'", "OneOSGalleryStub.apk"')
replace(root/'app-android/app/src/full/assets/root/oneos_root.sh','OneOSGalleryStub.apk',name+' OneOSGalleryStub.apk')
replace(root/'app-android/app/build.gradle.kts','    "OneOSGalleryStub.apk" to','    "'+name+'" to File(repoRoot, "switcher/assets/'+name+'"),\n    "OneOSGalleryStub.apk" to')
# Stage ordinary optional APKs only. No modification of OEM launcher,
# bootanimation, SetupWizard, SystemUI or access/permission state.
p=asset/'guest_prepare.sh'
before=p.read_text()
color_names=' '.join(x.name for x in sorted(asset.glob('GX*.apk')) if x.name not in (name,'GXGameXOSSettings.apk'))
assert 'GXZFL.apk' in color_names and 'GXIsland.apk' in color_names
block=r'''# GameXOS dual preview: opt-in navigation helper, OEM launcher preserved.
GX_IMAGE=$(sed -n 's/^  "image": "\\([^"]*\\)",$/\\1/p' "$STAGE/.oneos_stage")
case "$GX_IMAGE" in
    lineage24-infiniti) GX_APKS="'''+name+'''" ;;
    coloros17-findx9u-in-1105) GX_APKS="'''+color_names+' '+name+'''" ;;
    *) GX_APKS="" ;;
esac
for gxapk in $GX_APKS; do
    gxname=${gxapk%.apk}
    gxd="$STAGE/oem/app/$gxname"
    if [ -s "$gxd/$gxapk" ]; then continue; fi
    if [ -s "$STAGE/$gxapk" ] && mkdir -p "$gxd" &&
        cp "$STAGE/$gxapk" "$gxd/$gxapk" &&
        chmod 755 "$STAGE/oem" "$STAGE/oem/app" "$gxd" &&
        chmod 644 "$gxd/$gxapk"; then
        OEM_FILES="$OEM_FILES app/$gxname/$gxapk"
    else
        echo "GameXOS optional APK unavailable: $gxapk"
    fi
done
# End dual preview'''
replace(p,'# End GameXOS','# End GameXOS\n'+block)
# Avoid staging the Lineage setup activity through the older fallback path on ColorOS.
replace(p,'# GameXOS Experimental. Keep these profiles on their own upstream packages.','# GameXOS Experimental. Keep these profiles on their own upstream packages.\nif ! grep -q \'^  "image": "coloros17-findx9u-in-1105",$\' "$STAGE/.oneos_stage"; then')
replace(p,'# End GameXOS\n# GameXOS dual preview','fi\n# End GameXOS\n# GameXOS dual preview')
# Do not stage the Lineage-specific GameXOS setup activity on ColorOS.
# The user opens the separate translucent Gestures setup after OEM setup.
g=root/'app-android/app/build.gradle.kts'
replace(g,'versionCode = 219','versionCode = 221')
print("Dual guest APK staging configured; stock ColorOS image pins retained.")
