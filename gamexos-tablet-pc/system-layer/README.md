# GameXOS PC Tablet Preview 3 — Android source-product layer

This package is **not a system image**. It is an optional source-product integration
for a builder who has an authorized, buildable Android/AOSP-based source tree.
It packages the original GameXOS desktop, ten companion APKs and diagnostics APK as nonprivileged
product apps. It doesn't change the stock HOME default, package set, SELinux,
signature policies, AVB, kernel, bootloader, or any existing ColorOS app.
There are no Samsung, OPPO or OnePlus proprietary binaries included.

## Source-build integration

The archive is rooted at `vendor/gamexos/pc/` and contains Android.bp, product.mk,
bootanimation.mk and the verified original preview prebuilts. An authorized
Android source product can inherit `vendor/gamexos/pc/product.mk` to include them.
The intentionally separate bootanimation.mk is an opt-in for a compatible
AOSP source product after resolving any existing boot animation producer. It
is not automatically inherited. Never inject these files into a verified
OneOS stage: OneOS's real stage manifest and safety checks remain authoritative.

The APKs have preview/debug signing, not production signing. A product maintainer
must use a consistent authorized signing configuration for public production
builds. A package flag/presence observation is not proof of an OEM signature
or native desktop support. The original system handles permissions, launch
roles and external app window placement.

ColorOS factory binaries are not a buildable AOSP product tree. This layer cannot
compile or merge a binary-only ColorOS firmware. Genuine Samsung Home and
DeX features require a compatible installed Samsung system. The desktop detects
an existing system HOME activity on a Samsung-reported runtime, lets the user
open that installed Home, and provides the official Samsung settings route for DeX.
The package indicators are observational, not a DeX launch or compatibility test.

CI verifies the APKs, animation, archive contents and checksums, but does not
execute an AOSP full system build or boot a device. This source-product layer is distinct from the separately assembled original ext4 additions image and offline full system candidate. See ../system-image/README.md in the source repository.
