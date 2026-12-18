# GameXOS PC Open Edition — Android 17 image candidate

This experiment selects an open-source Android/LineageOS direction. The previously
pinned OneOS LineageOS 24 OnePlus 15 base is used **only as an offline test input**;
it is not a Tab A9/Tab S image or proof of an open-source-only binary distribution.
No OPPO or Samsung firmware files are copied. The original unprivileged GameXOS
desktop and 11 companion/diagnostics APKs, plus the original Aurora Array animation,
are layered into a COPY of the existing raw ext4 system image.

Public distribution consists of original GameXOS source, the product-layer ZIP,
the original ext4 additions image (not flashable), and the reconstruction builder.
The full offline candidate is not published because redistribution rights for every
component of the mirrored base have not been established. The build report records
the real candidate hashes and size. The builder may be run by someone with an
authorized local copy of the exact pinned base; it refuses all other bytes and
produces a new verified .img.gz on a regular filesystem. It never writes devices,
changes bootloader or SELinux policy, disables verifiers, or registers the image
in OneOS. No actual tablet boot or ABI compatibility is asserted.

The 16 existing tablet candidate profiles concern the stock Pad 4 path, not this
new image. Each new image/device pair would need a matching upstream profile,
package set, verified runtime and physical test before enabling a real PC card.
The manager's PC preview card must link to information only; no unsupported
switch or image substitution is added. Existing Next/Galaxy/Classic choices remain.

To build from a previously obtained and authorized exact base copy, unpack the
original builder bundle to a new local folder and run the included compose.py
with --base, --payload and --out. It requires Python 3, e2fsprogs and gzip.
It verifies compressed/raw base checksums, exact original payload manifest,
e2fsck before and after, preinstalled APK/animation bytes and gzip round-trip.
The original Android framework and app entries are preserved, and the original
system Home remains user-selectable. The candidate is not a flashed ROM.
