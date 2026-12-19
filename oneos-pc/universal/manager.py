#!/usr/bin/env python3
"""Read-only universal hardware and source planner. Never installs firmware."""
import argparse
import json
import subprocess
import detect

SOURCES = {
 "uefi": ["edk2", "edk2-exynos", "Mu-Samsung", "Mu-Silicium", "exynos-woa"],
 "acpi": ["acpica", "windows_samsung_platforms"],
 "storage": ["android_kernel_samsung_gts9fe", "android_kernel_samsung_s5e8835", "Windows-driver-samples"],
 "display_gpu": ["android_kernel_samsung_gts9fe", "mesa-mirror", "DirectX-Graphics-Samples"],
 "input_usb_power_audio": ["android_kernel_samsung_gts9fe", "linux", "Windows-driver-samples"],
 "windows_reference": ["WOA-Drivers", "SurfaceDuo-Drivers"],
 "manager_reference": ["woa-helper-for-gamexos", "WOA-Tools-for-GameXOS"],
 "media": ["FFmpeg"]
}
def plan(props, observations=None):
    result = detect.classify(props)
    known = result["profile"] is not None
    result["observations"] = observations or {}
    result["source_candidates"] = {
        k: ["https://github.com/GameXOS/" + n for n in names]
        for k, names in SOURCES.items()
    } if known else {}
    result["selected_artifacts"] = {}
    result["uefi_status"] = "unverified"
    result["driver_status"] = "unverified"
    result["dualboot"] = {"windows_switch": False, "android_return": False,
                          "partition_mount": False, "quickboot": False}
    return result

def collect(serial):
    cmd = ["adb"] + (["-s", serial] if serial else [])
    def read(*args):
        try:
            return subprocess.check_output(cmd + ["shell", *args], text=True,
                    timeout=15, stderr=subprocess.DEVNULL).strip()
        except (OSError, subprocess.SubprocessError):
            return None
    props = {k: read("getprop", v) for k,v in detect.PROPERTIES.items()}
    observations = {
        "display": read("wm", "size"),
        "gpu": read("getprop", "ro.hardware.egl"),
        "vulkan": read("getprop", "ro.hardware.vulkan"),
        "ufs_model": read("cat", "/sys/block/sda/device/model"),
        "input_names": read("cat", "/proc/bus/input/devices")
    }
    # Avoid exporting input unique IDs or physical paths.
    if observations["input_names"]:
        observations["input_names"] = [s for s in observations["input_names"].splitlines()
                                        if s.startswith("N: Name=")]
    return plan(props, observations)

def self_test():
    sample = dict(model="SM-X610", device="gts9fepwifi",
                  platform="s5e8835", board="erd8835", abi="arm64-v8a")
    assert plan(sample)["source_candidates"]
    for key in sample:
        assert not plan(dict(sample, **{key: "unknown"}))["source_candidates"]
    for props in (sample, {}, {"model": "SM-X610"}):
        r = plan(props)
        assert not r["physical_installation_allowed"]
        assert not r["selected_artifacts"]
        assert not any(r["dualboot"].values())
    print("PASS: exact match, unknown device, no automatic deployment")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--serial")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if args.self_test:
        self_test()
    else:
        print(json.dumps(collect(args.serial), indent=2))
