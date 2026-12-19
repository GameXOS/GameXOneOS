"""Apply only to a disposable Manager build, after the existing seven guest cards + PC patch."""
import sys,json
from pathlib import Path
from PIL import Image,ImageDraw
root=Path(sys.argv[1])
full=root/'app-android/app/src/full'
ui=full/'kotlin/com/fahadali/oneos/ui/SystemsActivity.kt'
devices=json.loads((root/'docs/devices.json').read_text())['phones']
rows=[]
for path in sorted(Path(__file__).with_name('profiles').glob('*.json')):
    item=json.loads(path.read_text())
    a=item['android']
    d=next(x for x in devices if x['id']==a['id'])
    assert d['enabled'] and all(d[k]==a[k] for k in ('model','codename','chip'))
    assert item['windows']['installation'] is False
    rows.append('            "'+a['id']+'" -> if (android.os.Build.MODEL == "'+a['model']+'" && android.os.Build.DEVICE == "'+a['codename']+'") "'+item['windows']['status']+'" else null')
assert len(rows)==16
s=ui.read_text()
anchor='        currentEntries = entries'
assert s.count(anchor)==1
s=s.replace(anchor,'''        val windowsState = when (p?.id) {
'''+ '\n'.join(rows)+'''
            else -> null
        }
        if (windowsState != null) entries.add(CatalogEntry("Windows ARM64 · " + windowsState, null, R.drawable.gamexos_winarm_art, false))
'''+anchor)
anchor='        if (entry.art == R.drawable.gamexos_pc_art) {'
assert s.count(anchor)==1
s=s.replace(anchor,r'''        if (entry.art == R.drawable.gamexos_winarm_art) {
            badge.text = "Install blocked"
            val info = View.OnClickListener {
                val report = buildString {
                    appendLine(android.os.Build.MODEL + " / " + android.os.Build.DEVICE)
                    appendLine("Android kernel: " + System.getProperty("os.version"))
                    appendLine("Android ABIs: " + android.os.Build.SUPPORTED_ABIS.joinToString())
                    appendLine("Windows 11 / Tiny11 ARM64")
                    appendLine("No validated UEFI, ACPI, driver pack or dual boot test. Installation disabled.")
                    appendLine("USB inventory (Android only)")
                    try {
                        val usb = ctx.getSystemService(android.content.Context.USB_SERVICE) as? android.hardware.usb.UsbManager
                        val devices = usb?.deviceList?.values.orEmpty()
                        if (devices.isEmpty()) appendLine("No devices reported")
                        devices.forEach { dev -> appendLine("%04X:%04X".format(dev.vendorId, dev.productId)) }
                    } catch (_: SecurityException) { appendLine("USB access unavailable") }
                }
                android.app.AlertDialog.Builder(ctx).setTitle(entry.name).setMessage(report + "\nWoA Helper and WOA Tools: development references only. No verified SM-X610 firmware or drivers.")
                    .setPositiveButton(android.R.string.ok, null)
                    .setNeutralButton("WoA projects") { _, _ ->
                        android.app.AlertDialog.Builder(ctx).setTitle("WoA development references")
                            .setItems(arrayOf("WoA Helper fork", "WOA Tools fork")) { _, index ->
                                val url = if (index == 0) "https://github.com/GameXOS/woa-helper-for-gamexos" else "https://github.com/GameXOS/WOA-Tools-for-GameXOS"
                                try {
                                    ctx.startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse(url)))
                                } catch (_: android.content.ActivityNotFoundException) {
                                    android.widget.Toast.makeText(ctx, url, android.widget.Toast.LENGTH_LONG).show()
                                }
                            }.show()
                    }.show()
            }
            v.findViewById<View>(R.id.systems_more).visibility = View.GONE
            v.findViewById<View>(R.id.systems_features).visibility = View.GONE
            v.findViewById<Button>(R.id.systems_primary).apply {
                text = "Check hardware"
                setOnClickListener(info)
            }
            v.setOnClickListener(info)
            return v
        }
'''+anchor)
ui.write_text(s)
g=root/'app-android/app/build.gradle.kts'
assert g.read_text().count('versionCode = 227')==1
g.write_text(g.read_text().replace('versionCode = 227','versionCode = 228'))
im=Image.new('RGB',(540,960))
draw=ImageDraw.Draw(im)
for y in range(960):
    t=1-abs(y-400)/600
    draw.line((0,y,540,y),(12,int(22+65*t),int(50+100*t)))
for i in range(3):
    y=395-i*38
    draw.line([(135,y),(270,y+68),(405,y)],fill=['#65BBED','#53E5DA','#ECFFFF'][i],width=13)
im.save(full/'res/drawable-nodpi/gamexos_winarm_art.png')

# Make the existing GameXOS PC preview card device-aware. This is an information
# and download-evidence screen only: it never installs, flashes or boots an image.
s=ui.read_text()
old = """            val openPortal = View.OnClickListener {
                val url = android.net.Uri.parse("https://gamexos.github.io/OneiOS/#pc")
                try {
                    ctx.startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW, url))
                } catch (_: android.content.ActivityNotFoundException) {
                    android.widget.Toast.makeText(ctx, url.toString(), android.widget.Toast.LENGTH_LONG).show()
                }
            }"""
new = r'''            val openPortal = View.OnClickListener {
                val dm = ctx.resources.displayMetrics
                val exactTarget = android.os.Build.MODEL == "SM-X610" && android.os.Build.DEVICE == "gts9fepwifi"
                val resolution = dm.widthPixels.toString() + " × " + dm.heightPixels.toString()
                val details = buildString {
                    appendLine("Detected: " + android.os.Build.MODEL + " / " + android.os.Build.DEVICE)
                    appendLine("Display: " + resolution + " px · " + dm.densityDpi + " dpi")
                    appendLine(if (exactTarget) "Profile: Galaxy Tab S9 FE+ (SM-X610) — experimental match" else "Profile: this device has no verified GameXOS PC hardware match")
                    appendLine("")
                    appendLine("GameXOS PC System Candidate")
                    appendLine("Offline ext4 candidate assembled and checksum-verified in CI.")
                    appendLine("Not boot-tested, not registered in OneOS, and not approved for automatic installation.")
                    appendLine("The full base image is not in the public release; redistribution permission is still unconfirmed.")
                    appendLine("")
                    appendLine("The card reads the current display metrics and uses the app's responsive layout. It does not change Android's system resolution.")
                }
                android.app.AlertDialog.Builder(ctx)
                    .setTitle("GameXOS PC · Experimental")
                    .setMessage(details)
                    .setPositiveButton("Public preview details") { _, _ ->
                        val url = android.net.Uri.parse("https://github.com/GameXOS/OneiOS/releases/tag/gamexos-tablet-pc-preview-3")
                        ctx.startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW, url))
                    }
                    .setNeutralButton("Candidate Actions artifact") { _, _ ->
                        val url = android.net.Uri.parse("https://github.com/GameXOS/OneiOS/actions/runs/50321559346")
                        ctx.startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW, url))
                    }
                    .setNegativeButton(android.R.string.cancel, null)
                    .show()
            }'''
assert s.count(old)==1, ("PC preview handler not unique",s.count(old))
s=s.replace(old,new,1)
ui.write_text(s)

