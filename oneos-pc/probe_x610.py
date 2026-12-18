"""Read-only ADB hardware inventory for Galaxy Tab S9 FE+ Wi-Fi (SM-X610).

No root, partition access, flashing, boot-state changes, or serial-number collection.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

EXPECTED = ("SM-X610", "gts9fepwifi", "s5e8835")


def collect(read):
    def prop(key):
        return read("getprop " + key)

    model = prop("ro.product.model")
    device = prop("ro.product.device")
    soc = prop("ro.soc.model")
    if (model, device, soc) != EXPECTED:
        raise ValueError(
            "Exact SM-X610 identity required; got model=%r device=%r soc=%r"
            % (model, device, soc)
        )

    meminfo = read("cat /proc/meminfo")
    match = re.search(r"^MemTotal:\\s+(\\d+)\\s+kB", meminfo, re.M)
    ram_bytes = int(match.group(1)) * 1024 if match else None

    storage = read("df -k /data")
    data_bytes = None
    rows = [line.split() for line in storage.splitlines() if line.strip()]
    if len(rows) >= 2 and rows[-1][1].isdigit():
        data_bytes = int(rows[-1][1]) * 1024

    size = read("wm size")
    density = read("wm density")
    usb = read(
        "for d in /sys/bus/usb/devices/*; do "
        "if [ -r \"$d/idVendor\" ] && [ -r \"$d/idProduct\" ]; then "
        "echo \"$(cat \"$d/idVendor\")\:$(cat \"$d/idProduct\")\"; "
        "fi; done"
    )
    usb_ids = sorted({
        item.lower() for item in usb.splitlines()
        if re.fullmatch(r"[0-9a-fA-F]{4}:[0-9a-fA-F]{4}", item)
    })

    return {
        "schema": 1,
        "identity": {"model": model, "device": device, "soc": soc},
        "android": {
            "build_id": prop("ro.build.id") or None,
            "release": prop("ro.build.version.release") or None,
            "sdk": prop("ro.build.version.sdk") or None,
            "kernel_release": read("uname -r") or None,
            "machine": read("uname -m") or None,
            "verified_boot_state": prop("ro.boot.verifiedbootstate") or None,
            "ram_bytes": ram_bytes,
            "data_partition_total_bytes": data_bytes,
            "display_size": size or None,
            "display_density": density or None,
            "usb_vid_pid": usb_ids,
        },
        "windows_arm64": {
            "uefi": "not-established-by-android-probe",
            "acpi": "not-established-by-android-probe",
            "drivers": "not-verified",
            "installation_enabled": False,
        },
        "privacy": {
            "serial_numbers_collected": False,
            "account_identifiers_collected": False,
            "partition_contents_read": False,
        },
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--serial", required=True, help="ADB serial; not written to report")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    def read(command):
        result = subprocess.run(
            ["adb", "-s", args.serial, "shell", command],
            check=True, timeout=12, capture_output=True, text=True,
        )
        return result.stdout.strip()

    report = collect(read)
    with args.out.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\\n")


if __name__ == "__main__":
    main()
