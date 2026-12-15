import unittest
from classic_version import verify


class VersionTest(unittest.TestCase):
    def test_exact_metadata(self):
        verify(bytes.fromhex("00638000000005302e362e33124d6163496e666f20302e362e332028323329"),
               "0.6.3", "23")

    def test_disagreeing_binary_metadata(self):
        good = bytes.fromhex("00638000000005302e362e33124d6163496e666f20302e362e332028323329")
        for value in (None, b"", good[:-1], good[:-2] + b"2)",
                      good[:1] + bytes((0x62,)) + good[2:]):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "does not match"):
                    verify(value, "0.6.3", "23")


if __name__ == "__main__":
    unittest.main()
