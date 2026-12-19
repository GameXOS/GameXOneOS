import hashlib
import io
import unittest
from unittest.mock import patch
from x610_preflight import assess


class Review(unittest.TestCase):
    def setUp(self):
        self.names = {"boot_a", "boot_b", "vbmeta_a", "vbmeta_b", "userdata", "recovery"}
        digest = hashlib.sha256(b"unit-test input").hexdigest()
        self.plan = dict(model="SM-X610", soc="s5e8835", device="gts9fepwifi", sector_bytes=512,
                         disk_guid="expected", controller="13500000.ufs", external=False,
                         battery_percent=80, charging=True, data_encrypted=True, slot="a",
                         start_lba=4096, required_bytes=1024, trusted_iso_sha256=digest)
        self.media = dict(Architecture="ARM64", IsoHashChecked=True, IsoSHA256=digest,
                          InstallationAllowed=False)

    def run_review(self, data=b"unit-test input"):
        with patch("x610_preflight.layout", return_value=("expected", self.names, [(4096, 2)])):
            return assess(self.plan, None, self.media, io.BytesIO(data))

    def test_no_authorization(self):
        self.assertFalse(self.run_review()["installation_allowed"])
        self.names = {"boot", "vbmeta", "userdata"}
        self.plan["slot"] = "single"
        self.assertFalse(self.run_review()["installation_allowed"])

    def test_mismatches(self):
        for field, wrong, error in [
                ("model", "SM-X620", "identity"), ("controller", "usb", "wrong_disk"),
                ("disk_guid", "another", "wrong_disk"), ("external", True, "wrong_disk"),
                ("battery_percent", 49, "power"), ("charging", False, "power"),
                ("slot", "single", "slot_mismatch"), ("slot", None, "slot_unknown"),
                ("data_encrypted", None, "encryption_unknown"),
                ("required_bytes", 1025, "protected_or_insufficient"),
                ("start_lba", 4095, "protected_or_insufficient"),
                ("start_lba", 4097, "protected_or_insufficient")]:
            with self.subTest(field=field), patch.dict(self.plan, {field: wrong}):
                with self.assertRaisesRegex(ValueError, error):
                    self.run_review()

    def test_missing_slot(self):
        self.names.remove("vbmeta_b")
        with self.assertRaisesRegex(ValueError, "slot_mismatch"):
            self.run_review()

    def test_media(self):
        for key, value in (("Architecture", "x64"), ("IsoSHA256", None), ("IsoHashChecked", False)):
            with patch.dict(self.media, {key: value}), self.assertRaises(ValueError):
                self.run_review()
        with self.assertRaisesRegex(ValueError, "media_integrity"):
            self.run_review(b"changed")




class ProtectedSystems(unittest.TestCase):
    def test_windows_oneos_ranges_and_boundary_crossings(self):
        case = Review()
        case.setUp()
        # Simulated occupied LBAs 10..19 (Windows), 30..39 (OneOS).
        with patch("x610_preflight.layout", return_value=(
                "expected", case.names | {"windows", "oneos"}, [(5, 5), (20, 10), (40, 6)])):
            for start in range(5, 45):
                case.plan["start_lba"] = start
                if (9 <= start <= 19) or (29 <= start <= 39):
                    with self.assertRaisesRegex(ValueError, "protected_or_insufficient"):
                        assess(case.plan, None, case.media, io.BytesIO(b"unit-test input"))
                else:
                    result = assess(case.plan, None, case.media, io.BytesIO(b"unit-test input"))
                    self.assertFalse(result["installation_allowed"])


if __name__ == "__main__":
    unittest.main()
