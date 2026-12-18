"""Read-only review of an offline GPT image and private prerequisite evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import uuid
import zlib

ESP = uuid.UUID("c12a7328-f81f-11d2-ba4b-00a0c93ec93b")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def layout(f, sector):
    require(type(sector) is int and sector in (512, 4096), "sector_size")
    size = f.seek(0, 2)
    end = size // sector - 1
    require(end > 5 and size % sector == 0, "disk_length")

    def read(lba, n):
        f.seek(lba * sector)
        data = f.read(n)
        require(len(data) == n, "short_read")
        return data

    def header(lba, other):
        h = bytearray(read(lba, sector))
        sig, rev, length, crc, reserved, here, peer, first, last, guid, table, count, width, tcrc = (
            struct.unpack_from("<8sIIIIQQQQ16sQIII", h))
        require(sig == b"EFI PART" and rev == 65536 and 92 <= length <= sector
                and not reserved and here == lba and peer == other, "gpt_header")
        h[16:20] = bytes(4)
        require(zlib.crc32(h[:length]) == crc, "gpt_header_crc")
        require(1 < first <= last < end and any(guid), "gpt_geometry")
        require(width == 128 and 128 <= count <= 4096, "unsupported_entry_layout")
        blocks = (count * width + sector - 1) // sector
        require((lba == 1 and 2 <= table and table + blocks <= first) or
                (lba == end and last < table and table + blocks <= end), "table_bounds")
        entries = read(table, count * width)
        require(zlib.crc32(entries) == tcrc, "entry_crc")
        return guid, first, last, entries

    primary = header(1, end)
    require(primary == header(end, 1), "gpt_mirror")
    guid, first, last, entries = primary
    names, ids, ranges = set(), set(), []
    esp = 0
    for kind, uid, low, high, _, raw in struct.iter_unpack("<16s16sQQQ72s", entries):
        if not any(kind):
            continue
        require(any(uid) and uid not in ids and first <= low <= high <= last, "partition_bounds")
        ids.add(uid)
        name = raw.decode("utf-16le").rstrip("\0").casefold()
        require("\0" not in name and (not name or name not in names), "partition_name")
        names.add(name)
        ranges.append((low, high))
        if uuid.UUID(bytes_le=kind) == ESP:
            esp += 1
            boot = read(low, 512)
            require(boot[510:512] == b"\x55\xaa" and boot[82:90] == b"FAT32   " and
                    int.from_bytes(boot[11:13], "little") == sector, "esp_header")
    require(esp == 1, "esp_count")
    gaps = []
    cursor = first
    for low, high in sorted(ranges):
        require(cursor <= low, "overlap")
        gaps.append((cursor, low - cursor))
        cursor = high + 1
    gaps.append((cursor, last - cursor + 1))
    return str(uuid.UUID(bytes_le=guid)), names, gaps


def assess(plan, disk, media, iso):
    sector = plan.get("sector_bytes")
    guid, names, gaps = layout(disk, sector)
    require(plan.get("model") == "SM-X610" and plan.get("soc") == "s5e8835"
            and plan.get("device") == "gts9fepwifi", "identity")
    require(plan.get("disk_guid") == guid and plan.get("controller") == "13500000.ufs"
            and plan.get("external") is False, "wrong_disk")
    charge = plan.get("battery_percent")
    require(type(charge) is int and 50 <= charge <= 100 and plan.get("charging") is True, "power")
    require(plan.get("data_encrypted") is True and "userdata" in names, "encryption_unknown")
    slot = plan.get("slot")
    require(slot in ("single", "a", "b"), "slot_unknown")
    expected = {p + suffix for p in ("boot", "vbmeta")
                for suffix in (("",) if slot == "single" else ("_a", "_b"))}
    variants = {"boot", "vbmeta", "boot_a", "boot_b", "vbmeta_a", "vbmeta_b"}
    require(names & variants == expected, "slot_mismatch")
    start, needed = plan.get("start_lba"), plan.get("required_bytes")
    require(type(start) is int and type(needed) is int and needed > 0, "space_unknown")
    require(any(low <= start and (low+count-start)*sector >= needed
                for low, count in gaps), "protected_or_insufficient")
    require(media.get("Architecture") == "ARM64" and media.get("IsoHashChecked") is True
            and media.get("InstallationAllowed") is False, "media_architecture")
    digest = plan.get("trusted_iso_sha256")
    require(isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest)
            and media.get("IsoSHA256") == digest and iso.seek(0, 2) > 0, "media_identity")
    iso.seek(0)
    require(hashlib.file_digest(iso, "sha256").hexdigest() == digest, "media_integrity")
    return {"installation_allowed": False, "status": "Development",
            "blocked": "physical_platform_and_recovery_unverified"}


def regular(path):
    require(path.is_file() and not path.is_symlink(), "regular_file_required")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("plan", "disk", "control", "iso"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        plan, report = (json.loads(regular(p).read_text(encoding="utf-8-sig"))
                        for p in (args.plan, args.control))
        with regular(args.disk).open("rb") as disk, regular(args.iso).open("rb") as iso:
            result = assess(plan, disk, report["Media"], iso)
    except (UnicodeError, json.JSONDecodeError, OSError, KeyError, TypeError, AttributeError):
        raise SystemExit("BLOCKED: unreadable or incomplete evidence") from None
    except ValueError as exc:
        raise SystemExit("BLOCKED: " + str(exc)) from None
    print(json.dumps(result))
    raise SystemExit(2)
