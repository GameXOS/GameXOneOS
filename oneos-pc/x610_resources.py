"""Read SM-X610 platform devices and raw DT cells. No root, writes or AML generation."""
import argparse
import zipfile
import json
import re
import subprocess

IDENTITY = {"ro.product.model": "SM-X610", "ro.product.device": "gts9fepwifi",
            "ro.soc.model": "s5e8835", "ro.board.platform": "erd8835",
            "ro.boot.boot_devices": "13500000.ufs"}
# Observed Android platform-bus names. Never infer register lengths or IRQs from names.
NODES = {"ufs": "13500000.ufs", "touch_spi": "13810000.spi",
         "pen_i2c": "13870000.hsi2c", "power": "acpm_mfd_bus@11960000"}
PROPERTIES = ("reg", "interrupts", "interrupts-extended", "interrupt-parent",
              "clocks", "resets", "iommus", "power-domains", "phys")


def read(*args):
    try:
        result = subprocess.run(["adb", "exec-out", *args], capture_output=True,
                                timeout=10, check=True)
    except (subprocess.SubprocessError, OSError):
        return b""
    return result.stdout if not result.stderr and len(result.stdout) <= 4096 else b""


def boot_evidence(prop):
    """Android observations only. Never infer UEFI Secure Boot from AVB."""
    flash = prop("ro.boot.flash.locked")
    vbmeta = prop("ro.boot.vbmeta.device_state")
    verified = prop("ro.boot.verifiedbootstate")
    firmware = prop("ro.build.version.incremental")
    loader = prop("ro.bootloader")
    result = {"build": None, "bootloader_version": None, "locked": None,
              "verified_boot": None, "uefi_secure_boot": None}
    for name, value in (("build", firmware), ("bootloader_version", loader)):
        if re.fullmatch(r"X610[A-Z0-9]{6,14}", value):
            result[name] = value
    if (flash, vbmeta) in (("1", "locked"), ("0", "unlocked")):
        result["locked"] = flash == "1"
    if verified in ("green", "yellow", "orange", "red"):
        result["verified_boot"] = verified
    return result


def collect(fetch):
    for key, expected in IDENTITY.items():
        if fetch("getprop", key).strip() != expected.encode():
            raise ValueError("SM-X610 identity missing or mismatched at " + key)
    boot = boot_evidence(lambda key: fetch("getprop", key).strip().decode("ascii", "replace"))
    nodes = {}
    for label, name in NODES.items():
        path = "/sys/bus/platform/devices/" + name + "/of_node/"
        raw = fetch("cat", path + "compatible")
        if not re.fullmatch(rb"([a-zA-Z0-9_,.+#-]{1,100}\x00){1,16}", raw):
            nodes[label] = None
            continue
        node = {"compatible": raw[:-1].decode("ascii").split("\0")}
        for prop in PROPERTIES:
            # Redirect shell errors separately from binary property data.
            data = fetch("sh", "-c", "'cat " + path + prop + " 2>/dev/null'")
            if data and len(data) <= 1024 and len(data) % 4 == 0:
                node[prop] = [data[i:i+4].hex() for i in range(0, len(data), 4)]
        nodes[label] = node
    return {"model": "SM-X610", "raw_dt_cells": nodes, "android_boot": boot, "installation_allowed": False}


def from_report(stream):
    """Only read two small allowlisted members. Do not extract or print logs."""
    with zipfile.ZipFile(stream) as z:
        def one(name):
            matches = [m for m in z.infolist() if re.fullmatch(
                r"findings-SM-X610-\d{4}-\d{2}-\d{2}/" + re.escape(name), m.filename)]
            if len(matches) != 1 or matches[0].file_size > 2**20:
                raise ValueError("Missing, ambiguous or oversized inventory member")
            item = matches[0]
            return item.filename.split("/")[0], z.read(item).decode("utf-8")

        root, props = one("props/getprop.txt")
        other, devices = one("input/proc_bus_input_devices.txt")
        if root != other:
            raise ValueError("Inventory roots differ")
        for key, expected in IDENTITY.items():
            values = re.findall(r"^\[" + re.escape(key) + r"\]: \[(.*?)\]$", props, re.M)
            if values != [expected]:
                raise ValueError("Missing or ambiguous SM-X610 property " + key)
        def prop(key):
            values = re.findall(r"^\[" + re.escape(key) + r"\]: \[(.*?)\]$", props, re.M)
            if len(values) > 1:
                raise ValueError("Ambiguous boot property")
            return values[0] if values else ""

        inputs = {"touch_spi": "sec_touchscreen", "pen_i2c": "sec_e-pen",
                  "power": "s2mpu15-power-keys"}
        paths = {"ufs": NODES["ufs"]}
        for label, name in inputs.items():
            for block in devices.split("\n\n"):
                if ('N: Name="' + name + '"') in block.splitlines() and any(
                        line.startswith("S: Sysfs=/devices/platform/" + NODES[label] + "/")
                        for line in block.splitlines()):
                    paths[label] = NODES[label]
        return {"model": "SM-X610", "android_paths": paths,
                "android_boot": boot_evidence(prop),
                "installation_allowed": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", help="Offline findings ZIP instead of ADB")
    args = parser.parse_args()
    try:
        print(json.dumps(from_report(args.report) if args.report else collect(read), indent=2))
    except (ValueError, OSError, zipfile.BadZipFile, RuntimeError) as exc:
        raise SystemExit("Cannot verify SM-X610 inventory") from exc
