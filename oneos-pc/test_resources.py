import io
import unittest
import zipfile
from x610_resources import from_report
from x610_resources import collect, IDENTITY


class Resources(unittest.TestCase):
    def test_offline_allowlist(self):
        prefix = "findings-SM-X610-2026-12-18/"
        props = "".join(f"[{k}]: [{v}]\n" for k, v in IDENTITY.items())
        for extra in ("", "[ro.product.model]: [SM-X110]\n"):
            data = io.BytesIO()
            with zipfile.ZipFile(data, "w") as z:
                z.writestr(prefix + "props/getprop.txt", props + extra + "[serial]: [private]")
                z.writestr(prefix + "input/proc_bus_input_devices.txt",
                           'N: Name="sec_touchscreen"\nS: Sysfs=/devices/platform/13810000.spi/input')
            if extra:
                with self.assertRaises(ValueError):
                    from_report(data)
            else:
                result = from_report(data)
                self.assertNotIn("private", str(result))
                self.assertEqual(set(result["android_paths"]), {"ufs", "touch_spi"})
                self.assertFalse(result["installation_allowed"])
                self.assertIsNone(result["android_boot"]["verified_boot"])

    def test_missing_and_other_boards(self):
        for key in IDENTITY:
            with self.assertRaises(ValueError):
                collect(lambda cmd, k: b"unknown" if k == key else IDENTITY[k].encode())

    def test_raw_cells_and_missing_devices(self):
        def fetch(cmd, *args):
            if cmd == "getprop":
                return IDENTITY.get(args[0], "").encode()
            path = args[-1]
            if "13500000.ufs" not in path:
                return b"Permission denied"
            if path.endswith("/compatible"):
                return b"vendor,fixture\0"
            if "/reg " in path:
                return bytes.fromhex("0000000013500000")
            return b"bad"
        data = collect(fetch)
        self.assertIsNone(data["android_boot"]["locked"])
        self.assertFalse(data["installation_allowed"])
        self.assertIsNone(data["raw_dt_cells"]["touch_spi"])
        self.assertEqual(data["raw_dt_cells"]["ufs"],
                         {"compatible": ["vendor,fixture"], "reg": ["00000000", "13500000"]})


if __name__ == "__main__":
    unittest.main()
