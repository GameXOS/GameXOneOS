"""Strict read-only review of pre-existing backups. No restore or capture commands."""
import argparse
import hashlib
import json
from pathlib import Path
import re

HEX = re.compile(r"[a-f0-9]{64}")
BOARD = ("SM-X610", "gts9fepwifi", "s5e8835")


def require(value):
    if not value:
        raise ValueError("incomplete or mismatched backup evidence")


def unique(pairs):
    data = dict(pairs)
    require(len(pairs) == len(data))
    return data


def parse(data):
    require(0 < len(data) <= 131072)
    result = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    require(type(result) is dict)
    return result


def required(plan):
    require(tuple(plan[k] for k in ("model", "device", "soc")) == BOARD)
    require(HEX.fullmatch(plan["disk_guid_sha256"]))
    require(re.fullmatch(r"X610[A-Z0-9]{6,14}", plan["build"]))
    require(re.fullmatch(r"X610[A-Z0-9]{6,14}", plan["bootloader"]))
    slots = plan["slots"]
    require(slots in ([""], ["_a", "_b"]))
    names = {"gpt-primary.bin", "gpt-backup.bin"}
    names.update(base+s+".img" for s in slots for base in ("boot", "vbmeta"))
    recovery = plan["recovery"]
    if recovery == "dedicated":
        names.add("recovery.img")
    elif recovery == "slotted":
        require(slots == ["_a", "_b"])
        names.update("recovery"+s+".img" for s in slots)
    else:
        require(recovery == "in-boot")
    efi = plan["changed_efi"]
    require(type(efi) is list and len(efi) <= 128)
    seen = set()
    for path in efi:
        require(re.fullmatch(r"EFI/(?:[a-zA-Z0-9_-]+/)+[a-zA-Z0-9_.-]+\.[Ee][Ff][Ii]", path))
        require(path.casefold() not in seen)
        seen.add(path.casefold())
        names.add(path)
    return names


def verify(plan, manifest, pin, measure):
    require(HEX.fullmatch(pin) and hashlib.sha256(manifest).hexdigest() == pin)
    data = parse(manifest)
    require(data["profile"] == "tab-s9-fe-plus" and data["identity"] == plan)
    names = required(plan)
    files = data["files"]
    require(type(files) is dict and set(files) == names)
    for name in sorted(names):
        item = files[name]
        require(type(item["bytes"]) is int and item["bytes"] > 0)
        require(HEX.fullmatch(item["sha256"]))
        require(measure(name) == (item["bytes"], item["sha256"]))
    return {"checked": len(names), "restore_allowed": False, "installation_allowed": False}


def regular(root, name):
    path = root
    require(root.is_dir() and not root.is_symlink())
    for part in name.split("/"):
        path = path / part
        require(not path.is_symlink())
    require(path.is_file() and path.resolve().is_relative_to(root.resolve()))
    return path


def review(root, expected, pin):
    def measure(name):
        with regular(root, name).open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
            return f.seek(0, 2), digest

    def small(path):
        require(path.is_file() and not path.is_symlink())
        with path.open("rb") as f:
            return f.read(131073)

    return verify(parse(small(expected)), small(regular(root, "manifest.json")), pin, measure)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("expected", type=Path)
    parser.add_argument("manifest_sha256")
    args = parser.parse_args()
    try:
        print(json.dumps(review(args.folder, args.expected, args.manifest_sha256)))
    except (OSError, ValueError, TypeError, KeyError, RecursionError, RuntimeError):
        raise SystemExit("BLOCKED: could not verify complete SM-X610 backup") from None
