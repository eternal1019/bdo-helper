"""Run with: python -m unittest -v"""

import unittest

import tray


class TrayTest(unittest.TestCase):
    def test_autostart_command_points_to_main(self):
        command = tray.autostart_command()
        self.assertIn("main.py", command)

    def test_non_windows_is_safe_noop(self):
        if tray.IS_WINDOWS:
            self.skipTest("Windows 上不測 no-op")
        self.assertFalse(tray.autostart_enabled())
        self.assertFalse(tray.set_autostart(True))
        # 非 Windows 不擋啟動
        self.assertTrue(tray.acquire_single_instance("黑沙小幫手 · 黑哥們"))


if __name__ == "__main__":
    unittest.main()
