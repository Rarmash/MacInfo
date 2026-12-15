import unittest
from classic_version import verify


class VersionTest(unittest.TestCase):
    def test_exact_metadata(self):
        verify(bytes.fromhex("00708000000005302e372e30124d6163496e666f20302e372e302028323429"),
               "0.7.0", "24")

    def test_disagreeing_binary_metadata(self):
        good = bytes.fromhex("00708000000005302e372e30124d6163496e666f20302e372e302028323429")
        for value in (None, b"", good[:-1], good[:-2] + b"3)",
                      good[:1] + bytes((0x63,)) + good[2:]):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "does not match"):
                    verify(value, "0.7.0", "24")


if __name__ == "__main__":
    unittest.main()
