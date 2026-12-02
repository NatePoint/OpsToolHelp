"""Тесты анализатора логов."""
import os
import tempfile
import unittest

from opspulse import logs

SAMPLE = """2026-12-01 10:00:01 INFO Service started
2026-12-01 10:00:05 ERROR Connection refused to 10.0.0.5:5432
2026-12-01 10:00:06 ERROR Connection refused to 10.0.0.5:5432
2026-12-01 10:00:07 WARN Slow query took 2.5s
2026-12-01 10:00:08 NOTICE Rolling restart planned
2026-12-01 11:00:01 FATAL Disk full on /var
2026-12-01 11:00:09 DEBUG Heartbeat ok
"""


class TestAnalyze(unittest.TestCase):
    def setUp(self):
        handle = tempfile.NamedTemporaryFile(
            "w", suffix=".log", delete=False, encoding="utf-8"
        )
        handle.write(SAMPLE)
        self.path = handle.name
        handle.close()
        self.stats = logs.analyze(self.path)

    def tearDown(self):
        os.unlink(self.path)

    def test_total_lines(self):
        self.assertEqual(self.stats["total_lines"], 7)

    def test_levels_normalized(self):
        levels = self.stats["levels"]
        self.assertEqual(levels.get("INFO"), 2)     # INFO + NOTICE
        self.assertEqual(levels.get("ERROR"), 2)
        self.assertEqual(levels.get("WARNING"), 1)  # WARN
        self.assertEqual(levels.get("CRITICAL"), 1)  # FATAL
        self.assertEqual(levels.get("DEBUG"), 1)

    def test_top_errors(self):
        keys = dict(self.stats["top_errors"])
        matches = [k for k in keys if "Connection refused" in k]
        self.assertTrue(matches, "повторяющаяся ошибка не найдена")
        self.assertEqual(keys[matches[0]], 2)

    def test_top_ips(self):
        ips = dict(self.stats["top_ips"])
        self.assertEqual(ips.get("10.0.0.5"), 2)

    def test_hours_and_error_hours(self):
        hours = dict(self.stats["hours"])
        self.assertEqual(hours.get("2026-12-01 10:00"), 5)
        self.assertEqual(hours.get("2026-12-01 11:00"), 2)
        error_hours = self.stats["error_hours"]
        self.assertEqual(error_hours.get("2026-12-01 10:00"), 2)
        self.assertEqual(error_hours.get("2026-12-01 11:00"), 1)

    def test_report_renders(self):
        text = logs.report(self.stats, "test.log")
        self.assertIn("test.log", text)
        self.assertIn("CRITICAL", text)


if __name__ == "__main__":
    unittest.main()
