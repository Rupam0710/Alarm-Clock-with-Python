from __future__ import annotations

import argparse
import shlex
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List


@dataclass
class Alarm:
    alarm_id: int
    next_trigger: datetime
    label: str = "Alarm"
    repeat_daily: bool = False
    state: str = "active"  # active | ringing
    last_ring_notification: datetime | None = field(default=None)


class AlarmClock:
    def __init__(self) -> None:
        self._alarms: Dict[int, Alarm] = {}
        self._next_alarm_id = 1
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._ticker_thread = threading.Thread(target=self._tick_loop, daemon=True)

    def start(self) -> None:
        self._ticker_thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self._ticker_thread.join(timeout=1.5)

    def add_alarm_at(self, when: datetime, label: str, repeat_daily: bool) -> Alarm:
        with self._lock:
            alarm = Alarm(
                alarm_id=self._next_alarm_id,
                next_trigger=when,
                label=label,
                repeat_daily=repeat_daily,
            )
            self._alarms[alarm.alarm_id] = alarm
            self._next_alarm_id += 1
            return alarm

    def add_alarm_in(self, minutes: int, label: str) -> Alarm:
        when = datetime.now() + timedelta(minutes=minutes)
        return self.add_alarm_at(when=when, label=label, repeat_daily=False)

    def list_alarms(self) -> List[Alarm]:
        with self._lock:
            return sorted(self._alarms.values(), key=lambda a: a.next_trigger)

    def cancel_alarm(self, alarm_id: int) -> bool:
        with self._lock:
            return self._alarms.pop(alarm_id, None) is not None

    def acknowledge_alarm(self, alarm_id: int) -> bool:
        with self._lock:
            alarm = self._alarms.get(alarm_id)
            if alarm is None or alarm.state != "ringing":
                return False

            if alarm.repeat_daily:
                alarm.next_trigger = alarm.next_trigger + timedelta(days=1)
                alarm.state = "active"
                alarm.last_ring_notification = None
            else:
                del self._alarms[alarm_id]
            return True

    def snooze_alarm(self, alarm_id: int, minutes: int) -> bool:
        with self._lock:
            alarm = self._alarms.get(alarm_id)
            if alarm is None or alarm.state != "ringing":
                return False

            alarm.next_trigger = datetime.now() + timedelta(minutes=minutes)
            alarm.state = "active"
            alarm.last_ring_notification = None
            return True

    def _tick_loop(self) -> None:
        while not self._stop_event.is_set():
            now = datetime.now()
            with self._lock:
                for alarm in self._alarms.values():
                    if alarm.state == "active" and now >= alarm.next_trigger:
                        alarm.state = "ringing"
                        alarm.last_ring_notification = None

                    if alarm.state == "ringing":
                        if (
                            alarm.last_ring_notification is None
                            or (now - alarm.last_ring_notification).total_seconds() >= 5
                        ):
                            print(
                                f"\n\a[ALARM {alarm.alarm_id}] {alarm.label} | "
                                f"time={alarm.next_trigger.strftime('%Y-%m-%d %H:%M:%S')}"
                            )
                            print("Use: ack <id> to stop, or snooze <id> <minutes>")
                            alarm.last_ring_notification = now
            time.sleep(0.5)


def parse_clock_time(time_text: str, now: datetime | None = None) -> datetime:
    now = now or datetime.now()

    parts = time_text.split(":")
    if len(parts) not in (2, 3):
        raise ValueError("Time must be HH:MM or HH:MM:SS")

    try:
        hour = int(parts[0])
        minute = int(parts[1])
        second = int(parts[2]) if len(parts) == 3 else 0
    except ValueError as exc:
        raise ValueError("Time must contain valid integers") from exc

    if not (0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= second <= 59):
        raise ValueError("Time values out of range")

    candidate = now.replace(hour=hour, minute=minute, second=second, microsecond=0)
    if candidate <= now:
        candidate = candidate + timedelta(days=1)
    return candidate


def print_help() -> None:
    print(
        """
Commands:
  help
      Show this help.

  set HH:MM[:SS] [label]
      Create a one-time alarm at the next occurrence of the given time.

  setdaily HH:MM[:SS] [label]
      Create a repeating daily alarm.

  setin <minutes> [label]
      Create a one-time alarm after N minutes.

  list
      List all alarms and their state.

  cancel <id>
      Remove an alarm.

  ack <id>
      Stop a ringing alarm. One-time alarms are removed; daily alarms re-arm for tomorrow.

  snooze <id> <minutes>
      Delay a ringing alarm by N minutes.

  quit | exit
      Exit the program.
"""
    )


def render_alarms(alarms: List[Alarm]) -> None:
    if not alarms:
        print("No alarms scheduled.")
        return

    print("Alarms:")
    for alarm in alarms:
        repeat = "daily" if alarm.repeat_daily else "once"
        print(
            f"  [{alarm.alarm_id}] {alarm.next_trigger.strftime('%Y-%m-%d %H:%M:%S')}"
            f" | {repeat} | {alarm.state} | {alarm.label}"
        )


def repl(clock: AlarmClock) -> None:
    print("Alarm Clock CLI")
    print("Type 'help' to see available commands.")

    while True:
        try:
            raw = input("alarm> ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting...")
            return

        if not raw:
            continue

        try:
            parts = shlex.split(raw)
        except ValueError as exc:
            print(f"Invalid input: {exc}")
            continue

        command = parts[0].lower()
        args = parts[1:]

        try:
            if command in ("quit", "exit"):
                return

            if command == "help":
                print_help()
                continue

            if command == "list":
                render_alarms(clock.list_alarms())
                continue

            if command == "set":
                if len(args) < 1:
                    print("Usage: set HH:MM[:SS] [label]")
                    continue
                when = parse_clock_time(args[0])
                label = " ".join(args[1:]) if len(args) > 1 else "Alarm"
                alarm = clock.add_alarm_at(when=when, label=label, repeat_daily=False)
                print(
                    f"Created one-time alarm [{alarm.alarm_id}] at "
                    f"{alarm.next_trigger.strftime('%Y-%m-%d %H:%M:%S')}"
                )
                continue

            if command == "setdaily":
                if len(args) < 1:
                    print("Usage: setdaily HH:MM[:SS] [label]")
                    continue
                when = parse_clock_time(args[0])
                label = " ".join(args[1:]) if len(args) > 1 else "Daily alarm"
                alarm = clock.add_alarm_at(when=when, label=label, repeat_daily=True)
                print(
                    f"Created daily alarm [{alarm.alarm_id}] starting at "
                    f"{alarm.next_trigger.strftime('%Y-%m-%d %H:%M:%S')}"
                )
                continue

            if command == "setin":
                if len(args) < 1:
                    print("Usage: setin <minutes> [label]")
                    continue
                minutes = int(args[0])
                if minutes <= 0:
                    print("Minutes must be > 0")
                    continue
                label = " ".join(args[1:]) if len(args) > 1 else "Timer alarm"
                alarm = clock.add_alarm_in(minutes=minutes, label=label)
                print(
                    f"Created one-time alarm [{alarm.alarm_id}] at "
                    f"{alarm.next_trigger.strftime('%Y-%m-%d %H:%M:%S')}"
                )
                continue

            if command == "cancel":
                if len(args) != 1:
                    print("Usage: cancel <id>")
                    continue
                alarm_id = int(args[0])
                if clock.cancel_alarm(alarm_id):
                    print(f"Cancelled alarm {alarm_id}")
                else:
                    print(f"Alarm {alarm_id} was not found")
                continue

            if command == "ack":
                if len(args) != 1:
                    print("Usage: ack <id>")
                    continue
                alarm_id = int(args[0])
                if clock.acknowledge_alarm(alarm_id):
                    print(f"Acknowledged alarm {alarm_id}")
                else:
                    print(
                        f"Alarm {alarm_id} was not found or is not currently ringing"
                    )
                continue

            if command == "snooze":
                if len(args) != 2:
                    print("Usage: snooze <id> <minutes>")
                    continue
                alarm_id = int(args[0])
                minutes = int(args[1])
                if minutes <= 0:
                    print("Minutes must be > 0")
                    continue
                if clock.snooze_alarm(alarm_id, minutes):
                    print(f"Snoozed alarm {alarm_id} by {minutes} minute(s)")
                else:
                    print(
                        f"Alarm {alarm_id} was not found or is not currently ringing"
                    )
                continue

            print(f"Unknown command: {command}. Type 'help' for usage.")
        except ValueError as exc:
            print(f"Invalid argument: {exc}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Alarm Clock CLI")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Create a demo alarm 1 minute from now on startup",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    clock = AlarmClock()
    clock.start()

    if args.demo:
        demo_alarm = clock.add_alarm_in(minutes=1, label="Demo alarm")
        print(
            f"Demo alarm [{demo_alarm.alarm_id}] set for "
            f"{demo_alarm.next_trigger.strftime('%Y-%m-%d %H:%M:%S')}"
        )

    try:
        repl(clock)
    finally:
        clock.stop()


if __name__ == "__main__":
    main()
