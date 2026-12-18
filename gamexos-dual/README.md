# GameXOS dual preview
GameXOS Classic uses the verified System 4 LineageOS image. GameXOS Next uses the original upstream ColorOS 17 phone or Pad 4 guest image as appropriate. Stock image pins, native launcher, boot animation, setup wizard and compatibility checks remain unchanged. No separate gesture APK is built or staged; the original navigation infrastructure is retained. Existing GameXOS UI apps remain staged through the upstream OEM app mechanism. No automatic permission grants. Successful verified builds are published before the Telegram announcement. Hardware boot and navigation are unverified.

## Galaxy Tab A9 Wi-Fi (SM-X110)
Next selects the upstream Pad 4 image (oxygenos17-opd2514 / oxygen17pad). Exact device identity gta9wifi / MT8781V/NA. Classic UI Edition selects the existing ColorOS 17 phone image (coloros17-findx9u-in-1105 / x9u-in-1105-a16) with the existing GameXOS UI payload. It is explicitly labeled ColorOS base and is not a true LineageOS port. The actual LineageOS image remains unsupported on this tablet; no device gates, package guards, or image checks are changed.

## Collection Preview 4
Pure: PixelOS 17 (pixelos17-onyx). Ultra: OxygenOS 16 (oxygenos16-cph2745). Vision: Nothing OS 5 (Asteroids or Metroid according to profile). Future: Android 18 preview (Pixel 18 or GSI according to profile). All six cards retain upstream compatibility checks. Existing GameXOS UI apps are optional staged apps, not full rewritten system images. All combinations are experimental. No separate gesture APK or permission changes. SM-X110 release profile tests use Profiles.RELEASE because upstream test defaults omit the A16 opt-in choices.

## Collection Preview 5
Galaxy uses the existing upstream One UI 9.5 beta 2 image (oneui95-s948b, S948BXXU6ZZKU). The manager only offers it with a matching upstream profile and package set. Original Samsung launcher, SystemUI, boot animation and setup wizard remain untouched; existing optional GameXOS UI apps are staged using the same mechanism as the other guest images. No separate rewritten firmware, no physical-device validation. A37 and Tab A9 Wi-Fi have experimental upstream entries.
