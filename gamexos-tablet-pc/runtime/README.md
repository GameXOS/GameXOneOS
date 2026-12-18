# GameXOS PC: OneOS tablet runtime adapter

This is a host-side, offline compatibility adapter and optional APK packaging utility. GameXOS PC keeps the existing OneOS-managed ColorOS 17 guest and its original OS applications. It adds an original desktop companion to that guest through the ordinary Android package installer. The adapter does not boot or install a system, access the live OneOS stage, flash a partition, alter permissions, use a privileged package installer, replace a system launcher or disable the host/guest controls.

## Verified upstream source, not verified physical compatibility

The registry is derived from the enabled Galaxy Tab rows in [OneOS docs/devices.json at 02627f8e9f9349a10803b4ac0a454b841071aec4](https://github.com/fahadalijaved/OneOS/blob/02627f8e9f9349a10803b4ac0a454b841071aec4/docs/devices.json). The same commit is pinned by the GameXOS dual preview workflow. The registry records the exact model, codename, SoC, image ID and package-set ID, not guessed model prefixes. These are upstream enabled *catalog entries*, not demonstrated boots: every choice below is explicitly upstream-tested=false. The reference image name remains `oxygenos17-opd2514`, upstream's OnePlus Pad 4 ColorOS 17 guest, with set `oxygen17pad`. A9 variants additionally expose the ColorOS 17 Find X9 Ultra phone guest `coloros17-findx9u-in-1105` / `x9u-in-1105-a16` in the release catalog. The tablet guest is preferred for the desktop project; the phone guest is not claimed to be tablet-native.

| Device | Exact model | Codename | SoC |
|---|---|---|---|
| Galaxy Tab A9 Wi-Fi | SM-X110 | gta9wifi | MT8781V/NA |
| Galaxy Tab A9 cellular | SM-X115 | gta9 | MT8781V/CA |
| Galaxy Tab S9 | SM-X710 | gts9wifi | SM8550 |
| Galaxy Tab S9 Ultra | SM-X910 | gts9uwifi | SM8550 |
| Galaxy Tab S9 FE | SM-X510 | gts9fewifi | s5e8835 |
| Galaxy Tab S9 FE 5G | SM-X516 | gts9fe | s5e8835 |
| Galaxy Tab S9 FE+ | SM-X610 | gts9fepwifi | s5e8835 |
| Galaxy Tab S10 FE | SM-X520 | gts10fewifi | s5e8855 |
| Galaxy Tab S10 FE 5G | SM-X526 | gts10fe | s5e8855 |
| Galaxy Tab S10 FE+ | SM-X620 | gts10fepwifi | s5e8855 |
| Galaxy Tab S10 Lite | SM-X400 | gts10litewifi | s5e8835 |
| Galaxy Tab S10 Lite 5G | SM-X406 | gts10lite | s5e8835 |
| Galaxy Tab S11 | SM-X730 | gts11wifi | MT6991 |
| Galaxy Tab S11 Ultra | SM-X930 | gts11uwifi | MT6991 |
| Galaxy Tab S11 Ultra 5G | SM-X936 | gts11u | MT6991 |
| Galaxy Tab S12 Ultra | SM-X940 | gts12uwifi | MT6993 |

No inference is made for unlisted Tab A, S, FE or FE+ hardware, cellular suffixes or regional models. This includes, for example, SM-X216, SM-X616 and SM-X626. A similar model or a different chip is not enough. New candidates require a matching upstream source/pin and real-device validation; do not edit the upstream runtime's profile or safety checks to obtain a match. The cellular identity here is the pinned catalog's label and tuple, not a promise of cellular/IMS operation.

## Read-only preflight

On a Linux user-owned workstation where `jq` is installed, use exact host facts and a copy of the prepared stage marker provided from trusted existing OneOS tooling. The three allowed host facts are model, codename and chip only; no device identifier, serial, personal data, or raw logs. Do not use in-guest OEM identity properties as host facts: a guest may present a different OEM identity. A copy of `.oneos_stage` must be in upstream's exact `oneos.stage/2` canonical format (profile, image, set, versionCode, created). A valid-looking copy alone does not attest that the actual stage exists or is safe. OneOS's own `StageStatus.verify`, `SwitchGates` and root-side launch check remain authoritative and must still pass.

```sh
sh gamexos-tablet-pc/runtime/adapter.sh check host-facts.json stage-marker-copy.json
```

Successful output is an experimental catalog match, with `physicalBootVerified:false`, `actualOneOSStageVerified:false` and `upstreamSafetyGatesRequired:true`. It is not a launch permission, an official firmware certificate, or a device-boot test.

## User-opted package staging

For development/release validation, after independently obtaining trusted release checksums and verifying the actual build, `adapter.sh stage --opt-in` copies only the original GameXOS Desktop APK and optional GameXOS Device Tools APK into a new user-owned local folder. It checks the requested exact catalog tuple, SHA-256, APK signature integrity with Android SDK `apksigner`, and package identity with `aapt dump badging` (respectively `com.gamexos.desktop` and `com.gamexos.devicetools`). A SHA supplied by a caller confirms equality to that SHA, not publisher identity; debug signing is not a production trust anchor. It refuses root, a system path, a non-user-owned/writable parent, mismatches and existing destination folders. It does not place APKs in `STAGE/oem/app` or the verified upstream `files.sha256`. OneOS's `StageStatus.verify` expects precisely the upstream image's scripts/set; additional flat unverified APKs would conflict with that guard.

Use an existing local ordinary directory owned by the calling user. The exact syntax with both optional original packages is:

```sh
sh gamexos-tablet-pc/runtime/adapter.sh stage --opt-in \
  host-facts.json stage-marker-copy.json LOCAL_OUTPUT_PARENT \
  GameXOS-PC-Desktop.apk VERIFIED_DESKTOP_SHA256 \
  GameXOS-Device-Tools.apk VERIFIED_DIAGNOSTICS_SHA256
```

Set `ANDROID_BUILD_TOOLS` to the Android SDK build-tools directory containing `apksigner` and `aapt`, or make those installed tools available on PATH. Replace the checksum placeholders with the trusted release's exact lowercase SHA-256 values. Omit the final APK/checksum pair for the desktop-only bundle. A successful output directory `GameXOS-PC-<profile>` contains those APK copies, `SHA256SUMS` and `install-plan.json`, with `installPerformed:false`. The ordinary user must separately choose installation in their already working ColorOS guest; one can decline or later uninstall the companion. Do not use this adapter to sideload into the host One UI, modify a booted guest or approve a boot when the upstream manager blocks it.

## Samsung DeX compatibility and permissions

No proprietary Samsung DeX or ColorOS binaries, framework fragments, certificates, private APIs, or copied UI assets are included. There is no established permission to redistribute them or technical proof that DeX can run on ColorOS's distinct OEM framework. The original desktop companion uses public Android APIs; native app availability, window placement/freeform, input peripherals, display routing, notification/control settings and all base services require real-device verification. The desktop companion cannot guarantee direct opening of ColorOS's private Control Center or force global desktop mode. The current adapter cannot prove that all original base apps function; it leaves them unchanged.

## Tests

```sh
sh gamexos-tablet-pc/runtime/test.sh
sh gamexos-tablet-pc/runtime/adapter.sh verify-registry upstream-oneos/docs/devices.json
```

The first test verifies the 18 exact profile/image choices across 16 tab profiles, rejected models/SoCs/codenames/stages, duplicate or stale marker formats, set drift, explicit opt-in and rejection before copying. The second compares the pinned actual upstream device catalog; the caller must obtain that exact commit. The fixture is synthetic and is not evidence of a boot. CI may run the stage smoke with the actual APKs from the desktop/diagnostics build, again using an offline fixture. No hardware boot, window management, sensor behavior or device installation is exercised by those tests.
