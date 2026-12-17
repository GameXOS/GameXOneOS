# GameXOS Companion Apps 0.1

Ten independent Android APKs, minimum Android 10 (API 29). Turkish labels, native light/dark surfaces, rounded controls and screen entry animation.

- Photos: local image picker and viewer.
- Files: Android document picker and open selected document.
- Music: local audio playback with Android MediaSession controls.
- Calculator: basic decimal arithmetic, percent, sign and clear.
- Notes: locally stored single note.
- Clock: clock, stopwatch, system alarms.
- Downloads: Android DownloadManager for user-entered HTTPS file URLs; no automatic install.
- Control Center: opens real Android settings panels and installed GameXOS Settings.
- Browser and Phone: delegate to Android's browser and dialer; not replacements for their system services.

Settings 0.6 and the ZFL launcher are separate existing packages. No OS image, OPPO binaries, Apple service, privileged installation or system-wide overlay is included.

Build with Android SDK platform 35, build tools 35.0.0, Java 17 and bash: `bash gamexos-app-suite/build.sh`. Debug-signed, independently installable packages, not production releases. GitHub Actions uploads APKs only if all signatures and package IDs pass. Real-device UI tests remain necessary.
