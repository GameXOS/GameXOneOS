from qemu_acpi import capture
import unittest


class Capture(unittest.TestCase):
    def test_table_extraction(self):
        ram = bytearray(4096)

        def put(pos, value):
            ram[pos:pos+8] = value.to_bytes(8, "little")

        def fix(pos, length, offset):
            ram[pos+offset] = 0
            ram[pos+offset] = -sum(ram[pos:pos+length]) % 256

        ram[:8] = b"RSD PTR "
        ram[15] = 2
        ram[20] = 36
        put(24, 256)
        fix(0, 20, 8)
        fix(0, 36, 32)
        for i in range(3):
            put(256+36+i*8, 512+256*i)
        put(512+140, 1280)
        for pos, sig, length in [(256, b"XSDT", 60), (512, b"FACP", 148),
                                 (768, b"APIC", 148), (1024, b"GTDT", 96),
                                 (1280, b"DSDT", 40)]:
            ram[pos:pos+4] = sig
            ram[pos+4] = length
            fix(pos, length, 9)

        def read(pos, size):
            return bytes(ram[pos:pos+size])

        self.assertEqual(len(capture(read, 0)), 6)
        for addr in [8, 32, 300, 580, 800, 1066, 1318]:
            ram[addr] ^= 1
            with self.assertRaises(ValueError):
                capture(read, 0)
            ram[addr] ^= 1


if __name__ == "__main__":
    unittest.main()
