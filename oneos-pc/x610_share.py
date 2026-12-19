"""Produce a fixed-vocabulary diagnostic summary from an offline findings ZIP."""
import argparse
import json
import zipfile
import zlib

from x610_resources import NODES, from_report


def summarize(stream):
    record = from_report(stream)
    boot = record["android_boot"]
    paths = record["android_paths"]
    locked = boot["locked"]
    state = boot["verified_boot"]
    return {
        "model": "SM-X610",
        "source": "android_inventory_only",
        "installation_allowed": False,
        "bootloader_locked": locked if type(locked) is bool else None,
        "android_verified_boot": state if state in ("green", "yellow", "orange", "red") else None,
        "platform_paths_observed": {
            role: paths.get(role) == path for role, path in NODES.items()
        },
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive")
    args = parser.parse_args()
    try:
        summary = summarize(args.archive)
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, zlib.error, EOFError):
        raise SystemExit("No summary: incomplete or incompatible offline inventory") from None
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
