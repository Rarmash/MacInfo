"""Reject malformed Classic components before merging or distributing them."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
from verify import CFRG, VERSION, expected, read_macbinary

m68k_path, ppc_path = map(Path, sys.argv[1:])
del sys.argv[1:]


class InvalidComponents(unittest.TestCase):
    def setUp(self):
        self.m68k = read_macbinary(m68k_path, metadata=True)
        self.ppc = read_macbinary(ppc_path, metadata=True)

    def change_ppc(self, key, offset):
        data, attrs, name = self.ppc[3][key]
        edited = bytearray(data)
        edited[offset] ^= 1
        self.ppc[3][key] = bytes(edited), attrs, name

    def test_missing_code(self):
        del self.m68k[3][b"CODE", 1]
        with self.assertRaisesRegex(ValueError, "CODE"):
            expected(self.m68k, self.ppc)

    def test_corrupt_cfrg(self):
        self.change_ppc(CFRG, 32)
        with self.assertRaisesRegex(ValueError, "cfrg"):
            expected(self.m68k, self.ppc)

    def test_pef_offset(self):
        self.change_ppc(CFRG, 59)
        with self.assertRaisesRegex(ValueError, "offset"):
            expected(self.m68k, self.ppc)

    def test_conflicting_resource(self):
        self.change_ppc((b"MENU", 128), 0)
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            expected(self.m68k, self.ppc)

    def test_version_mismatch(self):
        self.change_ppc(VERSION, 0)
        with self.assertRaisesRegex(ValueError, "versions differ"):
            expected(self.m68k, self.ppc)

    def test_macbinary_crc(self):
        data = bytearray(m68k_path.read_bytes())
        data[125] ^= 1
        with tempfile.TemporaryDirectory() as directory:
            damaged = Path(directory) / "MacInfo.bin"
            damaged.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "CRC"):
                read_macbinary(damaged)


if __name__ == "__main__":
    unittest.main()
