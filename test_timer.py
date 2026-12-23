"""Run with: python -m unittest -v"""

import unittest

from timer_core import finish_clock_text, format_duration, total_seconds


class TimerTest(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total_seconds(1.1, 100), 110.0)
        with self.assertRaises(ValueError):
            total_seconds(-1, 10)

    def test_format(self):
        self.assertEqual(format_duration(90), "1:30")
        self.assertEqual(format_duration(3661), "1:01:01")
        self.assertEqual(format_duration(0), "0:00")

    def test_finish_clock(self):
        self.assertEqual(finish_clock_text(23, 50, 1200), "00:10")
        self.assertEqual(finish_clock_text(9, 0, 3600), "10:00")


if __name__ == "__main__":
    unittest.main()
