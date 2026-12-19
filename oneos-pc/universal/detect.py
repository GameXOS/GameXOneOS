#!/usr/bin/env python3
"""Read-only Android hardware inventory and exact-match profile selection."""
import argparse
import json
import subprocess

PROFILES = {
    ("sm-x610", "gts9fepwifi", "s5e8835", "erd8835"): {
        "id": "SM-X610", "status": "Development",
        "uefi": None, "acpi": None, "windows_drivers": None
    }
}
PROPERTIES = {
    "model": "ro.product.model", "device": "ro.product.device",
    "soc": "ro.soc.model", "board": "ro.product.board",
    "platform": "ro.board.platform", "abi": "ro.product.cpu.abi",
    "manufacturer": "ro.product.manufacturer",
    "android": "ro.build.version.release"
}

def classify(props):
    key = tuple(str(props.get(k, "")).strip().lower() for k in
                ("model", "device", "platform", "board"))
    profile = PROFILES.get(key)
    if props.get("abi") != "arm64-v8a":
        profile = None
    return {"hardware": props, "profile": profile,
            "status": "Development" if profile else "Unknown",
            "physical_installation_allowed": False,
            "quickboot_allowed": False}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--serial", help="ADB device selector")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if args.self_test:
        sample = dict(model="SM-X610", device="gts9fepwifi",
                      platform="s5e8835", board="erd8835", abi="arm64-v8a")
        assert classify(sample)["profile"]["id"] == "SM-X610"
        for k in ("model", "device", "platform", "board", "abi"):
            assert classify(dict(sample, **{k: "unknown"}))["profile"] is None
        assert not classify(sample)["physical_installation_allowed"]
        print("PASS: exact match, mismatch rejection, installation disabled")
        return
    cmd = ["adb"] + (["-s", args.serial] if args.serial else [])
    props = {k: subprocess.check_output(cmd + ["shell", "getprop", v],
              text=True, timeout=10).strip() for k,v in PROPERTIES.items()}
    print(json.dumps(classify(props), indent=2))

if __name__ == "__main__":
    main()
