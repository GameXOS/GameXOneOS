"""SM-X610 port prerequisite gate. Host-only; never emits firmware."""
import json
from pathlib import Path

REQUIRED = ("authorized_boot", "memory_map", "gic", "timer", "psci",
            "ufs", "usb", "display", "gpio", "i2c", "spi", "power", "thermal",
            "arm64_driver_sources", "recovery")

def missing(evidence):
    return [key for key in REQUIRED if not isinstance(evidence.get(key), dict)
            or evidence[key].get("reviewed") is not True
            or not evidence[key].get("source_revision")
            or not evidence[key].get("board_reference")]

def report(evidence):
    return {"model": "SM-X610", "soc": "s5e8835",
            "missing_evidence": missing(evidence),
            "installation_allowed": False, "physical_boot_verified": False}

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    result = report(json.loads(args.evidence.read_text(encoding="utf-8")))
    print(json.dumps(result, indent=2))
    raise SystemExit(2 if result["missing_evidence"] else 0)
