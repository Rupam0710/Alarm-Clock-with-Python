# Alarm Clock CLI (Python)

A focused CLI-only alarm clock application built for a time-boxed engineering exercise.

## 1) Requirement Refinement (AI-assisted before coding)

Given the intentionally open-ended prompt, this is the scoped MVP I chose to maximize clarity and reliability in ~30 minutes.

### Must-have requirements (MVP)

- CLI-only experience (no GUI/web, no database)
- Create one-time alarms at a clock time (`HH:MM` or `HH:MM:SS`)
- Create recurring daily alarms
- List alarms
- Cancel alarms
- Ring alarms in the terminal with clear action prompts
- Stop ringing (`ack`) or defer ringing (`snooze`)
- Keep implementation readable and testable

### Explicit non-goals for this version

- Persistent storage across restarts
- Time zone management beyond local system time
- Advanced recurrence rules (weekly, weekdays, etc.)
- Desktop/mobile notifications

## 2) Design Decisions

### Architecture

- Single-process Python app with:
  - main REPL loop for command handling
  - background ticker thread that checks due alarms
- In-memory alarm store using a simple dictionary keyed by alarm id
- Small domain model (`Alarm` dataclass) with clear state transitions:
  - `active -> ringing`
  - `ringing -> active` (snooze/daily re-arm)
  - `ringing -> removed` (ack one-time)

### Trade-offs

- Chose in-memory storage for speed and simplicity under the time box.
- Chose thread + polling (0.5s) to keep logic straightforward and avoid external dependencies.
- Chose human-friendly command syntax over strict subcommand parser frameworks.

## 3) Implementation Plan (pre-coding)

1. Create alarm model and scheduler service.
2. Add time parsing and validation helpers.
3. Add CLI command loop (`set`, `setdaily`, `setin`, `list`, `cancel`, `ack`, `snooze`).
4. Add tests for critical logic (`parse_clock_time`, core alarm transitions).
5. Manual sanity test from terminal and document usage.

## 4) Commands

- `help`
- `set HH:MM[:SS] [label]`
- `setdaily HH:MM[:SS] [label]`
- `setin <minutes> [label]`
- `list`
- `cancel <id>`
- `ack <id>`
- `snooze <id> <minutes>`
- `quit` / `exit`

## 5) Run Instructions

### Prerequisites

- Python 3.10+

### Run app

```bash
python alarm_clock.py
```

### Optional demo mode

Creates one alarm that rings after 1 minute.

```bash
python alarm_clock.py --demo
```

### Run tests

```bash
python -m unittest discover -s tests -p "test_*.py"
```

## 6) Example Session

```text
alarm> setin 1 Tea break
Created one-time alarm [1] at 2026-06-24 10:31:00

alarm> list
Alarms:
  [1] 2026-06-24 10:31:00 | once | active | Tea break

[ALARM 1] Tea break | time=2026-06-24 10:31:00
Use: ack <id> to stop, or snooze <id> <minutes>

alarm> snooze 1 2
Snoozed alarm 1 by 2 minute(s)
```

## 7) Engineering Process Notes (for submission)

For the recording/narration, focus on:

- How you narrowed an ambiguous prompt into explicit MVP requirements.
- Why you chose thread-based scheduling and in-memory state.
- How you validated output quickly with tests + manual checks.
- What you would add next with more time:
  - persistence (JSON/SQLite)
  - richer recurrence
  - notification integrations
  - better terminal UX (live status line)
