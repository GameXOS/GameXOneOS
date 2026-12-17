#!/usr/bin/env python3
"""Create a dedicated OneOS test build using the exact verified GameXOS preview.
Keep the Lineage package set, profile gates and both image integrity checks."""
import gzip, hashlib, json, pathlib, re, sys
root=pathlib.Path(sys.argv[1]).resolve()
image=pathlib.Path(sys.argv[2]).resolve()
out=pathlib.Path(sys.argv[3]).resolve()
out.mkdir(parents=True, exist_ok=True)
tag="gamexos-a37-preview-1"
url="https://github.com/GameXOS/OneiOS/releases/download/"+tag+"/GameXOS-preview.img.gz"
def digest(f):
    h=hashlib.sha256(); size=0
    for chunk in iter(lambda:f.read(1024*1024),b""):
        h.update(chunk); size+=len(chunk)
    return size,h.hexdigest()
with image.open("rb") as f: gz_size,gz_sha=digest(f)
with gzip.open(image,"rb") as f:
    header=f.read(2048)
    if header[1080:1082]!=b"\x53\xef": raise SystemExit("not raw ext4")
with gzip.open(image,"rb") as f: raw_size,raw_sha=digest(f)
meta=dict(line.split("=",1) for line in (image.parent/"image-info.txt").read_text().splitlines() if "=" in line)
assert meta["raw_sha256"]==raw_sha and int(meta["raw_bytes"])==raw_size
assert meta["preview_only"]=="true" and meta["runtime_tested"]=="false"
assert raw_size==2327068672+256*1024**2
def once(s,a,b):
    if s.count(a)!=1: raise ValueError("expected one occurrence: "+a)
    return s.replace(a,b,1)
model=root/"app-android/core/model/src/main/kotlin/com/fahadali/oneos/core/model"
p=model/"Images.kt"
s=p.read_text()
start=s.index("    val LINEAGE24 = ImageRef(")
end=s.index("\n    )",start)+len("\n    )")
block=s[start:end]
oldgz="20fdf29d8dae4579b28608b7d94b6355cc720964994a4c130d34bb6568354c33"
oldraw="f1ce7c1add2dae73c681b29ccb86068864d5f42886bc1c22d249891f3bdf6261"
changes=[
('label = "LineageOS 24, OnePlus 15 build"', 'label = "GameXOS Android 17 preview, LineageOS base"'),
('name = "LineageOS 24"', 'name = "GameXOS"'),
('variant = null', 'variant = "A37 preview"'),
('blurb = "LineageOS 24 (Android 17) from the OnePlus 15. Experimental. Google apps come from One UI."', 'blurb = "GameXOS preview for Galaxy A37. Guest boot is unverified. Uses the existing LineageOS package set."'),
('downloadUrl = SHARED_FOLDER_URL', 'downloadUrl = "'+url+'"'),
('gzName = "OneOS_LineageOS24_OnePlus15.img.gz"', 'gzName = "GameXOS-preview.img.gz"'),
('gzBytes = 1_076_352_597L','gzBytes = '+str(gz_size)+'L'),
(oldgz,gz_sha),
('rawBytes = 2_327_068_672L','rawBytes = '+str(raw_size)+'L'),
(oldraw,raw_sha),
]
for a,b in changes: block=once(block,a,b)
block=re.sub(r'(?m)^        testedOn = "[^"]+",.*$', '        testedOn = null, // Modified image has not been booted.',block)
assert "testedOn = null," in block
s=s[:start]+block+s[end:]
s=once(s,'val mirrorUrl: String get() = "${Images.MIRROR_FILES_URL}$gzName/download"','val mirrorUrl: String get() = if (id == Images.ID_LINEAGE) requireNotNull(downloadUrl) else "${Images.MIRROR_FILES_URL}$gzName/download"')
p.write_text(s)
p=root/"app-android/app/src/full/assets/root/oneos_root.sh"
s=p.read_text()
s=once(s,'lineage24-infiniti) echo "2327068672 '+oldraw+'" ;;','lineage24-infiniti) echo "'+str(raw_size)+' '+raw_sha+'" ;;')
# A37 remains mapped to upstream Lineage set; no new root, device, or bypass path.
assert '"a37 lineage24-infiniti") echo lineage ;;' in s
assert 'a37) echo "SM-A376 a37x s5e8845 bar" ;;' in s
p.write_text(s)
# Contributor patches for the stock image cannot be applied to this derivative.
# Do not change the contributors' recorded hashes or relax Gradle verification.
registry=root/"app-android/packages/patch-sources.json"
data=json.loads(registry.read_text())
removed=0
for contributor in data["contributors"]:
    targets=contributor.get("targets",[])
    keep=[t for t in targets if t["image"]!="lineage24-infiniti"]
    removed+=len(targets)-len(keep)
    contributor["targets"]=keep
data["contributors"]=[c for c in data["contributors"] if c.get("discover") or c["targets"]]
assert removed==1, "unexpected upstream patch registry; review required"
registry.write_text(json.dumps(data,indent=2)+"\n")
print("Excluded 1 incompatible stock-Lineage contributor patch target; image integrity checks unchanged.")
# Refresh literal test expectations for the changed catalog record; do not remove tests.
for p in (root/"app-android").rglob("*.kt"):
    if "test" not in p.parts: continue
    s=p.read_text()
    t=s.replace("OneOS_LineageOS24_OnePlus15.img.gz","GameXOS-preview.img.gz").replace(oldgz,gz_sha).replace(oldraw,raw_sha)
    t=t.replace('assertEquals("LineageOS 24", Images.LINEAGE24.name)','assertEquals("GameXOS", Images.LINEAGE24.name)')
    t=t.replace("1_076_352_597L",str(gz_size)+"L").replace("2_327_068_672L",str(raw_size)+"L")
    if t!=s:p.write_text(t)
# The modified guest has never booted; do not inherit stock Lineage's tested flag.
p=model/"Profiles.kt"
p.write_text(once(p.read_text(),"LINEAGE_CHOICE.copy(tested = true)","LINEAGE_CHOICE"))
testdir=root/"app-android/core/model/src/test/kotlin/com/fahadali/oneos/core/model"
p=testdir/"ProfilesTest.kt"
s=p.read_text()
s=once(s,"lineage.copy(tested = true),","lineage,")
s=once(s,"tested = p.id == Profiles.ID_F8U), p.choice(Images.ID_LINEAGE)","tested = false), p.choice(Images.ID_LINEAGE)")
p.write_text(s)
p=testdir/"CompatEvaluatorTest.kt"
s=p.read_text()
s=once(s,"; LineageOS 24; Nothing OS 5.0","; Nothing OS 5.0")
s=once(s,"LineageOS 24 on the Z Fold (F8U); ","")
p.write_text(s)
# Generate the checked-in documentation and resource snapshots using the upstream
# model's own generators, then run all original assertions against the new files.
p=testdir/"GameXOSGenerateSnapshotsTest.kt"
p.write_text('''package com.fahadali.oneos.core.model
import org.junit.Test
import java.io.File
class GameXOSGenerateSnapshotsTest {
    @Test fun generateDocsAndEnglishResources() {
        File("../../../docs/devices.json").writeText(DeviceList.json(profiles = Profiles.RELEASE))
        File("../../../docs/download-images.md").writeText(ImageGuide.markdown(profiles = Profiles.RELEASE))
        val source = File("../../app/src/main/res/values/strings_model.xml")
        val old = "LineageOS 24 (Android 17) from the OnePlus 15. Experimental. Google apps come from One UI."
        val before = source.readText()
        check(old in before || Images.LINEAGE24.blurb in before)
        source.writeText(before.replace(old, Images.LINEAGE24.blurb))
    }
}
''')
# Dedicated regression test: catalog, A37 choice, release URL and exact pins.
p=root/"app-android/core/model/src/test/kotlin/com/fahadali/oneos/core/model/GameXOSPreviewTest.kt"
p.write_text(f'''package com.fahadali.oneos.core.model
import org.junit.Test
import org.junit.Assert.*
class GameXOSPreviewTest {{
    @Test fun imageAndA37Profile() {{
        val image = Images.LINEAGE24
        assertEquals("GameXOS", image.name)
        assertEquals("{url}", image.downloadUrl)
        assertEquals(image.downloadUrl, image.mirrorUrl)
        assertTrue(image.gzMatches({gz_size}L, "{gz_sha}"))
        assertTrue(image.rawMatches({raw_size}L, "{raw_sha}"))
        assertFalse(image.rawMatches({raw_size}L, "{oldraw}"))
        assertNull(image.testedOn)
        val profile = Profiles.resolve("SM-A376B", "a37x", "s5e8845").profile!!
        assertEquals(Profiles.ID_A37, profile.id)
        assertEquals(PackageSets.ID_LINEAGE, profile.choice(Images.ID_LINEAGE)?.setId)
    }}
}}
'''.replace("?.setId","?.packageSetId"))
# Use an existing test's exact ImageChoice field accessor if naming differs.
profile_text=(model/"Profiles.kt").read_text()
if "val packageSetId:" not in profile_text:
    p.write_text(p.read_text().replace('assertEquals(PackageSets.ID_LINEAGE, profile.choice(Images.ID_LINEAGE)?.packageSetId)','assertEquals(ImageChoice(Images.ID_LINEAGE, PackageSets.ID_LINEAGE, tested = false), profile.choice(Images.ID_LINEAGE))'))
# Clearly distinguish this fork build; keep upstream updater/overlay locations unchanged.
p=root/"app-android/app/build.gradle.kts"
s=p.read_text()
s=once(s,'versionName = "0.5.76"','versionName = "0.5.76-gamexos-preview1"')
p.write_text(s)
(out/"gamexos-image.json").write_text(json.dumps(dict(id="lineage24-infiniti",name="GameXOS",base="LineageOS 24",sdk=37,release_url=url,gz_bytes=gz_size,gz_sha256=gz_sha,raw_bytes=raw_size,raw_sha256=raw_sha,a37_boot_tested=False,preview_only=True),indent=2)+"\n")
print((out/"gamexos-image.json").read_text())
