# SM-X610 offline input port core

Development only. Original protocol translation code, not a port of a
Samsung proprietary binary, not an installable Windows kernel driver, and not
a source of device register addresses or hardware configuration.

## What is implemented

- Linux type-B multitouch event decoder (slot, tracking ID, X/Y, SYN_REPORT),
  feeding a complete contact snapshot.
- Caller-supplied independent touch and pen calibration, with checked signed
  ranges, fixed-width integer scaling, axis swap/inversion, no assumed physical
  raw coordinates or pressure.
- Parallel digitizer input reports, stable contact IDs, explicit last-position
  release, ordered two-report transitions when all slots are replaced.
- Integrated pen report encoding for tip, hover/in-range, barrel and pressure.
- Generated HID report descriptor and contact-count maximum feature response.
  The descriptor and bytes are checked together across capacities 1–10.
- Rejection of duplicate contacts, invalid calibration, incomplete frames,
  invalid slot indexes and dropped synchronization. No device IO or injection.

Sources used as protocol documentation (no source code copied):

- [Linux multi-touch protocol](https://docs.kernel.org/input/multi-touch-protocol.html)
- [Windows touchscreen required collections](https://learn.microsoft.com/en-us/windows-hardware/design/component-guidelines/touchscreen-required-hid-top-level-collections)
- [Windows packet modes](https://learn.microsoft.com/en-us/windows-hardware/design/component-guidelines/touchscreen-packet-reporting-modes)
- [Windows integrated pen required collections](https://learn.microsoft.com/en-us/windows-hardware/design/component-guidelines/required-hid-top-level-collections)

## Interface

`x610_hid_init` accepts both digitizers' calibrated raw limits and physical
dimensions in hundredths of a millimetre, plus a bounded host-supported contact
capacity (1–10). This capacity is a library limit, not a measured device
specification. `x610_mt_event` accepts decoded standard Linux event triplets
and emits reports at SYN_REPORT. `x610_hid_touch` also accepts a full
decoded contact snapshot. `x610_hid_pen` takes an already decoded pen
sample. The transport must deliver valid coordinates for each NEW tracking ID;
the adapter conservatively stops rather than assume missing/stale coordinates.
A dropped frame poisons the MT stream until trusted state is re-established.
The consumer must handle existing contacts' release and rebuild the full
snapshot before resuming. The core does not implement this transport-specific
resynchronization operation.

Report ID 1: contact count, then N six-byte records (tip flag, contact ID,
little-endian X/Y). Report ID 2: pen flags, little-endian X/Y/pressure.
Report ID 3: maximum-contact-count feature. Report IDs form the first byte.
The generated descriptor has matching data fields. Eraser, tilt, palm
rejection, hardware scan timestamps and Windows HLK testing are not implemented.
The caller must deliver all returned reports in order; a rejected snapshot
does not update HID state.

The code does not open input devices, access SPI/I2C, inject events, register a
HID device, install a driver, or alter boot configuration. A later native
transport must be verified on the exact model and firmware, with licensed
hardware documentation and Windows WDK integration. Windows HID parsing and
HLK acceptance are not yet tested.

## Build and test

On a development host, from `oneos-pc`:

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic -fsanitize=undefined \
  porting/input/x610_hid.c porting/input/x610_mt.c porting/input/test_input.c \
  -o /tmp/x610-input-test
/tmp/x610-input-test
```

The existing ARM64 lab CI also compiles the two core objects for the ARM64 COFF
target and inspects their machine headers. It publishes neither objects nor a
driver package. The fixture calibration values are synthetic. Passing these
tests does not prove anything about physical Windows boot, UEFI, ACPI, or
driver signing.

## Physical integration status

| Stage | Status |
|---|---|
| Android component labels | Reported; `sec_touchscreen`, `sec_e-pen` |
| Input protocol translation core | Offline fixtures tested |
| Exact transport and calibrated ranges | Unverified |
| Windows driver registration, power management, PnP and signed package | Not implemented |
| GPU/display, storage, USB, Wi-Fi, Bluetooth, power and other native drivers | Unverified |
| Board-specific UEFI, ACPI, safe recovery and physical dualboot | Unverified; installation disabled |
