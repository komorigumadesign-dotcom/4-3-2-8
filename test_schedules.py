import unittest
from unittest import mock

import register_tasks as rt
import run_schedule as rs

OK = {"name": "daily", "time": "09:00", "days": "daily", "message": "hi"}


class ValidateTest(unittest.TestCase):
    def test_valid(self):
        rt.validate([OK, {**OK, "name": "wk", "days": ["MON", "FRI"]}])

    def test_invalid(self):
        bad = [
            [],
            [{**OK, "time": "9:00"}],
            [{**OK, "time": "24:00"}],
            [{**OK, "days": "weekly"}],
            [{**OK, "days": ["MON", "XXX"]}],
            [{**OK, "days": []}],
            [{**OK, "name": "has space"}],
            [{**OK, "message": "  "}],
            [OK, OK],
        ]
        for case in bad:
            with self.subTest(case=case), self.assertRaises(ValueError):
                rt.validate(case)


class BuildScriptTest(unittest.TestCase):
    def test_daily_and_weekly(self):
        s = rt.build_script(
            [OK, {**OK, "name": "wk", "time": "18:30", "days": ["MON", "FRI"]}], "C:\\py.exe", "C:\\w"
        )
        self.assertIn("New-ScheduledTaskTrigger -Daily -At '09:00'", s)
        self.assertIn("-Weekly -DaysOfWeek Monday,Friday -At '18:30'", s)
        self.assertIn("'DiscordNotify-daily'", s)
        self.assertIn("'run_schedule.py wk'", s)

    def test_quotes_are_escaped(self):
        s = rt.build_script([OK], "C:\\o'brien\\py.exe", "C:\\w")
        self.assertIn("$py = 'C:\\o''brien\\py.exe'", s)

    def test_message_not_embedded_in_task(self):
        s = rt.build_script([{**OK, "message": "SECRET-TEXT"}], "py", "w")
        self.assertNotIn("SECRET-TEXT", s)


class RunScheduleTest(unittest.TestCase):
    @mock.patch.dict("os.environ", {"DISCORD_WEBHOOK_URL": "https://x/y"}, clear=True)
    @mock.patch("run_schedule.load_dotenv")
    @mock.patch("run_schedule.send_notification.send_message")
    def test_sends_message_from_schedules(self, send, _):
        with mock.patch.object(rs, "SCHEDULES", [OK]):
            self.assertEqual(rs.main(["daily"]), 0)
        send.assert_called_once_with("https://x/y", "hi")

    @mock.patch("run_schedule.send_notification.send_message")
    def test_unknown_name_or_bad_args(self, send):
        with mock.patch.object(rs, "SCHEDULES", [OK]):
            self.assertEqual(rs.main(["nope"]), 1)
            self.assertEqual(rs.main([]), 1)
        send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
