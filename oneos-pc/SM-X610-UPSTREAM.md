# SM-X610 upstream integration review

Development only. No installation or firmware artifacts.

| Upstream | Scope | License evidence | Board status |
|---|---|---|---|
| https://github.com/Project-Silicium/Mu-Silicium | UEFI, Exynos UFS, USB, I2C | BSD-2-Clause with GPL exceptions per README | SM-X610 unverified |
| https://github.com/Project-Silicium/Silicium-ACPI | ACPI reference | Review individual files before reuse | SM-X610 unverified |
| https://github.com/ntdevlabs/exynos9810-woa | Windows UFS, HSI2C, touch reference | NOTICE: BSD-2-Clause-Patent, GPL-2.0-only, MS-PL as applicable | Exynos 9810 only |
| https://github.com/Mesa-Labs-Archive/android_kernel_samsung_s5e8835 | Android board evidence candidate | Review individual files before reuse | Requires exact board and revision confirmation |
| https://github.com/microsoft/Windows-driver-samples | WDK framework examples | Review individual sample license | Not board drivers |

Mu-Silicium v4.2 (8c9db11) release notes describe Exynos support, not an SM-X610 port. Do not use gts9wifi firmware for gts9fepwifi.

Before importing code, pin full revisions, preserve notices, establish matching controller revisions and independently validate resources, clocks, interrupts, DMA and power dependencies. Do not reuse foreign ACPI addresses or firmware binaries. Require an authorized boot path and signed native ARM64 drivers. No lock bypass, kernel patches or device writes. QEMU results are not physical evidence.

No upstream code has been imported by this review. No driver or firmware is claimed functional.
