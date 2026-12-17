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
        val lineage = Images.LINEAGE24
        val color = if (available.any { it.id == Images.ID_OXYGEN17_PAD }) Images.OXYGEN17_PAD else Images.FIND_X9U_IN_1105
        val entries = listOf(
            CatalogEntry("GameXOS · LineageOS", lineage, R.drawable.os_lineage, available.any { it.id == lineage.id }),
            CatalogEntry("GameXOS · ColorOS 17", color, R.drawable.os_coloros, available.any { it.id == color.id })
        )

'''+s[end:]
s=once(s,"newLook = com.fahadali.oneos.session.SessionPrefs.newLook(view.context)","newLook = false // A single card has no rotating drum.")
s=once(s,"        if (view != null && com.fahadali.oneos.session.SessionPrefs.newLook(requireContext()) != newLook) { requireActivity().recreate(); return }","        // The GameXOS card uses one fixed layout in both interface styles.")
s=once(s,"override fun getItemCount() = Int.MAX_VALUE","override fun getItemCount() = entries.size")
s=once(s,"val entry = entries[position % entries.size]","val entry = entries[position]")
s=once(s,"            val family = CarouselSelection.family(ctx)\n            val selected = entries.indexOfFirst { it.image?.family == family }.takeIf { it >= 0 } ?: 2\n            val target = Int.MAX_VALUE / 2 - (Int.MAX_VALUE / 2 % entries.size) + selected","            val target = entries.indexOfFirst { it.supported && it.image?.family == CarouselSelection.family(ctx) }.takeIf { it >= 0 } ?: entries.indexOfFirst { it.supported }.coerceAtLeast(0)")
s=once(s,"if (entry.art != 0) bindArtwork(entry.art) else bind(image)","if (image?.id == Images.ID_LINEAGE) bindGameXOSAnimation() else if (entry.art != 0) bindArtwork(entry.art) else bind(image)")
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
p.write_text(s)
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
g.write_text(once(g.read_text(),'versionName = "0.5.76-gamexos-experimental3"','versionName = "0.5.76-gamexos-dual-preview"'))
print("Single GameXOS card, exact supplied animation source, no guest image changes.")
