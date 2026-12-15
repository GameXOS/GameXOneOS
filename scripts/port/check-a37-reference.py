"""Cross-check the imported OneOS hardware facts, not iOS boot evidence."""
import json
import pathlib
import tomllib

root = pathlib.Path(__file__).resolve().parents[2]
ref = json.loads((root / "profiles/a37-oneos-reference.json").read_text())
catalog = json.loads((root / "devices.json").read_text())
rows = [r for r in catalog["devices"] if r["name"] == "galaxy-a37"]
assert len(rows) == 1, "missing or duplicate A37 row"
row = rows[0]
assert row["models"] == [ref["observed_model"], ref["observed_model"] + "/DS"]
assert all(m.startswith(ref["model_prefix"]) for m in row["models"])
assert row["devices"] == [ref["device"]]
assert row["socs"] == [ref["soc"]]
assert row["images"] == ["20F66"]
assert row["takeover"] is False and row["tested"] is False
host = tomllib.loads((root / "profiles/host-galaxy-a37-s5e8845.toml").read_text())
assert host["host"]["models"] == row["models"]
assert host["host"]["devices"] == row["devices"]
assert host["host"]["socs"] == row["socs"]
assert host["host"]["kernel"].startswith(ref["kernel_series"] + ".")
assert host["panel"]["native_resolution"] == ref["panel"]
assert host["panel"]["refresh_hz"] == max(ref["refresh_hz"])
assert host["input"]["touch"].startswith(ref["touch"] + " ")
assert host["host"]["takeover"] is False and host["gpu"]["backend"] == "2d"
assert ref["android_guest_tested"] is False and ref["ios_guest_tested"] is False
print("OneOS reference and OneiOS hosted A37 profile agree; guest boot NOT verified.")
