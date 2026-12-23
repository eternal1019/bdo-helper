import unittest

from updater import is_newer


class VersionTest(unittest.TestCase):
    def test_newer(self):
        self.assertTrue(is_newer("2026.12.23.3", "2026.12.23.2"))
        self.assertTrue(is_newer("2027.1.7.1", "2026.12.23.9"))

    def test_not_newer(self):
        self.assertFalse(is_newer("2026.12.23.2", "2026.12.23.2"))
        self.assertFalse(is_newer("2026.12.22.9", "2026.12.23.2"))


if __name__ == "__main__":
    unittest.main()
