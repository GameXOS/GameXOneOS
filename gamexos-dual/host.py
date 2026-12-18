#!/usr/bin/env python3
import pathlib,sys,json
root=pathlib.Path(sys.argv[1])
asset=root/'switcher/assets'
def replace(p,a,b):
 s=p.read_text()
 assert s.count(a)==1,(p,a,s.count(a))
 p.write_text(s.replace(a,b))
# Stage ordinary optional APKs only. No modification of OEM launcher,
# bootanimation, SetupWizard, SystemUI or access/permission state.
p=asset/'guest_prepare.sh'
before=p.read_text()
color_names=' '.join(x.name for x in sorted(asset.glob('GX*.apk')) if x.name != 'GXGameXOSSettings.apk')
assert 'GXZFL.apk' in color_names and 'GXIsland.apk' in color_names
block=r'''# GameXOS dual preview: OEM launcher and native navigation preserved.
GX_IMAGE=""
if grep -q '^  "image": "lineage24-infiniti",$' "$STAGE/.oneos_stage"; then
    GX_IMAGE=lineage24-infiniti
elif grep -q '^  "image": "coloros17-findx9u-in-1105",$' "$STAGE/.oneos_stage"; then
    GX_IMAGE=coloros17-findx9u-in-1105
elif grep -q '^  "image": "oxygenos17-opd2514",
case "$GX_IMAGE" in
    lineage24-infiniti) GX_APKS="" ;;
    coloros17-findx9u-in-1105|oxygenos17-opd2514|gamexos-stock-ui) GX_APKS="'''+color_names+'''" ;;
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
# No separate gestures APK is included.
g=root/'app-android/app/build.gradle.kts'
replace(g,'versionCode = 219','versionCode = 225')
print("Dual guest APK staging configured; stock ColorOS image pins retained.")
# Retain the exact upstream device profile and package set.
phones=json.loads((root/'docs/devices.json').read_text())['phones']
tab=next(p for p in phones if p['id']=='gta9wifi')
assert tab['enabled'] and tab['model']=='SM-X110' and tab['codename']=='gta9wifi' and tab['chip']=='MT8781V/NA'
assert any(s['image']=='oxygenos17-opd2514' and s['set']=='oxygen17pad' and not s['tested'] for s in tab['systems'])
assert any(s['image']=='coloros17-findx9u-in-1105' and s['set']=='x9u-in-1105-a16' and not s['tested'] for s in tab['systems'])
assert not any(s['image']=='lineage24-infiniti' for s in tab['systems'])
model=root/'app-android/core/model/src/main/kotlin/com/fahadali/oneos/core/model'
(model/'GameXOSCatalog.kt').write_text("""package com.fahadali.oneos.core.model
/** Select only existing supported upstream image IDs, never change profile gates. */
object GameXOSCatalog {
 data class Selection(val classic: ImageRef, val next: ImageRef, val classicUiOnly: Boolean, val pure: ImageRef, val ultra: ImageRef, val vision: ImageRef, val future: ImageRef)
 fun forProfile(p: PhoneProfile?): Selection {
  val available = p?.images().orEmpty()
  val pad = available.any { it.id == Images.ID_OXYGEN17_PAD }
  val phonePort = available.any { it.id == Images.ID_FIND_X9U_IN_1105 }
  val uiOnly = p?.id == Profiles.ID_GTA9_WIFI && pad && phonePort &&
      p.choice(Images.ID_LINEAGE) == null &&
      p.choice(Images.ID_FIND_X9U_IN_1105)?.packageSetId == PackageSets.ID_X9U_IN_1105_A16
  return Selection(if (uiOnly) Images.FIND_X9U_IN_1105 else Images.LINEAGE24,
      if (pad) Images.OXYGEN17_PAD else Images.FIND_X9U_IN_1105, uiOnly,
      Images.PIXELOS_ONYX, Images.OXYGEN16,
      if (available.any { it.id == Images.ID_NOTHING_ASTEROIDS }) Images.NOTHING_ASTEROIDS else Images.NOTHING_METROID,
      if (available.any { it.id == Images.ID_PIXEL18_PANTHER }) Images.PIXEL18_PANTHER else Images.ANDROID18_GSI)
 }
}
""")
testdir=root/'app-android/core/model/src/test/kotlin/com/fahadali/oneos/core/model'
(testdir/'GameXOSTabA9Test.kt').write_text("""package com.fahadali.oneos.core.model
import org.junit.Test
import org.junit.Assert.*
class GameXOSTabA9Test {
 @Test fun wifiTabletUsesExistingPhoneAndPadPorts() {
  val p = Profiles.resolve("SM-X110", "gta9wifi", "MT8781V/NA", Profiles.RELEASE).profile!!
  assertEquals(Profiles.ID_GTA9_WIFI, p.id)
  assertEquals(ImageChoice(Images.ID_OXYGEN17_PAD, PackageSets.ID_OXYGEN17_PAD, tested = false), p.choice(Images.ID_OXYGEN17_PAD))
  assertNull(p.choice(Images.ID_LINEAGE))
  assertEquals(ImageChoice(Images.ID_FIND_X9U_IN_1105, PackageSets.ID_X9U_IN_1105_A16, tested = false), p.choice(Images.ID_FIND_X9U_IN_1105))
  val selected = GameXOSCatalog.forProfile(p)
  assertTrue(selected.classicUiOnly)
  assertEquals(Images.ID_FIND_X9U_IN_1105, selected.classic.id)
  assertEquals(Images.ID_OXYGEN17_PAD, selected.next.id)
  val a37 = Profiles.resolve("SM-A376B", "a37x", "s5e8845", Profiles.RELEASE).profile!!
  assertFalse(GameXOSCatalog.forProfile(a37).classicUiOnly)
  assertEquals(Images.ID_LINEAGE, GameXOSCatalog.forProfile(a37).classic.id)
  val phone = GameXOSCatalog.forProfile(a37)
  assertEquals(Images.ID_PIXELOS_ONYX, phone.pure.id)
  assertEquals(Images.ID_OXYGEN16, phone.ultra.id)
  assertEquals(Images.ID_NOTHING_ASTEROIDS, phone.vision.id)
  assertEquals(Images.ID_PIXEL18_PANTHER, phone.future.id)
  assertTrue(listOf(phone.classic, phone.next, phone.pure, phone.ultra, phone.vision, phone.future).all { a37.choice(it.id) != null })
  assertEquals(Images.ID_PIXEL18_PANTHER, selected.future.id)
  assertNull(p.choice(selected.pure.id))
  assertNull(p.choice(selected.ultra.id))
  assertNull(p.choice(selected.vision.id))
  assertFalse(GameXOSCatalog.forProfile(null).classicUiOnly)
  assertNull(Profiles.resolve("SM-X110", "gta9wifi", "MT8781V/CA").profile)
 }
}
""")
 "$STAGE/.oneos_stage"; then
    GX_IMAGE=oxygenos17-opd2514
elif grep -qE '^  "image": "(pixelos17-onyx|oxygenos16-cph2745|nothingos5-asteroids|nothingos5-metroid|pixel18-panther|android18-gsi)",
case "$GX_IMAGE" in
    lineage24-infiniti) GX_APKS="" ;;
    coloros17-findx9u-in-1105|oxygenos17-opd2514) GX_APKS="'''+color_names+'''" ;;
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
# No separate gestures APK is included.
g=root/'app-android/app/build.gradle.kts'
replace(g,'versionCode = 219','versionCode = 225')
print("Dual guest APK staging configured; stock ColorOS image pins retained.")
# Retain the exact upstream device profile and package set.
phones=json.loads((root/'docs/devices.json').read_text())['phones']
tab=next(p for p in phones if p['id']=='gta9wifi')
assert tab['enabled'] and tab['model']=='SM-X110' and tab['codename']=='gta9wifi' and tab['chip']=='MT8781V/NA'
assert any(s['image']=='oxygenos17-opd2514' and s['set']=='oxygen17pad' and not s['tested'] for s in tab['systems'])
assert any(s['image']=='coloros17-findx9u-in-1105' and s['set']=='x9u-in-1105-a16' and not s['tested'] for s in tab['systems'])
assert not any(s['image']=='lineage24-infiniti' for s in tab['systems'])
model=root/'app-android/core/model/src/main/kotlin/com/fahadali/oneos/core/model'
(model/'GameXOSCatalog.kt').write_text("""package com.fahadali.oneos.core.model
/** Select only existing supported upstream image IDs, never change profile gates. */
object GameXOSCatalog {
 data class Selection(val classic: ImageRef, val next: ImageRef, val classicUiOnly: Boolean, val pure: ImageRef, val ultra: ImageRef, val vision: ImageRef, val future: ImageRef)
 fun forProfile(p: PhoneProfile?): Selection {
  val available = p?.images().orEmpty()
  val pad = available.any { it.id == Images.ID_OXYGEN17_PAD }
  val phonePort = available.any { it.id == Images.ID_FIND_X9U_IN_1105 }
  val uiOnly = p?.id == Profiles.ID_GTA9_WIFI && pad && phonePort &&
      p.choice(Images.ID_LINEAGE) == null &&
      p.choice(Images.ID_FIND_X9U_IN_1105)?.packageSetId == PackageSets.ID_X9U_IN_1105_A16
  return Selection(if (uiOnly) Images.FIND_X9U_IN_1105 else Images.LINEAGE24,
      if (pad) Images.OXYGEN17_PAD else Images.FIND_X9U_IN_1105, uiOnly,
      Images.PIXELOS_ONYX, Images.OXYGEN16,
      if (available.any { it.id == Images.ID_NOTHING_ASTEROIDS }) Images.NOTHING_ASTEROIDS else Images.NOTHING_METROID,
      if (available.any { it.id == Images.ID_PIXEL18_PANTHER }) Images.PIXEL18_PANTHER else Images.ANDROID18_GSI)
 }
}
""")
testdir=root/'app-android/core/model/src/test/kotlin/com/fahadali/oneos/core/model'
(testdir/'GameXOSTabA9Test.kt').write_text("""package com.fahadali.oneos.core.model
import org.junit.Test
import org.junit.Assert.*
class GameXOSTabA9Test {
 @Test fun wifiTabletUsesExistingPhoneAndPadPorts() {
  val p = Profiles.resolve("SM-X110", "gta9wifi", "MT8781V/NA", Profiles.RELEASE).profile!!
  assertEquals(Profiles.ID_GTA9_WIFI, p.id)
  assertEquals(ImageChoice(Images.ID_OXYGEN17_PAD, PackageSets.ID_OXYGEN17_PAD, tested = false), p.choice(Images.ID_OXYGEN17_PAD))
  assertNull(p.choice(Images.ID_LINEAGE))
  assertEquals(ImageChoice(Images.ID_FIND_X9U_IN_1105, PackageSets.ID_X9U_IN_1105_A16, tested = false), p.choice(Images.ID_FIND_X9U_IN_1105))
  val selected = GameXOSCatalog.forProfile(p)
  assertTrue(selected.classicUiOnly)
  assertEquals(Images.ID_FIND_X9U_IN_1105, selected.classic.id)
  assertEquals(Images.ID_OXYGEN17_PAD, selected.next.id)
  val a37 = Profiles.resolve("SM-A376B", "a37x", "s5e8845", Profiles.RELEASE).profile!!
  assertFalse(GameXOSCatalog.forProfile(a37).classicUiOnly)
  assertEquals(Images.ID_LINEAGE, GameXOSCatalog.forProfile(a37).classic.id)
  val phone = GameXOSCatalog.forProfile(a37)
  assertEquals(Images.ID_PIXELOS_ONYX, phone.pure.id)
  assertEquals(Images.ID_OXYGEN16, phone.ultra.id)
  assertEquals(Images.ID_NOTHING_ASTEROIDS, phone.vision.id)
  assertEquals(Images.ID_PIXEL18_PANTHER, phone.future.id)
  assertTrue(listOf(phone.classic, phone.next, phone.pure, phone.ultra, phone.vision, phone.future).all { a37.choice(it.id) != null })
  assertEquals(Images.ID_PIXEL18_PANTHER, selected.future.id)
  assertNull(p.choice(selected.pure.id))
  assertNull(p.choice(selected.ultra.id))
  assertNull(p.choice(selected.vision.id))
  assertFalse(GameXOSCatalog.forProfile(null).classicUiOnly)
  assertNull(Profiles.resolve("SM-X110", "gta9wifi", "MT8781V/CA").profile)
 }
}
""")
 "$STAGE/.oneos_stage"; then
    GX_IMAGE=gamexos-stock-ui
fi
case "$GX_IMAGE" in
    lineage24-infiniti) GX_APKS="" ;;
    coloros17-findx9u-in-1105|oxygenos17-opd2514) GX_APKS="'''+color_names+'''" ;;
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
# No separate gestures APK is included.
g=root/'app-android/app/build.gradle.kts'
replace(g,'versionCode = 219','versionCode = 225')
print("Dual guest APK staging configured; stock ColorOS image pins retained.")
# Retain the exact upstream device profile and package set.
phones=json.loads((root/'docs/devices.json').read_text())['phones']
tab=next(p for p in phones if p['id']=='gta9wifi')
assert tab['enabled'] and tab['model']=='SM-X110' and tab['codename']=='gta9wifi' and tab['chip']=='MT8781V/NA'
assert any(s['image']=='oxygenos17-opd2514' and s['set']=='oxygen17pad' and not s['tested'] for s in tab['systems'])
assert any(s['image']=='coloros17-findx9u-in-1105' and s['set']=='x9u-in-1105-a16' and not s['tested'] for s in tab['systems'])
assert not any(s['image']=='lineage24-infiniti' for s in tab['systems'])
model=root/'app-android/core/model/src/main/kotlin/com/fahadali/oneos/core/model'
(model/'GameXOSCatalog.kt').write_text("""package com.fahadali.oneos.core.model
/** Select only existing supported upstream image IDs, never change profile gates. */
object GameXOSCatalog {
 data class Selection(val classic: ImageRef, val next: ImageRef, val classicUiOnly: Boolean, val pure: ImageRef, val ultra: ImageRef, val vision: ImageRef, val future: ImageRef)
 fun forProfile(p: PhoneProfile?): Selection {
  val available = p?.images().orEmpty()
  val pad = available.any { it.id == Images.ID_OXYGEN17_PAD }
  val phonePort = available.any { it.id == Images.ID_FIND_X9U_IN_1105 }
  val uiOnly = p?.id == Profiles.ID_GTA9_WIFI && pad && phonePort &&
      p.choice(Images.ID_LINEAGE) == null &&
      p.choice(Images.ID_FIND_X9U_IN_1105)?.packageSetId == PackageSets.ID_X9U_IN_1105_A16
  return Selection(if (uiOnly) Images.FIND_X9U_IN_1105 else Images.LINEAGE24,
      if (pad) Images.OXYGEN17_PAD else Images.FIND_X9U_IN_1105, uiOnly,
      Images.PIXELOS_ONYX, Images.OXYGEN16,
      if (available.any { it.id == Images.ID_NOTHING_ASTEROIDS }) Images.NOTHING_ASTEROIDS else Images.NOTHING_METROID,
      if (available.any { it.id == Images.ID_PIXEL18_PANTHER }) Images.PIXEL18_PANTHER else Images.ANDROID18_GSI)
 }
}
""")
testdir=root/'app-android/core/model/src/test/kotlin/com/fahadali/oneos/core/model'
(testdir/'GameXOSTabA9Test.kt').write_text("""package com.fahadali.oneos.core.model
import org.junit.Test
import org.junit.Assert.*
class GameXOSTabA9Test {
 @Test fun wifiTabletUsesExistingPhoneAndPadPorts() {
  val p = Profiles.resolve("SM-X110", "gta9wifi", "MT8781V/NA", Profiles.RELEASE).profile!!
  assertEquals(Profiles.ID_GTA9_WIFI, p.id)
  assertEquals(ImageChoice(Images.ID_OXYGEN17_PAD, PackageSets.ID_OXYGEN17_PAD, tested = false), p.choice(Images.ID_OXYGEN17_PAD))
  assertNull(p.choice(Images.ID_LINEAGE))
  assertEquals(ImageChoice(Images.ID_FIND_X9U_IN_1105, PackageSets.ID_X9U_IN_1105_A16, tested = false), p.choice(Images.ID_FIND_X9U_IN_1105))
  val selected = GameXOSCatalog.forProfile(p)
  assertTrue(selected.classicUiOnly)
  assertEquals(Images.ID_FIND_X9U_IN_1105, selected.classic.id)
  assertEquals(Images.ID_OXYGEN17_PAD, selected.next.id)
  val a37 = Profiles.resolve("SM-A376B", "a37x", "s5e8845", Profiles.RELEASE).profile!!
  assertFalse(GameXOSCatalog.forProfile(a37).classicUiOnly)
  assertEquals(Images.ID_LINEAGE, GameXOSCatalog.forProfile(a37).classic.id)
  val phone = GameXOSCatalog.forProfile(a37)
  assertEquals(Images.ID_PIXELOS_ONYX, phone.pure.id)
  assertEquals(Images.ID_OXYGEN16, phone.ultra.id)
  assertEquals(Images.ID_NOTHING_ASTEROIDS, phone.vision.id)
  assertEquals(Images.ID_PIXEL18_PANTHER, phone.future.id)
  assertTrue(listOf(phone.classic, phone.next, phone.pure, phone.ultra, phone.vision, phone.future).all { a37.choice(it.id) != null })
  assertEquals(Images.ID_PIXEL18_PANTHER, selected.future.id)
  assertNull(p.choice(selected.pure.id))
  assertNull(p.choice(selected.ultra.id))
  assertNull(p.choice(selected.vision.id))
  assertFalse(GameXOSCatalog.forProfile(null).classicUiOnly)
  assertNull(Profiles.resolve("SM-X110", "gta9wifi", "MT8781V/CA").profile)
 }
}
""")
