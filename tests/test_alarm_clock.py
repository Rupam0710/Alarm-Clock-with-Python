import unittest
from datetime import datetime, timedelta

from alarm_clock import AlarmClock, parse_clock_time


class ParseClockTimeTests(unittest.TestCase):
    def test_parse_time_today_future(self) -> None:
        now = datetime(2026, 6, 24, 10, 0, 0)
        parsed = parse_clock_time("11:15", now=now)
        self.assertEqual(parsed, datetime(2026, 6, 24, 11, 15, 0))

    def test_parse_time_rolls_to_tomorrow_when_in_past(self) -> None:
        now = datetime(2026, 6, 24, 22, 0, 0)
        parsed = parse_clock_time("09:00", now=now)
        self.assertEqual(parsed, datetime(2026, 6, 25, 9, 0, 0))

    def test_parse_time_with_seconds(self) -> None:
        now = datetime(2026, 6, 24, 10, 0, 0)
        parsed = parse_clock_time("10:00:01", now=now)
        self.assertEqual(parsed, datetime(2026, 6, 24, 10, 0, 1))

    def test_parse_rejects_invalid_format(self) -> None:
        with self.assertRaises(ValueError):
            parse_clock_time("invalid")


class AlarmClockCoreTests(unittest.TestCase):
    def test_add_and_cancel_alarm(self) -> None:
        clock = AlarmClock()
        when = datetime.now() + timedelta(hours=1)
        alarm = clock.add_alarm_at(when=when, label="test", repeat_daily=False)
        self.assertEqual(alarm.alarm_id, 1)
        self.assertTrue(clock.cancel_alarm(alarm.alarm_id))

    def test_acknowledge_daily_alarm_rearms(self) -> None:
        clock = AlarmClock()
        when = datetime.now() + timedelta(minutes=1)
        alarm = clock.add_alarm_at(when=when, label="daily", repeat_daily=True)

        alarm.state = "ringing"
        original = alarm.next_trigger

        ok = clock.acknowledge_alarm(alarm.alarm_id)
        self.assertTrue(ok)

        alarms = clock.list_alarms()
        self.assertEqual(len(alarms), 1)
        self.assertEqual(alarms[0].state, "active")
        self.assertEqual(alarms[0].next_trigger, original + timedelta(days=1))


if __name__ == "__main__":
    unittest.main()
