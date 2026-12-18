from check import profiles,match,inspect_efi
import unittest
from pathlib import Path
class Tests(unittest.TestCase):
    def test_variants(self):
        rows=profiles()
        for item in rows.values():
            a=item['android']
            self.assertIs(item,match(rows,a['model'],a['codename'],a['chip']))
            self.assertFalse(item['windows']['installation'])
            for other in rows.values():
                if item!=other:
                    with self.assertRaises(ValueError):match(rows,other['android']['model'],a['codename'],a['chip'])
            with self.assertRaises(ValueError):match(rows,a['model'],a['codename'],'unknown')
    def test_kernel_is_not_efi(self):
        with self.assertRaises(ValueError):inspect_efi(Path(__file__))
if __name__=='__main__':unittest.main()
