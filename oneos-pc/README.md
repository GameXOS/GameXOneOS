# OneOS PC | Windows 11 and Tiny11 ARM64 hardware lab

[SM-X610 · Türkçe kontrol listesi ve geri bildirim](SM-X610-TR.md)

Development snapshot 0.1. No installation, dual boot, OS image, Android kernel, firmware, driver distribution or recovery writes. The signed Android application is a development Manager build. Its Windows inventory card has no image ID or boot action. The other Android guest cards retain their existing behavior. No device has passed a Windows boot test.

## Board matrix

The copies in profiles/ preserve the Android registry and pinned upstream systems. The model column contains upstream model prefixes. The diagnostic probe accepts only exact strings. A suffix, changed SoC identifier or unrecognized variant must be reviewed independently. Missing fields indicate no evidence. The development pilots are SM-X110 and SM-X610. Unsupported means the required platform components are unavailable in this project.

|Model|Device|SoC|Windows status|UEFI / ACPI|Storage / USB / display / touch / Wi-Fi / power|Physical boot|
|---|---|---|---|---|---|---|
|SM-X110|gta9wifi|MT8781V/NA|Development|Unavailable|No validated drivers|Untested|
|SM-X115|gta9|MT8781V/CA|Unsupported|Unavailable|No validated drivers|Untested|
|SM-X400|gts10litewifi|s5e8835|Unsupported|Unavailable|No validated drivers|Untested|
|SM-X406|gts10lite|s5e8835|Unsupported|Unavailable|No validated drivers|Untested|
|SM-X510|gts9fewifi|s5e8835|Unsupported|Unavailable|No validated drivers|Untested|
|SM-X516|gts9fe|s5e8835|Unsupported|Unavailable|No validated drivers|Untested|
|SM-X520|gts10fewifi|s5e8855|Unsupported|Unavailable|No validated drivers|Untested|
|SM-X526|gts10fe|s5e8855|Unsupported|Unavailable|No validated drivers|Untested|
|SM-X610|gts9fepwifi|s5e8835|Development|Unavailable|No validated drivers|Untested|
|SM-X620|gts10fepwifi|s5e8855|Unsupported|Unavailable|No validated drivers|Untested|
|SM-X710|gts9wifi|SM8550|Unsupported|Unavailable|No validated drivers|Untested|
|SM-X730|gts11wifi|MT6991|Unsupported|Unavailable|No validated drivers|Untested|
|SM-X910|gts9uwifi|SM8550|Unsupported|Unavailable|No validated drivers|Untested|
|SM-X930|gts11uwifi|MT6991|Unsupported|Unavailable|No validated drivers|Untested|
|SM-X936|gts11u|MT6991|Unsupported|Unavailable|No validated drivers|Untested|
|SM-X940|gts12uwifi|MT6993|Unsupported|Unavailable|No validated drivers|Untested|

## Read-only tools

Use Python 3.11 or newer from a checkout with gamexos-tablet-pc/runtime/profiles.json present. Run python oneos-pc/test.py for mismatch checks. Run python oneos-pc/check.py --board SM-X110 gta9wifi MT8781V/NA to view requirements. A blocked board returns a nonzero exit. The EFI header reader checks architecture and format only.

With a personally authorized device already connected via ADB, python oneos-pc/probe.py --serial SERIAL --out board.json reads Android properties, kernel release, active slot and accessible USB IDs. It neither accesses block devices nor changes boot state. Missing ACPI or EFI visibility from Android does not establish firmware absence. Keep reports private. The Android Manager's informational card relies on the upstream resolved profile and exact model and device names.

On Windows, use OneOS-Control.ps1 for Device Center or -Json for local inventory. USB polling runs only while the window is open. Selected CIM fields exclude account names and device serials. Review exports before sharing. Some queries require elevated privileges. Unavailable results do not establish absence. Only the console inventory was tested in Windows x64 CI. A signed driver record is not an ARM64 compatibility check.

Media checks require a legally obtained Windows 11 Arm64 ISO mounted read-only, the original ISO path via -Iso and a trusted independent -ExpectedSHA256. For an individually built Tiny11 ARM64 image, keep the trusted build digest separately. A folder specified via -MediaRoot omits ISO hash verification. DISM queries may require elevation. The script inspects the EFI signature, architecture and WIM/ESD metadata. None of these checks permit installation or establish the authenticity of all image contents. No Windows license or media is provided.

## Boot and recovery boundaries

Run bash oneos-pc/smoke.sh on Ubuntu with Clang, LLD, QEMU and ArmVirt firmware. The unsigned ARM64 EFI application is for QEMU only. It displays three keyboard choices, refuses untrusted boot targets and returns to firmware after the report. It cannot initialize a Samsung board. Do not flash it or change Secure Boot. No disk writer, partitioning, OS handoff, update agent or automatic recovery is enabled.

backup.py FOLDER PROFILE_ID MANIFEST_SHA256 checks an existing offline backup, never a live disk. The independently authenticated manifest.json must contain profile, slots (one empty suffix or both _a and _b), recovery (dedicated or in-boot), and hashes mapping each exact file name to lowercase SHA-256. Required files include gpt-primary.bin, gpt-backup.bin, boot and vbmeta images with the indicated slot suffixes before .img, plus recovery.img for dedicated recovery. Unsupported layouts stop. Passing hashes do not prove a usable backup or authorize restoration.

## Promotion criteria

Obtain device-specific evidence for firmware, ACPI, storage and input, signed ARM64 drivers and license provenance. Test rollback on isolated hardware before any installation path is considered. Record cold boot, both OS transitions, shutdown, sleep, charging, all radios, USB/dock, external display, audio, storage, updates and recovery separately per board. None have been performed. Do not transfer Android test results between variants or to Windows.

### QEMU diagnostic disk

The lab workflow builds a GPT disk containing a 64 MiB FAT32 EFI System Partition, re-extracts the compressed disk and boots that exact file with a temporary QEMU snapshot. Install gdisk, mtools and dosfstools alongside the QEMU dependencies. OneOS-PC-QEMU-Lab.img.gz is exclusively a virtual diagnostic disk. It contains no Windows, Android, Samsung firmware or installation payload. Never flash this disk. A successful lab build cannot trigger a public release announcement.

### SM-X610 resource collection
From oneos-pc, run `python3 x610_resources.py --report findings-SM-X610-2026-12-18.zip`
to compare an offline Android inventory against the model and observed controller names.
This reads two text entries without extraction. Only fixed platform names are emitted.
With one authorized tablet connected, omit --report to query ADB without root.
Missing or unreadable nodes are null. Raw big-endian cells require the parent bus
ranges, address/size cells, interrupt controller and phandle definitions before
translation. Never install these as ACPI resource descriptors. No table is injected.

Recovery checks firmware-supplied ACPI roots, checksums, X_DSDT and basic ARM GIC
records within ACPI memory descriptors. The Linux host test uses synthetic tables.
The QEMU run checks the virtual firmware only. Neither authorizes a tablet install.

The QEMU-only CI build prints the virtual RSDP address with QEMU_LAB defined.
After EFI returns, the host pauses its disposable guest via a local QMP socket
and copies RSDP, XSDT, FACP, DSDT, APIC and GTDT to QEMU-only-ACPI/.
All six dumps must pass independent checksum verification. They describe the
virtual machine and must never be used as Samsung firmware or injected on a tablet.

Recovery also queries EFI Block I/O handle metadata. It separates partition
handles from whole media and reports the largest capacity in MiB. A whole
medium can be virtual. A removable flag does not identify USB, and a fixed
disk does not prove UFS. No media is selected and no block requests are issued.

### SM-X610 prerequisite review
Run `python3 x610_audit.py` in this directory with Python 3.11 or newer.
The bundled profile describes an Android capture. The build identifier comes
from the Android fingerprint. It does not give the bootloader firmware version.
For current observations, use x610_resources.py with ADB or a findings archive.
Conflicting lock flags produce null. Android verified boot cannot establish
UEFI Secure Boot.

The [pinned OneOS runtime](https://github.com/fahadalijaved/OneOS/blob/02627f8e9f9349a10803b4ac0a454b841071aec4/README.md)
shares the One UI kernel. The guest images have no independent boot path
established here. Recovery.efi and the lab ACPI dumps describe a virtual boot.

Optional local check on Windows with Python 3.11 or newer
`python x610_audit.py --driver storage C:\review\controller.sys`.
Repeat --driver for separate roles in the JSON output. The tool hashes the SYS
and inspects its [PE header](https://learn.microsoft.com/windows/win32/debug/pe-format).
On Windows it also queries Authenticode. Null means unavailable. The role is
user-supplied. No verified hardware ID, INF binding, package provenance, license
or boot test can be inferred from a native ARM64 header or a valid signature.
No driver is loaded. All installation decisions remain blocked.

### Lab menu and offline preflight
Arrow keys move the selection. Enter or 1–3 requests a target. Escape exits to
firmware. The default is the read-only Recovery report. Unapproved selections
cannot launch or extend the timeout. MENU_SECONDS sets the build-time delay
from 1 to 60 seconds, falling back to 5. No persistent boot variables change.

For a private review on Python 3.11+, use
`python x610_preflight.py plan.json disk-copy.img control.json source.iso`.
Only regular files are accepted. Never upload these inputs to CI. control.json
is the Windows OneOS-Control.ps1 -Json report from the same mounted ISO with
-Iso and -ExpectedSHA256. Use a separately trusted source hash. The report is
local evidence and has no attestation. The ARM64 claim depends on the existing
Windows loader signature, PE and DISM checks.

The local plan must contain these fields. Unknown values must stay unknown.
- model, device, soc, controller, external and disk_guid from independent inventory.
  disk_guid is the canonical lowercase GPT disk UUID of the intended internal disk.
- sector_bytes (512 or 4096), slot (single, a or b), data_encrypted, charging
  and battery_percent. Power requires a charger and at least 50% in this lab.
- start_lba, required_bytes and trusted_iso_sha256 (lowercase hex).
  The request must fit one unallocated gap. Every occupied partition is protected.

The parser checks both GPT headers and entry arrays, one FAT32 ESP header and
boot/vbmeta slot names. It cannot establish filesystem health, live slot state,
actual encryption, UFS driver support or bootability. Metadata is supplied by
the reviewer. Even consistent evidence ends with exit 2 and installation blocked.
Tests use a disposable QEMU disk and isolated policy inputs, never a tablet.

### Isolated boot and backup tests
boot_lab.py models one-shot selection in memory. The caller supplies a simulated
set of validated targets. A target must be consumed and its attempt recorded
before a decision is returned. Only the matching target and attempt can clear a
pending boot. Two consecutive unacknowledged attempts latch Recovery. A corrupt
record or failed commit also yields Recovery. The digest detects corruption and
does not authenticate a journal. No EFI variables, OS or storage are touched.
CI additionally compares the complete virtual disk hash before and after QEMU.

For SM-X610 use the stricter read-only review with Python 3.11 or newer
`python x610_backup.py FOLDER EXPECTED.json MANIFEST_SHA256`. Keep both the
expected plan and trusted lowercase digest independent of the backup. Never
publish them. The legacy backup.py integrity check alone cannot bind firmware.
The plan contains model, device, soc, build, bootloader, disk_guid_sha256
(SHA-256 of canonical lowercase GPT disk UUID text without a newline),
slots, recovery and changed_efi. Use the same slot suffixes as backup.py.
Recovery may be dedicated, in-boot or slotted (recovery_a.img and recovery_b.img).
List every existing EFI executable to be modified with its exact relative path,
for example EFI/BOOT/BOOTAA64.EFI. Do not guess missing layout information.
The strict manifest.json uses profile tab-s9-fe-plus, identity equal to the
independent plan, and files mapping each required relative path to bytes
(positive integer) and sha256 (lowercase hex). Include both GPT copies,
boot and vbmeta for each slot, dedicated recovery where present and every
listed EFI executable. This checks retained bytes only. It never creates
backups, confirms a factory recovery path or authorizes a restore.
