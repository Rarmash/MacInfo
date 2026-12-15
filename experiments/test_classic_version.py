import unittest
from classic_version import verify


class VersionTest(unittest.TestCase):
    def test_exact_metadata(self):
        verify(bytes.fromhex("00728000000005302e372e32124d6163496e666f20302e372e322028323629"),
               "0.7.2", "26")

    def test_disagreeing_binary_metadata(self):
        good = bytes.fromhex("00728000000005302e372e32124d6163496e666f20302e372e322028323629")
        for value in (None, b"", good[:-1], good[:-2] + b"4)",
                      good[:1] + bytes((0x70,)) + good[2:]):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "does not match"):
                    verify(value, "0.7.2", "26")


if __name__ == "__main__":
    unittest.main()
