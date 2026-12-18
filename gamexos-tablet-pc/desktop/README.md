# GameXOS PC — tablet desktop shell (preview 3)

This is an original, optional, ordinary Android launcher/desktop activity for
the **ColorOS 17 + OneOS** tablet project. It does not copy Samsung DeX, import
Samsung system components, patch WindowManager, disable the stock launcher or
replace any ColorOS application or system service. No Debian image is involved.

## Functions

- Compact centered dock, permission-free runtime InputManager listener for real keyboard, mouse and touchpad changes, touchscreen capability and display detection. No OEM desktop-exit button; native Android navigation and default Home settings are preserved.

- Icon-oriented desktop with actual installed-app icons, compact taskbar and original movable, resizable, maximizable Notes/Display tools inside GameXOS. Notes save only in local app preferences.
- Native desktop dialog uses scoped package visibility for the officially listed One UI Home package and observational legacy DeX package indicators. Only a system/updated system, enabled and exported Home activity on a Samsung-reported runtime is offered for explicit launch. DeX is enabled only through the actual Samsung system’s own UI when supported. No firmware identity spoofing, OEM binary copying or cross-guest access.
- Optional [Android source-product layer](../system-layer/README.md) supplies original preview APK preinstall modules for an authorized source build; not an OS image.

- Adaptive desktop, installed-app drawer, search and locally pinned taskbar
  shortcuts; no fictitious installed apps. All launches resolve actual Android
  launcher activities.
- Native Android focus, keyboard, mouse and touch/touchpad behavior. Ctrl+K
  focuses app search; Esc returns to the desktop; select an app and press P
  or long-press to pin/unpin (up to six).
- Auto-detect display geometry, density-independent workspace width, refresh
  rate and available non-private displays. A user can explicitly request app
  launch on another detected display. Android may reject or ignore launch
  display requests; an explicit fallback is offered on rejection.
- Optional proportional freeform launch bounds when Android advertises
  freeform support; the OS decides whether to honor the hint. It is **not**
  a privileged multi-window manager or a compatibility override.
- Right-hand controls shortcut requests public Android internet/volume
  panels, display settings and user-selected app notification settings, or
  falls back to Settings. The original system status/notification bar stays
  available; no notification content is read or intercepted. It cannot
  invoke ColorOS Control Center as a hidden system component.
- Store, Cloud and Status open the actual project portal in an installed
  browser. Device Lab and GameX Engine open GameX Device Tools when installed;
  the requested Lab/Engine page is passed as an explicit app extra. If absent, the corresponding portal section
  opens instead. No server/account sync is claimed for Cloud.
- Standard Launcher icon and optional HOME intent role; installing the
  application does not automatically set a default home application. Use
  Android's default-home Settings if desired and switch back to the existing
  launcher the same way. Preserve the original ColorOS package set.

## Build and unit checks

Requires Java JDK, Android SDK platform and build-tools 35 or newer,
`zip`, `unzip`, `sha256sum`. No Gradle/Maven or copied OEM framework
dependencies.

```bash
bash gamexos-tablet-pc/desktop/test.sh
bash gamexos-tablet-pc/desktop/build.sh /path/to/new/output
```

The build performs aapt2 resource linking, Java compilation, D8 conversion,
APK ZIP alignment, preview signing, APK package/launch activity/SDK identity,
signature and archive validation, and SHA-256 generation. Only a successful
build generates `GameXOS-PC-Desktop.apk` and
`GameXOS-PC-Desktop.apk.sha256`. An ephemeral local debug-signing key is used
unless an existing local debug keystore path is set via
`GAMEXOS_DEBUG_KEYSTORE`. Preview APKs signed with different local keys
cannot be installed as updates to one another. These are not production keys.

## Validation and limitations

Host test: pure-Java layout breakpoints, proportional window hints, app search,
pin sanitation/cap, pin and unpin behavior, portal destinations; shell syntax
validated. The source has no Android permission requests, networking,
accessibility service, overlay or root access. Installed app labels and local
pin selections stay on the device; explicit portal shortcuts launch the
user's browser. Native Android notifications and settings remain unchanged.

A compatible Android SDK runner is required for an actual APK build. No
physical tablet, guest boot, display arrangement, Samsung DeX integration,
CPU/GPU performance or device-wide FPS has been verified here. Galaxy Tab
A/S/FE/FE+ Wi-Fi and cellular support remains dependent on genuine upstream
OneOS and ColorOS guest support; this shell is not a device port.

Public API references: [ActivityOptions](https://developer.android.com/reference/android/app/ActivityOptions),
[DisplayManager](https://developer.android.com/reference/android/hardware/display/DisplayManager),
[Settings](https://developer.android.com/reference/android/provider/Settings),
[Settings.Panel](https://developer.android.com/reference/android/provider/Settings.Panel).

The optional cold-start desktop intro is a short original launcher animation and respects Android animator settings. It is not the guest firmware boot animation.
