# GameXOS system 3 · Experimental

This branch extends the exact GameXOS A37 preview 1 guest, SHA-256 8964ac181e9d249822a7c11e706d5a7865b56470d6be6244d154edbc6f05d43b. It keeps OneOS device gates, system hashes, Android Keyguard, provisioning and Quickstep services. Do not flash the guest to any partition. A manager from a different build will reject the modified guest. Preview keys are temporary and may require a clean test installation. Back up personal data before testing.

The original OneOS revision 02627f8e9f9349a10803b4ac0a454b841071aec4 lists 94 enabled profiles. The 54 lineage and 21 lineage-a16 profiles retain their matching package sets. The other 19 use their own supported upstream image with the UI applications in guest /oem/app. They do not take the GameXOS system file. All are experimental, none certified on hardware. Consult GameXOS-devices.json before testing.

The welcome activity offers an optional external Apple site and then the native setup wizard if provisioning is incomplete. It does not collect credentials or authenticate an Android account. If Android already selected a home, choose ZFL in Home settings. Notification, usage, accessibility and overlay access are optional and never granted by this build. Review permissions before enabling third-party features. Use only trusted files in the IPA importer. The engine handles compatible old apps only. File managers that hide the file extension may need the archive picker.

The system channel and manager channel have separate prerelease tags. Updates are manually reviewed and installed. Never mix files between runs. The host source is rebuilt from the same upstream as preview 1. System-level identifiers and third-party attribution are preserved. The preview does not replace every vendor screen.

## Inputs
- Owner-provided Settings 0.6 (SHA-256 8d33c28ab26cb28c8d176d271d09d391ed5360357e19ac8dfd943013cc38a995). seed.zip contains its primary DEX and UI assets, including license notices. Home.stub provides compile-time declarations only. The actual class ships in the seed.
- The embedded ARM64 engine comes from https://github.com/touchHLE/touchHLE/tree/v0.3.0 with submodules and upstream notices. The Android picker remains inside the GameXOS process group.
- https://github.com/nihmadev/ZFL-Launcher/tree/v0.3.0, https://github.com/nagarete/chronotif/tree/v0.4.0 and https://github.com/ajitpal/dynamic-island-android/tree/v2.4.2 are unmodified. Exact binary digests are pinned in sources.json.
- Owner-supplied intro and animated ring assets. Boot animation is repacked into the guest product media directory.

Use the GameXOS Experimental 3 workflow. It validates the original release, all input APK signatures, ext4 labels and contents, gzip round trip and the OneOS model tests before publishing. Physical validation is still required for setup flow, launcher selection, keyguard, gestures, audio, guest return, application integrity and upgrades.

System updates in Settings query the public release list for numbered system tags with an image and SHA256SUMS. Only user-initiated downloads are supported. The manager channel is excluded. Use the manager and image from the same run. Preview 3 also replaces the host startup badge and the title read by the guest return screen.
