import io
import unittest
import zipfile
from unittest.mock import patch

from x610_resources import IDENTITY
from x610_share import summarize


def archive(extra=""):
    data = io.BytesIO()
    prefix = "findings-SM-X610-2026-12-18/"
    fields = dict(IDENTITY, **{
        "ro.boot.flash.locked": "1", "ro.boot.vbmeta.device_state": "locked",
        "ro.boot.verifiedbootstate": "green", "ro.bootloader": "X610TEST0001",
        "ro.build.version.incremental": "X610TEST0002", "ro.serialno": "private",
    })
    with zipfile.ZipFile(data, "w") as z:
        z.writestr(prefix+"props/getprop.txt",
                   "".join(f"[{k}]: [{v}]\n" for k, v in fields.items()) + extra)
        z.writestr(prefix+"input/proc_bus_input_devices.txt",
                   'N: Name="sec_touchscreen"\nS: Sysfs=/devices/platform/13810000.spi/private')
        z.writestr(prefix+"log.txt", "example@example.com")
    return data


class Share(unittest.TestCase):
    def test_exact_allowlist_offline(self):
        with patch("subprocess.run", side_effect=AssertionError("unexpected device access")):
            self.assertEqual(summarize(archive()), {
                "model": "SM-X610", "source": "android_inventory_only",
                "installation_allowed": False, "bootloader_locked": True,
                "android_verified_boot": "green",
                "platform_paths_observed": {"ufs": True, "touch_spi": True,
                                            "pen_i2c": False, "power": False},
            })

    def test_ambiguous_evidence_rejected(self):
        for field in ("ro.boot.verifiedbootstate", "ro.product.model", "ro.boot.boot_devices"):
            with self.assertRaises(ValueError):
                summarize(archive(f"[{field}]: [private]\n"))

    def test_invalid_archive_rejected(self):
        with self.assertRaises(zipfile.BadZipFile):
            summarize(io.BytesIO(b"incomplete"))


if __name__ == "__main__":
    unittest.main()
