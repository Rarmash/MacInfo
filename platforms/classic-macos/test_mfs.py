"""Host tests with synthetic, non-executable CODE resources (no Apple media)."""
import binascii
from pathlib import Path
import struct
import tempfile
import unittest

import mfs


def fixture(data):
    payload = struct.pack(">I", 1) + b"x" + struct.pack(">I", 2048) + bytes(range(256)) * 8
    types = struct.pack(">H4sHH", 0, b"CODE", 1, 10)
    types += struct.pack(">hHIIhHII", 0, 0xFFFF, 0, 0, 1, 0xFFFF, 5, 0)
    header = struct.pack(">4I", 256, 256 + len(payload), len(payload), 28 + len(types))
    resources = header + bytes(240) + payload + header + bytes(8)
    resources += struct.pack(">HH", 28, 28 + len(types)) + types
    macbinary = bytearray(128)
    macbinary[1:9] = b"\x07MacInfo"
    macbinary[65:73] = b"APPLMcIn"
    struct.pack_into(">II", macbinary, 83, len(data), len(resources))
    struct.pack_into(">H", macbinary, 124, binascii.crc_hqx(macbinary[:124], 0))
    return macbinary + data + bytes(-len(data) % 128) + resources + bytes(-len(resources) % 128)


class TransferDisk(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.app = Path(self.temp.name) / "MacInfo.bin"
        self.app.write_bytes(fixture(b"data!" * 300))

    def test_round_trip(self):
        image = mfs.build(self.app)
        self.assertEqual(len(image), 409600)
        self.assertEqual(mfs.verify(self.app, image), (5, 386))
        self.assertEqual(mfs.build(self.app), image)

    def test_empty_data_fork(self):
        self.app.write_bytes(fixture(b""))
        self.assertEqual(mfs.verify(self.app, mfs.build(self.app)), (3, 388))

    def test_full_disk_and_too_large(self):
        self.app.write_bytes(fixture(bytes(388 * 1024)))
        self.assertEqual(mfs.verify(self.app, mfs.build(self.app)), (391, 0))
        self.app.write_bytes(fixture(bytes(388 * 1024 + 1)))
        with self.assertRaisesRegex(ValueError, "do not fit"):
            mfs.build(self.app)

    def test_changed_fork(self):
        image = bytearray(mfs.build(self.app))
        image[mfs.DATA] ^= 1
        with self.assertRaisesRegex(ValueError, "changed a fork"):
            mfs.verify(self.app, image)

    def test_broken_allocation_chain(self):
        image = bytearray(mfs.build(self.app))
        image[mfs.MDB + 65] = 0x20  # Point block 2 at itself.
        with self.assertRaisesRegex(ValueError, "Broken or shared"):
            mfs.verify(self.app, image)

    def test_reserved_tail_and_metadata(self):
        image = bytearray(mfs.build(self.app))
        image[mfs.LAST] ^= 1
        with self.assertRaisesRegex(ValueError, "reserved MFS tail"):
            mfs.verify(self.app, image)
        image = bytearray(mfs.build(self.app))
        image[mfs.DIR + 6] ^= 1
        with self.assertRaisesRegex(ValueError, "Finder metadata"):
            mfs.verify(self.app, image)

    def test_probe_creator_and_flags(self):
        blob = bytearray(self.app.read_bytes())
        blob[69:73] = b"????"
        struct.pack_into(">H", blob, 124, binascii.crc_hqx(blob[:124], 0))
        self.app.write_bytes(blob)
        with self.assertRaisesRegex(ValueError, "APPL/McIn"):
            mfs.build(self.app)
        image = mfs.build(self.app, probe=True)
        self.assertEqual(mfs.verify(self.app, image, probe=True), (5, 386))
        self.assertEqual(image[mfs.DIR + 2:mfs.DIR + 12], b"APPL????\0\0")

    def test_crc_and_resource_directory(self):
        blob = bytearray(self.app.read_bytes())
        blob[124] ^= 1
        self.app.write_bytes(blob)
        with self.assertRaisesRegex(ValueError, "CRC"):
            mfs.build(self.app)
        blob[124] ^= 1
        resource_start = 128 + (1500 + 127) // 128 * 128
        blob[resource_start:resource_start + 4] = bytes(4)
        self.app.write_bytes(blob)
        with self.assertRaisesRegex(ValueError, "Resource fork"):
            mfs.build(self.app)


if __name__ == "__main__":
    unittest.main()
