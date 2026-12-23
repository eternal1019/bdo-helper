"""Run with: python -m unittest -v"""

import unittest
from datetime import datetime, timedelta

from rift import due_reminders, format_remaining, status

KILLED = datetime(2026, 12, 21, 21, 0)


class RiftTest(unittest.TestCase):
    def test_waiting(self):
        s = status("紅鼻子", KILLED, KILLED + timedelta(days=2))
        self.assertFalse(s.spawned)
        self.assertEqual(s.next_spawn, KILLED + timedelta(hours=120))
        self.assertEqual(s.remaining, timedelta(days=3))

    def test_spawned_level_decays(self):
        spawn = KILLED + timedelta(hours=120)
        self.assertEqual(status("貝克", KILLED, spawn).level, 5)
        self.assertEqual(status("貝克", KILLED, spawn + timedelta(days=2, hours=1)).level, 3)
        self.assertEqual(status("貝克", KILLED, spawn + timedelta(days=30)).level, 1)

    def test_never_recorded(self):
        s = status("摩斯肯", None, KILLED)
        self.assertTrue(s.spawned)
        self.assertIsNone(s.level)

    def test_format(self):
        self.assertEqual(format_remaining(timedelta(days=1, hours=2, minutes=3)), "1 天 2 小時 3 分")
        self.assertEqual(format_remaining(timedelta(minutes=45)), "45 分")


    def test_reminder_once_per_spawn_across_restarts(self):
        spawn = KILLED + timedelta(hours=120)
        killed = {"紅鼻子": KILLED}
        # 出現後 9 分鐘還不彈，10 分鐘才彈
        due, notified = due_reminders(killed, set(), spawn + timedelta(minutes=9), timedelta(minutes=10))
        self.assertEqual(due, [])
        due, notified = due_reminders(killed, notified, spawn + timedelta(minutes=10), timedelta(minutes=10))
        self.assertEqual([s.boss for s in due], ["紅鼻子"])
        # 存檔後重開（notified 從存檔讀回）不再彈，隔天開也不彈
        due, notified = due_reminders(killed, notified, spawn + timedelta(days=1), timedelta(minutes=10))
        self.assertEqual(due, [])
        # 打完進入下一週期，舊紀錄被清掉、新週期會再提醒
        killed = {"紅鼻子": spawn + timedelta(days=1)}
        due, notified = due_reminders(killed, notified, spawn + timedelta(days=6, minutes=10), timedelta(minutes=10))
        self.assertEqual([s.boss for s in due], ["紅鼻子"])
        self.assertEqual(len(notified), 1)


if __name__ == "__main__":
    unittest.main()
