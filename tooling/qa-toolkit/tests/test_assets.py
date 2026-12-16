import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from toolkit.asset_verify import MANIFEST, NAMES, digest, disk, macbinary, mach_cpus, validate_zip, verify_assets

OFFICIAL = Path(os.environ.get('MACINFO_ASSET_TEST_DIR', Path(__file__).with_name('official')))


class VerificationTests(unittest.TestCase):
    def test_inventory_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            result = verify_assets(Path(d))
        self.assertEqual(len(result['items']), 21)
        self.assertEqual(len(NAMES), 20)
        self.assertEqual(result['status'], 'blocked')
        self.assertNotIn(d, str(result))

    def test_wrong_manifest_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / MANIFEST).write_text('0'*64 + '  ../../outside\n')
            (root / 'INSTALL.txt').write_text('valid text but unverified')
            result = verify_assets(root)
            self.assertEqual(result['status'], 'failed')
            self.assertEqual(result['items'][0]['status'], 'failed')
            self.assertTrue(all(i['status'] == 'blocked' for i in result['items'][1:]))

    def test_zip_unsafe_and_casefold_collision(self):
        for names in [('../MacInfo.bin',), ('MacInfo.bin', 'macinfo.bin'), ('/absolute',),
                      ('x\\y',), ('x:y',)]:
            with self.subTest(names=names), tempfile.TemporaryDirectory() as d:
                p = Path(d) / 'fixture.zip'
                with zipfile.ZipFile(p, 'w') as z:
                    for n in names:
                        z.writestr(n, b'a')
                with self.assertRaises(ValueError):
                    validate_zip(p, 'MacInfo-0.7.2-classic-fat.zip')

    def test_zip_crc(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'fixture.zip'
            with zipfile.ZipFile(p, 'w') as z:
                z.writestr('MacInfo.bin', b'unique-payload')
            p.write_bytes(p.read_bytes().replace(b'unique-payload', b'damage-payload'))
            with self.assertRaises(ValueError):
                validate_zip(p, 'MacInfo-0.7.2-classic-fat.zip')

    def test_disk_offset_and_size(self):
        img = bytearray(409600)
        img[1024:1026] = b'\xd2\xd7'
        disk('test-400k.dsk', img)
        for wrong in [b'X' + img[:-1], img[:-1]]:
            with self.assertRaises(ValueError):
                disk('test-400k.dsk', wrong)

    def test_macbinary_crc_and_resource_fork(self):
        from binascii import crc_hqx
        d = bytearray(256)
        d[1] = 1
        d[2] = 77
        d[65:69] = b'APPL'
        struct.pack_into('>II', d, 83, 0, 64)
        struct.pack_into('>H', d, 124, crc_hqx(d[:124], 0))
        struct.pack_into('>4I', d, 128, 16, 24, 8, 28)
        macbinary(d)
        bad = bytearray(d)
        bad[2] = 78
        for wrong in [bad, d[:-1], d[:128]+bytes(128)]:
            with self.assertRaises(ValueError):
                macbinary(wrong)

    def test_macho_load_command_bounds(self):
        d = b'\xce\xfa\xed\xfe' + struct.pack('<8I', 7, 3, 2, 1, 8, 0, 1, 8)
        self.assertEqual(mach_cpus(d), {7})
        with self.assertRaises(struct.error):
            mach_cpus(d[:20])
        with self.assertRaises(ValueError):
            mach_cpus(d[:-1])

    @unittest.skipUnless((OFFICIAL / MANIFEST).is_file(), 'official assets not staged')
    def test_all_official_files(self):
        result = verify_assets(OFFICIAL)
        self.assertEqual(result['status'], 'passed', result)
        self.assertEqual(len(result['items']), 21)

    def test_payload_hash_before_parser(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            named = 'MacInfo-0.7.2-build26-universal.zip'
            sums = ''.join('0'*64+'  '+n+'\n' for n in sorted(NAMES))
            (root / MANIFEST).write_text(sums)
            (root / named).write_bytes(b'damaged')
            with patch('toolkit.asset_verify.PIN', digest(root / MANIFEST)), patch('toolkit.asset_verify.validate_zip') as validate:
                result = verify_assets(root)
                validate.assert_not_called()
            self.assertEqual(result['status'], 'failed')
            self.assertEqual(next(i for i in result['items'] if i['name'] == named)['checks'], [])


if __name__ == '__main__':
    unittest.main()
