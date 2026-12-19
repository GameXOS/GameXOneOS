import io
import json
import unittest
from x610_audit import BASE, REQUIRED, pe_info, review
from x610_resources import boot_evidence


class Evidence(unittest.TestCase):
    def setUp(self):
        self.p, self.b = (json.loads((BASE / d / "SM-X610.json").read_text(encoding="utf8"))
                          for d in ("profiles", "hardware"))

    def test_locked_android_is_not_windows_evidence(self):
        data = review(self.p, self.b, {})
        self.assertFalse(data["installation_allowed"])
        self.assertIsNone(data["platform"]["oneos_independent_loader"])
        self.assertEqual(set(data["drivers"]), set(REQUIRED))
        for driver in data["drivers"].values():
            self.assertIsNone(driver["candidate"])
            self.assertIsNone(driver["windows_hardware_id"])
            self.assertIsNone(driver["verified_source"])

    def test_latest_android_capture_is_not_windows_evidence(self):
        data = review(self.p, self.b, {})
        self.assertEqual(data["android_capture"]["date"], "2026-12-18")
        self.assertEqual(data["latest_android_capture"]["date"], "2026-12-19")
        self.assertIsNone(data["latest_android_capture"]["locked"])
        self.assertIn("Mali-G68 MP5", data["drivers"]["gpu"]["android_observations"])
        self.assertIsNone(data["drivers"]["gpu"]["verified_source"])
        self.assertFalse(data["installation_allowed"])

    def test_port_core_is_not_native_driver(self):
        data = review(self.p, self.b, {})
        for role, driver in data["drivers"].items():
            self.assertEqual(driver["offline_protocol_core"], role in ("touch", "pen"))
            self.assertIsNone(driver["verified_source"])
            self.assertEqual(driver["profile_status"], "unverified")
        self.assertFalse(data["installation_allowed"])

    def test_board_mismatch(self):
        self.b["soc"]["id"] = "other"
        with self.assertRaises(ValueError):
            review(self.p, self.b, {})

    def test_unexpected_enablement(self):
        self.p["windows"]["installation"] = True
        with self.assertRaises(ValueError):
            review(self.p, self.b, {})

    def test_boot_state(self):
        props = {"ro.boot.flash.locked": "1", "ro.boot.vbmeta.device_state": "locked",
                 "ro.boot.verifiedbootstate": "green", "ro.bootloader": "private",
                 "ro.build.version.incremental": "X610XXUGFZK4"}
        data = boot_evidence(props.__getitem__)
        self.assertTrue(data["locked"])
        self.assertIsNone(data["uefi_secure_boot"])
        self.assertIsNone(data["bootloader_version"])
        self.assertEqual(data["build"], "X610XXUGFZK4")
        props["ro.boot.flash.locked"] = "0"
        self.assertIsNone(boot_evidence(props.__getitem__)["locked"])
        self.assertTrue(all(v is None for v in boot_evidence(lambda k: "").values()))

    def test_invalid_pe(self):
        for data in (b"", b"MZ", b"MZ" + bytes(62)):
            with self.assertRaises(ValueError):
                pe_info(io.BytesIO(data))


if __name__ == "__main__":
    unittest.main()
