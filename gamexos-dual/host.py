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
GX_IMAGE=""
if grep -q '^  "image": "lineage24-infiniti",
case "$GX_IMAGE" in
    lineage24-infiniti) GX_APKS="'''+name+'''" ;;
    coloros17-findx9u-in-1105|oxygenos17-opd2514) GX_APKS="'''+color_names+' '+name+'''" ;;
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
replace(p,'# GameXOS Experimental. Keep these profiles on their own upstream packages.','# GameXOS Experimental. Keep these profiles on their own upstream packages.\nif ! grep -qE \'^  "image": "(coloros17-findx9u-in-1105|oxygenos17-opd2514)",$\' "$STAGE/.oneos_stage"; then')
replace(p,'# End GameXOS\n# GameXOS dual preview','fi\n# End GameXOS\n# GameXOS dual preview')
# Do not stage the Lineage-specific GameXOS setup activity on ColorOS.
# The user opens the separate translucent Gestures setup after OEM setup.
g=root/'app-android/app/build.gradle.kts'
replace(g,'versionCode = 219','versionCode = 221')
print("Dual guest APK staging configured; stock ColorOS image pins retained.")
 "$STAGE/.oneos_stage"; then
    GX_IMAGE=lineage24-infiniti
elif grep -q '^  "image": "coloros17-findx9u-in-1105",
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
 "$STAGE/.oneos_stage"; then
    GX_IMAGE=coloros17-findx9u-in-1105
elif grep -q '^  "image": "oxygenos17-opd2514",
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
 "$STAGE/.oneos_stage"; then
    GX_IMAGE=oxygenos17-opd2514
fi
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

# Retain the exact upstream device profile and package set.
phones=json.loads((root/'docs/devices.json').read_text())['phones']
tab=next(p for p in phones if p['id']=='gta9wifi')
assert tab['enabled'] and tab['model']=='SM-X110' and tab['codename']=='gta9wifi' and tab['chip']=='MT8781V/NA'
assert any(s['image']=='oxygenos17-opd2514' and s['set']=='oxygen17pad' and not s['tested'] for s in tab['systems'])
assert not any(s['image']=='lineage24-infiniti' for s in tab['systems'])
testdir=root/'app-android/core/model/src/test/kotlin/com/fahadali/oneos/core/model'
(testdir/'GameXOSTabA9Test.kt').write_text("""package com.fahadali.oneos.core.model
import org.junit.Test
import org.junit.Assert.*
class GameXOSTabA9Test {
 @Test fun wifiTabletUsesPadImageOnlyForGameXOSCard() {
  val p = Profiles.resolve("SM-X110", "gta9wifi", "MT8781V/NA").profile!!
  assertEquals(Profiles.ID_GTA9_WIFI, p.id)
  assertEquals(ImageChoice(Images.ID_OXYGEN17_PAD, PackageSets.ID_OXYGEN17_PAD, tested = false), p.choice(Images.ID_OXYGEN17_PAD))
  assertNull(p.choice(Images.ID_LINEAGE))
  assertNull(Profiles.resolve("SM-X110", "gta9wifi", "MT8781V/CA").profile)
 }
}
""")
