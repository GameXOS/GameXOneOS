# GameX Device Lab and Engine

Part of GameXOS PC's tablet preview. Ordinary Android app (`com.gamexos.devicetools`, minimum API 26). No root, system changes, network permissions, accessibility service, telemetry, hardware-wide game FPS, or performance controls. The self-test reads the memory API, battery temperature availability and verifies one temporary app-private file; it explicitly does not test the guest boot. Reports may be saved by choosing a document destination. No serial or unique identifier is included. Engine displays total/available RAM, available internal storage, reported battery temperature, and an explicitly app-window-only frame timing sample. A sample is stopped when the app leaves the foreground.

Build with installed Android platform 35, build tools, JDK, zip and unzip:

```sh
bash gamexos-device-tools/build.sh out/device-tools
```

The script runs deterministic Java helper tests, builds a genuine APK, signs with a temporary preview key, verifies APK structure, manifest package, alignment, signature and absence of declared permissions. Preview keys may differ between builds. No physical tablet, sensor readings or OneOS guest boot is verified by compilation. Actual Android 17 / ColorOS behavior remains a physical test item.
