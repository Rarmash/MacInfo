import unittest
from classic_version import verify


class VersionTest(unittest.TestCase):
    def test_exact_metadata(self):
        verify(bytes.fromhex("01008000000005312e302e30124d6163496e666f20312e302e302028323729"),
               "1.0.0", "27")

    def test_disagreeing_binary_metadata(self):
        good = bytes.fromhex("01008000000005312e302e30124d6163496e666f20312e302e302028323729")
        for value in (None, b"", good[:-1], good[:-2] + b"4)",
                      good[:1] + bytes((0x01,)) + good[2:]):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "does not match"):
                    verify(value, "1.0.0", "27")


if __name__ == "__main__":
    unittest.main()
