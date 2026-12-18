# GameXOS PC — Galaxy Tab desktop project

## Open Edition Android 17 system candidate (Preview 3)

The separately selected open-source Android/LineageOS direction preserves all existing Next/Galaxy cards and original OEM guest choices. CI builds 12 original ordinary APKs, 10 unique adaptive app glyphs, the original ext4 additions layer, a source-product ZIP and offline system builder. The candidate job actually constructs and verifies an ext4 Android 17 system file from the pinned existing OneOS LineageOS base copy. The complete test binary is not distributed until base rights are established; see [system-image](system-image/README.md). The system candidate is NOT a supported guest for the 16 tablet profiles and is NOT registered or boot-tested. The manager's tablet PC card provides information only. The desktop now detects local input capabilities and physical peripherals, with a compact adaptive dock and no desktop-mode exit button; Android navigation and reversible Home selection are retained.


GameXOS PC targets OneOS-hosted Android tablets, not an x86 Debian distribution. The intended guest foundation is the existing ColorOS 17 / Pad 4 profile selected by OneOS's real compatibility mechanisms. Preview 2 adds an icon-oriented workspace, movable/resizable built-in Notes/Display windows and a native installed Home handoff. It includes an optional authorized Android source-product integration layer; it does not contain ColorOS/One UI firmware, Samsung DeX system code, or a rewritten OS image.

## Architecture and integration contract

| Layer | Preview behavior |
| --- | --- |
| OneOS runtime | Unmodified. Exact upstream guest/profile gate remains authoritative. |
| ColorOS 17 | No replacement, removal, disablement or modification of its stock apps, settings, camera/gallery, phone/messaging/contacts, file manager, Control Center, animations or services. Those remain in the actual matching guest. |
| GameXOS PC desktop | Original glass-inspired tablet launcher with desktop taskbar, app picker, installed-app shortcuts, adaptable layout, input controls and Android public window/display APIs. Optional Home selection handled by Android. |
| Multi-window | Launch bounds and external display display-ID requests are hints when the host permits them. No private OEM APIs, no force-enable of freeform, no claim of native DeX window manager. |
| Controls | Right taskbar control opens supported public Android settings panels, with settings fallback. Not a native ColorOS Control Center binding. |
| Device Lab and Engine | Local permission-free companion app, host self-test, RAM, storage, battery temperature if exposed, and foreground app frame timing only. No root, thermal override, performance boost or global game FPS. |
| GameX Store / Cloud / Status | Existing web portal modules linked from the desktop. Store points to actual releases and original themes/wallpapers; Cloud is portable local preferences backup (no account backend); Status reads real Actions results, not guaranteed service uptime. |

## ColorOS/DeX assessment

The requested Samsung One UI 9.5 DeX framework, proprietary system package and service binaries have not been supplied with distribution permission or verified runtime ABI compatibility. No Samsung binaries are copied, re-signed, redistributed or injected here. The native desktop dialog inspects only scoped package evidence. If a Samsung-reported environment exposes the enabled preinstalled One UI Home package’s exported HOME activity, the user may explicitly open it. The DeX activation route is Samsung’s own Settings or Quick settings, never a private service or guessed transaction. A ColorOS guest cannot use a different host’s private services through this app. Actual DeX requires a compatible Samsung host implementation, framework/services, privileged permissions and OEM signing; this preview neither assumes nor circumvents them. If a supported public implementation becomes available, evaluate its actual source and license separately. This independently designed shell is the fallback, not a visually indistinguishable copy or an OEM compatibility claim.

Public interface notes: Android [ActivityOptions](https://developer.android.com/reference/android/app/ActivityOptions) documents that window bounds hints can be ignored when freeform/PiP is not supported and display placement can be rejected. [Settings.Panel](https://developer.android.com/reference/android/provider/Settings.Panel) documents the limited public floating settings panels. Samsung [DeX development guidance](https://developer.samsung.com/sdp/blog/en/2017/05/11/samsung-dex-multi-instance-application-on-samsung-dex) concerns apps operating on compatible DeX hosts, not a redistribution license or an OEM port. No assertion is made about a particular One UI 9.5 binary's internals.

## Tablet profile policy

Galaxy Tab A and S families including FE/FE+ and Wi-Fi/cellular versions are target families, not blanket support. The runtime adapter checks exact upstream profile evidence; unlisted or ambiguous device/model/guest pairs fail closed. All listed Pad 4 candidates remain physical-device-unverified. Do not infer support from a similar retail name or suffix. Android Home change is user-controlled and reversible with native Settings; the preview never flashes, roots or removes system apps. A compatible ColorOS guest must already be working via OneOS.

## Aurora Array boot animation

The original [Aurora Array](bootanimation/README.md) 960×600 landscape bootanimation is generated and verified as a standalone ZIP (72 PNG frames, 24 fps) alongside the preview APKs. It is not installed into the guest or used to replace the stock ColorOS boot animation. The launcher separately shows a short original app cold-start intro that respects Android animation settings.

## Build and release

The independent GitHub Actions workflow `gamexos-tablet-pc.yml` builds the Android desktop and Device Tools APKs plus the optional animation ZIP and verified [Android source-product layer](system-layer/README.md) and validates their package structure, signatures and SHA-256. It runs host tests and the local adapter gate. It publishes an immutable experimental prerelease `gamexos-tablet-pc-preview-2` only after those steps pass and compares the public assets with the generated content. The release is not an operating-system image; it does not establish successful tablet boot, runtime ABI compatibility, DeX support or hardware performance. No actual device has been connected to these Actions runners. No Debian ISO is built in this workflow.

Install only on a test device after checking the actual release notes and checksums. Existing Home and system apps are kept. Preview debug keys may differ; no guarantee of updating an older APK in place.
