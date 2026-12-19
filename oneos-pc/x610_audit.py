"""Offline SM-X610 prerequisite review. Never loads drivers or authorizes boot."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess

BASE = Path(__file__).resolve().parent
REQUIRED = ("storage", "usb", "type_c", "gpu", "display", "touch", "pen", "buttons",
            "wifi", "bluetooth", "audio", "camera", "power", "battery", "thermal",
            "sensors", "sleep", "wake")


def pe_info(stream):
    """Read COFF and optional header fields only, never execute the candidate."""
    def at(offset, length):
        stream.seek(offset)
        data = stream.read(length)
        if len(data) != length:
            raise ValueError("truncated PE")
        return data

    if at(0, 2) != b"MZ":
        raise ValueError("missing DOS header")
    offset, = struct.unpack("<I", at(60, 4))
    if offset < 64:
        raise ValueError("invalid PE offset")
    sig, machine, count, _, _, _, length, flags = struct.unpack(
        "<4sHHIIIHH", at(offset, 24))
    if sig != b"PE\0\0" or not 1 <= count <= 96 or length < 70 or not flags & 2:
        raise ValueError("invalid COFF header")
    opt = at(offset + 24, length)
    at(offset + 24 + length, 40 * count)
    magic, = struct.unpack_from("<H", opt)
    subsystem, = struct.unpack_from("<H", opt, 68)
    arch = {0xaa64: "ARM64", 0x8664: "x64", 0x14c: "x86"}.get(machine, "other")
    return {"machine": arch, "subsystem": subsystem,
            "arm64_native_header": machine == 0xaa64 and magic == 0x20b and subsystem == 1}


def candidate(path):
    if path.is_symlink() or not path.is_file() or path.suffix.lower() != ".sys":
        raise ValueError("expected regular SYS file")
    with path.open("rb") as f:
        fields = pe_info(f)
        f.seek(0)
        fields["sha256"] = hashlib.file_digest(f, "sha256").hexdigest()
    fields["authenticode"] = None
    if os.name == "nt":
        # Keep filenames out of the command text and public output.
        ps = Path(os.environ["ProgramFiles"]) / "PowerShell/7/pwsh.exe"
        if not ps.is_file():
            ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        cmd = "$ErrorActionPreference='Stop'; $f=$env:X610_SYS; " \
              "$s=Get-AuthenticodeSignature -LiteralPath $f; " \
              "if((Get-FileHash -LiteralPath $f).Hash -ne $env:X610_HASH){exit 2}; $s.Status.ToString()"
        try:
            query = subprocess.run([str(ps), "-NoProfile", "-NonInteractive", "-Command", cmd],
                                   env=dict(os.environ, X610_SYS=str(path.resolve()),
                                            X610_HASH=fields["sha256"]),
                                   capture_output=True, text=True, timeout=30, check=True)
            status = query.stdout.strip()
            if status in ("Valid", "NotSigned", "HashMismatch", "NotTrusted", "UnknownError",
                          "NotSupportedFileFormat", "Incompatible"):
                fields["authenticode"] = status
            else:
                fields["signature_error"] = "unexpected_response"
        except subprocess.CalledProcessError as exc:
            fields["signature_error"] = "exit_%s" % exc.returncode
        except (OSError, subprocess.SubprocessError) as exc:
            fields["signature_error"] = type(exc).__name__
    return fields


def review(profile, board, files):
    a, w = profile["android"], profile["windows"]
    identity = ("SM-X610", "gts9fepwifi", "s5e8835")
    if ((a["model"], a["codename"], a["chip"]) != identity or
            (board["model"], board["device"], board["soc"]["id"]) != identity or
            w["model"] != identity[0] or w["arch"] != "ARM64" or
            board["source"]["upstream_commit"] != profile["source"]["commit"]):
        raise ValueError("board or upstream mismatch")
    hw = board["windows_arm64"]
    if (w["installation"] is not False or hw["installation_enabled"] is not False or
            w["status"] != "Development"):
        raise ValueError("unexpected enablement")
    android = board["android_inventory"]
    observation = board.get("android_observation_2026_12_19", {})
    observed = observation.get("driver_observations", {})
    core = board.get("input_protocol_core", {})
    drivers = {}
    for role in REQUIRED:
        drivers[role] = {"profile_status": hw["drivers"].get(role, "unverified"),
                         "windows_hardware_id": None, "verified_source": None,
                         "android_observations": observed.get(role, []),
                         "offline_protocol_core": role in ("touch", "pen") and
                         core.get("scope") == "offline-protocol-translation",
                         "candidate": candidate(files[role]) if role in files else None}
    return {"model": identity[0], "status": w["status"], "installation_allowed": False,
            "android_capture": {"date": "2026-12-18", "build": android["build_fingerprint"].split("/")[-2].split(":")[0],
                                "locked": android["bootloader_locked"],
                                "verified_boot": android["verified_boot"]},
            "latest_android_capture": {"date": observation.get("date"),
                                       "scope": observation.get("scope"),
                                       "build": observation.get("firmware_reported"),
                                       "locked": None, "verified_boot": None},
            "platform": {"uefi": hw["uefi"], "acpi": hw["acpi"],
                         "oneos_independent_loader": None, "physical_boot": hw["physical_boot_test"]},
            "drivers": drivers}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--driver", action="append", nargs=2, default=[], metavar=("ROLE", "SYS"))
    args = parser.parse_args()
    files = {}
    for key, name in args.driver:
        if key not in REQUIRED or key in files:
            parser.error("unknown or duplicate role")
        files[key] = Path(name)
    try:
        data = review(*(json.loads((BASE / folder / "SM-X610.json").read_text(encoding="utf8"))
                        for folder in ("profiles", "hardware")), files)
        print(json.dumps(data, indent=2))
    except (KeyError, ValueError, OSError, IndexError):
        raise SystemExit("Cannot establish SM-X610 prerequisites")
