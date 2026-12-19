# GameXOS PC — Windows ARM64 deployment installer (Development)

Actual offline Windows deployment preparation, not an Android test app.
The installer verifies a locally supplied, licensed Windows 11 ARM64 client
WIM/ESD and uses Microsoft DISM to apply it to a **new, file-backed VHDX**.
It uses BCDBoot with an explicitly targeted virtual EFI partition; no host
boot entry is created, no physical disk is chosen, no firmware or Android
partition is changed. The real Windows image is supplied by the operator;
no Windows media, drivers or Windows image are redistributed by this project.

## Requirements

Authorized Windows development PC with DISM, Storage, DiskPart and BCDBoot.
For image staging, an authorized administrator session and adequate free
space on a local NTFS drive are required. Use an existing local output
directory with an ASCII path (the DiskPart file-creation script uses ASCII).
Supply trusted SHA-256 independently from the source of your WIM/ESD.
Do not use untrusted Windows images. The package does not change or bypass
system policies. If the Windows host/tool architecture is unable to create
valid ARM64 boot files, staging stops with an incomplete VHDX.

## Run

Read-only media inspection:
```powershell
.\Install-GameXOS-Windows.ps1 -ImageFile "D:\sources\install.wim" -ExpectedSHA256 "<trusted SHA-256>" -Index 1
```

Explicit virtual image preparation (NOT for the tablet):
```powershell
.\Install-GameXOS-Windows.ps1 -ImageFile "D:\sources\install.wim" -ExpectedSHA256 "<trusted SHA-256>" -Index 1 -CreateLabDisk -OutputDirectory "C:\GameXOS" -VirtualSizeGiB 96
```

The installer creates a unique output subdirectory and a new expandable VHDX.
It refuses pre-existing images, physical disks, nonmatching partition IDs,
boot/system disks and reparse-point paths. It creates a 512 MiB FAT32 ESP,
MSR (nominally 16 MiB; preserve Windows-created reservations within 15–128 MiB)
and NTFS Windows partition inside the virtual disk only. No recovery
partition is generated; this is a VM preparation layout, not an OEM layout.
DISM verifies integrity and applies the user's real Windows media. BCDBoot
creates the BCD in the virtual ESP without adding an NVRAM boot entry.
A signed ARM64 EFI manager and fallback loader and a readable BCD store are
required before renaming the partial file. The completed manifest includes
source/image SHA-256 and explicitly records that boot was not tested.
Failed deployment leaves a `*.partial.vhdx` and logs, not a ready package.
No physical device writes or installation unlock mechanism exists.

## Evidence

Microsoft documentation:
- [DISM](https://learn.microsoft.com/windows-hardware/manufacture/desktop/dism-image-management-command-line-options-s14)
- [BCDBoot](https://learn.microsoft.com/windows-hardware/manufacture/desktop/bcdboot-command-line-options-techref-di)
- [UEFI/GPT](https://learn.microsoft.com/windows-hardware/manufacture/desktop/configure-uefigpt-based-hard-drive-partitions)

CI compiles/parses the PowerShell, exercises synthetic negative guards and
actually creates, partitions, mounts, writes a harmless marker to and detaches
a new 2 GiB virtual disk. It does **not** use a Windows ARM64 WIM, apply
Windows, run BCDBoot or boot Windows. The CI artifact contains installer
scripts and checksums, never the test VHDX or a fabricated operating system.

**SM-X610 limit:** physical dualboot still lacks a verified board-specific
UEFI/ACPI implementation, independent OneOS boot target, signed Windows
drivers matching the hardware, and recovery. The hardware profile's
installation flag remains false. This output must never be flashed to SM-X610.
