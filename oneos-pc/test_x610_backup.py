"""In-memory test vectors only. No tablet data or partition files are generated."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from x610_backup import regular, required, verify


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Backup(unittest.TestCase):
    def setUp(self):
        self.plan = dict(model="SM-X610", device="gts9fepwifi", soc="s5e8835",
                         build="X610TEST0001", bootloader="X610TEST0002",
                         disk_guid_sha256=sha(b"unit-test"), slots=["_a", "_b"],
                         recovery="dedicated", changed_efi=["EFI/BOOT/BOOTAA64.EFI"])
        self.before = {k: k.encode() for k in required(self.plan)}
        self.files = {k: dict(bytes=len(v), sha256=sha(v)) for k, v in self.before.items()}

    def audit(self, blobs, plan=None, pin=None):
        raw = json.dumps(dict(profile="tab-s9-fe-plus", identity=self.plan,
                              files=self.files)).encode()
        def measure(key):
            if key not in blobs:
                raise FileNotFoundError()
            return len(blobs[key]), sha(blobs[key])
        return verify(plan or self.plan, raw, pin or sha(raw), measure)

    def test_complete_never_restores(self):
        result = self.audit(self.before)
        self.assertEqual(result["checked"], 8)
        self.assertFalse(result["restore_allowed"])
        self.assertFalse(result["installation_allowed"])

    def test_each_missing_truncated_or_corrupt(self):
        for key in self.before:
            for mode in ("missing", "truncated", "corrupt"):
                data = self.before.copy()
                if mode == "missing":
                    del data[key]
                elif mode == "truncated":
                    data[key] = data[key][:-1]
                else:
                    data[key] = b"!" + data[key][1:]
                with self.subTest(key=key, mode=mode), self.assertRaises((OSError, ValueError)):
                    self.audit(data)

    def test_independent_identity_and_pin(self):
        for key, value in (("model", "SM-X620"), ("build", "X610TEST0003"),
                           ("bootloader", "X610TEST0004"), ("disk_guid_sha256", sha(b"other")),
                           ("slots", [""]), ("changed_efi", []), ("recovery", "in-boot")):
            with self.assertRaises(ValueError):
                self.audit(self.before, dict(self.plan, **{key: value}))
        with self.assertRaises(ValueError):
            self.audit(self.before, pin="0"*64)
        del self.files["EFI/BOOT/BOOTAA64.EFI"]
        with self.assertRaises(ValueError):
            self.audit(self.before)

    def test_paths_and_layouts(self):
        for paths in (["EFI/../BOOT.EFI"], ["EFI/A/B.efi", "EFI/a/b.EFI"], ["/tmp/file"]):
            with self.assertRaises(ValueError):
                required(dict(self.plan, changed_efi=paths))
        self.assertIn("recovery_b.img", required(dict(self.plan, recovery="slotted")))
        self.assertEqual(len(required(dict(self.plan, slots=[""], recovery="in-boot"))), 5)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"EFI").symlink_to(Path(__file__).resolve().parent, target_is_directory=True)
            with self.assertRaises(ValueError):
                regular(root, "EFI/test_x610_backup.py")


if __name__ == "__main__":
    unittest.main()
