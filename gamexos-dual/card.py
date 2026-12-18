#!/usr/bin/env python3
"""UI-only patch for the already published Experimental 3 image."""
import pathlib,sys,subprocess,hashlib
root=pathlib.Path(sys.argv[1]).resolve()
here=pathlib.Path(__file__).resolve().parent.parent
ui=root/"app-android/app/src/full/kotlin/com/fahadali/oneos/ui"
res=root/"app-android/app/src/full/res/drawable-nodpi"
res.mkdir(parents=True,exist_ok=True)
video=here/"island/intro.mp4"
assert hashlib.sha256(video.read_bytes()).hexdigest()=="dadf6a2a47955f8c71cf5c7ab9882ec5f6847379b6454c5c1845b379ccba3e09"
# The supplied 4.97-second video has no audio. Preserve its frames as a
# looping animated drawable, so Android's shared artwork transitions work.
subprocess.run(["ffmpeg","-v","error","-y","-i",str(video),"-an","-c:v","libwebp_anim","-loop","0","-quality","85",str(res/"gamexos_card_motion.webp")],check=True)
subprocess.run(["ffmpeg","-v","error","-y","-ss","2","-i",str(video),"-frames:v","1",str(res/"gamexos_card_poster.png")],check=True)
assert (res/"gamexos_card_motion.webp").stat().st_size>0
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)
p=ui/"SystemsActivity.kt"
s=p.read_text()
start=s.index("        // 0.5.27: HyperOS 4 Global",s.index("private fun redraw"))
end=s.index("        currentEntries = entries",start)
s=s[:start]+'''        // GameXOS only. A missing profile remains unsupported; never offer another image
        // or change the upstream profile, image hash, package set or launch checks.
        val selection = com.fahadali.oneos.core.model.GameXOSCatalog.forProfile(p)
        val lineage = selection.classic
        val color = selection.next
        val entries = mutableListOf(
            CatalogEntry(if (selection.classicUiOnly) "GameXOS · Classic UI (ColorOS base)" else "GameXOS · Classic", lineage, R.drawable.os_lineage, available.any { it.id == lineage.id }),
            CatalogEntry("GameXOS · Next", color, R.drawable.gamexos_next_art, available.any { it.id == color.id }),
            CatalogEntry("GameXOS · Pure", selection.pure, R.drawable.gamexos_pure_art, available.any { it.id == selection.pure.id }),
            CatalogEntry("GameXOS · Ultra", selection.ultra, R.drawable.gamexos_ultra_art, available.any { it.id == selection.ultra.id }),
            CatalogEntry("GameXOS · Vision", selection.vision, R.drawable.gamexos_vision_art, available.any { it.id == selection.vision.id }),
            CatalogEntry("GameXOS · Future", selection.future, R.drawable.gamexos_future_art, available.any { it.id == selection.future.id }),
            CatalogEntry("GameXOS · Galaxy", selection.galaxy, R.drawable.gamexos_galaxy_art, available.any { it.id == selection.galaxy.id })
        )
        if (com.fahadali.oneos.core.model.GameXOSCatalog.showPc(p)) {
            entries.add(CatalogEntry("GameXOS PC", null, R.drawable.gamexos_pc_art, false))
        }

'''+s[end:]
s=once(s,"newLook = com.fahadali.oneos.session.SessionPrefs.newLook(view.context)","newLook = false // A single card has no rotating drum.")
s=once(s,"        if (view != null && com.fahadali.oneos.session.SessionPrefs.newLook(requireContext()) != newLook) { requireActivity().recreate(); return }","        // The GameXOS card uses one fixed layout in both interface styles.")
s=once(s,"override fun getItemCount() = Int.MAX_VALUE","override fun getItemCount() = entries.size")
s=once(s,"val entry = entries[position % entries.size]","val entry = entries[position]")
s=once(s,"            val family = CarouselSelection.family(ctx)\n            val selected = entries.indexOfFirst { it.image?.family == family }.takeIf { it >= 0 } ?: 2\n            val target = Int.MAX_VALUE / 2 - (Int.MAX_VALUE / 2 % entries.size) + selected","            val target = entries.indexOfFirst { it.supported && it.image?.family == CarouselSelection.family(ctx) }.takeIf { it >= 0 } ?: entries.indexOfFirst { it.supported }.coerceAtLeast(0)")
s=once(s,"if (entry.art != 0) bindArtwork(entry.art) else bind(image)","if (entry.art == R.drawable.os_lineage) bindGameXOSAnimation() else if (entry.art != 0) bindArtwork(entry.art) else bind(image)")
# Full-width item with its existing margin, no duplicated adjacent cards.
a=s.index("        val widthLimit = if (newLook)",s.index("private fun cardSize"))
b=s.index("        val width = ",a)
s=s[:a]+"""        val widthLimit = (viewport - 2 * cardSideMargin()).coerceAtLeast(1)
"""+s[b:]
# Allow the card to center within its viewport, including tablets.
s=once(s,"val side = cardSideMargin()","val side = maxOf(cardSideMargin(), (carousel.width - width) / 2)")
s=once(s,"marginStart = cardSideMargin(); marginEnd = cardSideMargin()","marginStart = maxOf(cardSideMargin(), (carousel.width - width) / 2); marginEnd = marginStart")
s=once(s,"manager.scrollToPositionWithOffset(target, (carousel.width - width - 2 * cardSideMargin()) / 2)","manager.scrollToPositionWithOffset(target, 0)")
s=once(s,"manager.scrollToPositionWithOffset(selected, (carousel.width - width - 2 * cardSideMargin()) / 2)","manager.scrollToPositionWithOffset(selected, 0)")
s=once(s,"p?.choice(image?.id.orEmpty())?.tested == true -> R.string.catalog_optimised","false -> R.string.catalog_optimised // Both derivative UI combinations are experimental.")
s=once(s,'        v.contentDescription = entry.name','        v.contentDescription = entry.name\n        v.findViewById<TextView>(R.id.gamexos_card_title).text = entry.name')
anchor='        if (image == null || !entry.supported) {'
s=once(s,anchor,'''        if (entry.art == R.drawable.gamexos_pc_art) {
            badge.text = getString(R.string.catalog_experimental)
            val openPortal = View.OnClickListener {
                val url = android.net.Uri.parse("https://gamexos.github.io/OneiOS/#pc")
                try {
                    ctx.startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW, url))
                } catch (_: android.content.ActivityNotFoundException) {
                    android.widget.Toast.makeText(ctx, url.toString(), android.widget.Toast.LENGTH_LONG).show()
                }
            }
            v.findViewById<View>(R.id.systems_more).visibility = View.GONE
            v.findViewById<View>(R.id.systems_features).visibility = View.GONE
            v.findViewById<Button>(R.id.systems_primary).apply {
                text = "PC preview details"
                setOnClickListener(openPortal)
            }
            v.setOnClickListener(openPortal)
            return v
        }
'''+anchor)
p.write_text(s)
layout=root/"app-android/app/src/full/res/layout/systems_card.xml"
layout.write_text(once(layout.read_text(),'        <androidx.appcompat.widget.AppCompatButton\n            android:id="@+id/systems_features"','''        <TextView
            android:id="@+id/gamexos_card_title"
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:layout_marginBottom="16dp"
            android:paddingHorizontal="20dp"
            android:paddingVertical="10dp"
            android:gravity="center"
            android:background="@drawable/catalog_overlay_bg"
            android:textColor="#FFFFFF"
            android:textStyle="bold"
            android:textSize="24sp" />

        <androidx.appcompat.widget.AppCompatButton
            android:id="@+id/systems_features"'''))
# Original artwork for Next: blue/purple gradient with a distinct ring emblem.
# This is card artwork only; the guest's stock boot animation is unchanged.
from PIL import Image, ImageDraw
import math
w,h=540,1000
im=Image.new("RGB",(w,h))
pixels=im.load()
for y in range(h):
    for x in range(w):
        g=math.exp(-(((x-390)/320)**2+((y-390)/440)**2))
        q=math.exp(-(((x-85)/270)**2+((y-700)/350)**2))
        pixels[x,y]=(int(9+53*g+12*q),int(12+38*g+53*q),int(29+111*g+68*q))
draw=ImageDraw.Draw(im)
cx,cy=270,430
for radius,start,end,color in [(112,238,380,"#8CB7FF"),(93,112,258,"#B7A0FF"),(73,0,143,"#65E5EF")]:
    draw.arc((cx-radius,cy-radius,cx+radius,cy+radius),start,end,fill=color,width=14)
draw.line((cx+14,cy,cx+77,cy),fill="#65E5EF",width=14)
im.save(res/"gamexos_next_art.png")
# Unique, original graphic for every new card; no OEM marks.
for name,base,light,accent,shape in [
    ("pc",(6,18,37),(19,99,125),"#82FFE3","desktop"),
    ("pure",(8,32,39),(25,112,96),"#9CF8D4","diamond"),
    ("ultra",(34,15,15),(133,47,22),"#FFC384","bolt"),
    ("vision",(20,21,30),(73,65,95),"#F4EBFF","orbit"),
    ("future",(12,18,52),(50,69,156),"#99CFFF","star"),
    ("galaxy",(12,16,35),(45,82,145),"#D3E4FF","galaxy"),
]:
    im=Image.new("RGB",(w,h))
    px=im.load()
    for y in range(h):
        for x in range(w):
            f=math.exp(-(((x-270)/310)**2+((y-410)/380)**2))
            px[x,y]=tuple(int(base[i]+(light[i]-base[i])*f) for i in range(3))
    d=ImageDraw.Draw(im)
    cx,cy=270,410
    if shape=="desktop":
        d.rounded_rectangle((138,311,402,482),radius=22,outline=accent,width=11)
        d.line([(270,482),(270,513)],fill=accent,width=10)
        d.rounded_rectangle((212,510,328,519),radius=4,fill=accent)
        for i in range(5):
            x=207+i*27
            d.rounded_rectangle((x,441,x+18,459),radius=5,fill="#FFFFFF" if i==2 else accent)
    elif shape=="diamond":
        d.line([(cx,cy-118),(cx+118,cy),(cx,cy+118),(cx-118,cy),(cx,cy-118)],fill=accent,width=13)
        d.ellipse((cx-38,cy-38,cx+38,cy+38),outline=accent,width=10)
    elif shape=="bolt":
        d.polygon([(cx+30,cy-140),(cx-90,cy+22),(cx-12,cy+22),(cx-30,cy+140),(cx+90,cy-22),(cx+12,cy-22)],fill=accent)
    elif shape=="orbit":
        d.ellipse((cx-114,cy-114,cx+114,cy+114),outline=accent,width=12)
        d.ellipse((cx-38,cy-38,cx+38,cy+38),fill=accent)
        d.ellipse((cx+78,cy-83,cx+106,cy-55),fill=accent)
    elif shape=="galaxy":
        for radius, angle in [(124,0),(94,55),(63,110)]:
            d.arc((cx-radius,cy-radius,cx+radius,cy+radius),angle,angle+285,fill=accent,width=11)
        d.ellipse((cx-16,cy-16,cx+16,cy+16),fill=accent)
        d.ellipse((cx+86,cy-91,cx+104,cy-73),fill="#91B7FF")
    else:
        d.polygon([(cx,cy-142),(cx+28,cy-28),(cx+142,cy),(cx+28,cy+28),(cx,cy+142),(cx-28,cy+28),(cx-142,cy),(cx-28,cy-28)],fill=accent)
    im.save(res/("gamexos_"+name+"_art.png"))
p=ui/"OsArtworkView.kt"
s=p.read_text()
s=once(s,"    private var artwork = 0",'''    private var cardMotion: android.graphics.drawable.AnimatedImageDrawable? = null
    private var isGameXOSCard = false
    private var artwork = 0

    fun bindGameXOSAnimation() {
        cardMotion?.stop()
        isGameXOSCard = true
        family = SystemFamily.LINEAGE
        scaleType = ScaleType.FIT_CENTER
        setBackgroundColor(android.graphics.Color.BLACK)
        setImageResource(R.drawable.gamexos_card_poster)
        val motion = runCatching {
            android.graphics.ImageDecoder.decodeDrawable(
                android.graphics.ImageDecoder.createSource(resources, R.drawable.gamexos_card_motion)
            ) as android.graphics.drawable.AnimatedImageDrawable
        }.getOrNull()
        cardMotion = motion
        if (motion != null) {
            motion.repeatCount = android.graphics.drawable.AnimatedImageDrawable.REPEAT_INFINITE
            setImageDrawable(motion)
            if (isAttachedToWindow && isShown && windowVisibility == VISIBLE) motion.start()
        }
    }

    override fun onAttachedToWindow() {
        super.onAttachedToWindow()
        if (isShown && windowVisibility == VISIBLE) cardMotion?.start()
    }

    override fun onVisibilityAggregated(isVisible: Boolean) {
        super.onVisibilityAggregated(isVisible)
        if (isVisible && isAttachedToWindow) cardMotion?.start() else cardMotion?.stop()
    }

    override fun onDetachedFromWindow() {
        cardMotion?.stop()
        super.onDetachedFromWindow()
    }''')
s=once(s,"    fun bindArtwork(resource: Int) {\n        if (artwork == resource) return",'''    fun bindArtwork(resource: Int) {
        if (isGameXOSCard) {
            cardMotion?.stop()
            cardMotion = null
            isGameXOSCard = false
            artwork = 0
            rendered = 0
            setBackgroundResource(R.drawable.catalog_card_bg)
        }
        if (artwork == resource) return''')
s=once(s,"        if (artwork == 0) return","        if (isGameXOSCard || artwork == 0) return")
p.write_text(s)
g=root/"app-android/app/build.gradle.kts"
g.write_text(once(g.read_text(),'versionName = "0.5.76-gamexos-experimental3"','versionName = "0.5.76-gamexos-multi-preview5"'))
print("Seven guest cards, tablet-only PC information card and seven static artworks; Classic animation retained.")
