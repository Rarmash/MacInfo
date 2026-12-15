import unittest
from classic_version import verify


class VersionTest(unittest.TestCase):
    def test_exact_metadata(self):
        verify(bytes.fromhex("00718000000005302e372e31124d6163496e666f20302e372e312028323529"),
               "0.7.1", "25")

    def test_disagreeing_binary_metadata(self):
        good = bytes.fromhex("00718000000005302e372e31124d6163496e666f20302e372e312028323529")
        for value in (None, b"", good[:-1], good[:-2] + b"4)",
                      good[:1] + bytes((0x70,)) + good[2:]):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "does not match"):
                    verify(value, "0.7.1", "25")


if __name__ == "__main__":
    unittest.main()
