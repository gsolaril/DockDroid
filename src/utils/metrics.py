"""Delay profiling: what every operation cost, in microseconds.

A step is slow for a reason, and "the agent feels slow" is not one. Every span
here records one measurement, three ways:

    Log.debug(...)   one line per operation, so a -v run reads like a stopwatch
    timing table     one row per operation, so two suites can be compared later
    Step.micros      one dict per step, so the transcript carries its own costs

The unit is the microsecond, because `perform()` on a fake phone and a tap on a
real one differ by orders of magnitude, and milliseconds would round that away.
Storage is SQLite at `db/telemetry.sqlite`: no server, no dependency, and a file
you can open with any SQLite client after the run.
"""

from __future__ import annotations

import sqlite3
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .base import Config
from .logger import Log


#▄▄▄▄▄▄▄▄▄▄▄▄▄
class Metrics:
    """
    The stopwatch: one measurement per operation, logged and stored.

    Inputs:
    - FOLDER / FILE: where the SQLite timeseries lives, from `Config`.
    - ENABLED: False keeps the log lines and stops the writes.
    Outputs:
    - `span()`: a context manager that times a block and records it.
    - `record()`: the same, for a duration measured elsewhere.
    - `rows()`: the stored measurements, oldest first.
    Intent:
    - a delay is measured where it happens, so nobody has to guess which
      layer made a run slow.
    """

    FOLDER: Path = Config().FOLDER_DB
    FILE: str = Config().DB_TELEMETRY
    ENABLED: bool = Config().PROFILE
    SCHEMA: str = """
        CREATE TABLE IF NOT EXISTS timing (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            run_id TEXT NOT NULL,
            task_id TEXT NOT NULL,
            step INTEGER NOT NULL,
            operation TEXT NOT NULL,
            micros INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS timing_operation_ts ON timing (operation, ts);
    """
    _connection: sqlite3.Connection | None = None

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def path(cls) -> Path:
        """
        Resolve the database file, creating its folder if needed.

        Outputs:
        - `db/telemetry.sqlite` inside the repository by default.
        Intent:
        - one place knows where the timeseries is, so a test can move it.
        """

        cls.FOLDER.mkdir(parents = True, exist_ok = True)
        return cls.FOLDER / cls.FILE

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def connect(cls) -> sqlite3.Connection:
        """
        Open the telemetry database once per process and keep it.

        Outputs:
        - the connection, with the `timing` table and its index ensured.
        Intent:
        - a connection per measurement would cost more than the measurement;
          one per process keeps that overhead off the numbers.
        """

        if (cls._connection is None):
            cls._connection = sqlite3.connect(cls.path())
            cls._connection.executescript(cls.SCHEMA)
            cls._connection.commit()

        return cls._connection

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def close(cls) -> None:
        """
        Close the connection and forget it.

        Outputs:
        - nothing; the next `record()` reopens the file.
        Intent:
        - a test that points the profiler elsewhere needs the handle released.
        """

        if (cls._connection is not None):
            cls._connection.close()
            cls._connection = None

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄
    def record(
        cls,
        name: str,
        micros: int,
        task_id: str = "",
        step: int = 0,
        run_id: str = "",
    ) -> None:
        """
        Log one measurement and append it to the timeseries.

        Inputs:
        - name: the operation timed, e.g. `decide` or `perform`.
        - micros: how long it took, in microseconds.
        - task_id: the task running, or empty outside an episode.
        - step: the step it belongs to, 0 for episode-level spans.
        - run_id: the episode identifier, so one run's rows can be grouped.
        Intent:
        - every measurement takes the same road: log first, table second.
        """

        Log.debug(
            f"[time] {name:<8} {micros:>7} us | {task_id or '-'} step {step}"
        )

        if not (cls.ENABLED):
            return

        stamp = datetime.now(timezone.utc).isoformat(timespec = "microseconds")
        with cls.connect() as conn:
            conn.execute(
                "INSERT INTO timing"
                " (ts, run_id, task_id, step, operation, micros)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (stamp, run_id, task_id, step, name, micros),
            )

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def rows(cls, run_id: str | None = None) -> list[tuple[str, int, str, int]]:
        """
        Read the timeseries back, oldest first.

        Inputs:
        - run_id: restrict to one episode, or None for every row ever stored.
        Outputs:
        - one tuple per row: task id, step, operation, microseconds.
        Intent:
        - a database nobody reads is a log with extra steps.
        """

        query = "SELECT task_id, step, operation, micros FROM timing"
        if (run_id is None):
            return cls.connect().execute(f"{query} ORDER BY id").fetchall()

        return cls.connect().execute(
            f"{query} WHERE run_id = ? ORDER BY id", (run_id,)
        ).fetchall()

    @classmethod
    @contextmanager
    #▄▄▄▄▄▄▄▄▄
    def span(
        cls,
        name: str,
        task_id: str = "",
        step: int = 0,
        run_id: str = "",
        bucket: dict[str, int] | None = None,
    ) -> Iterator[None]:
        """
        Time one block of work and record how long it took.

        Inputs:
        - name: the operation being timed.
        - task_id, step, run_id: the coordinates the row is filed under.
        - bucket: a dict to add the duration to as well, or None.
        Outputs:
        - nothing; the block runs unchanged and the timing is a side effect.
        Intent:
        - wrapping a call is the whole instrumentation, so no callee has to
          know it is being profiled.
        """

        started = time.perf_counter_ns()
        try:
            yield
        finally:
            micros = (time.perf_counter_ns() - started) // 1000
            if (bucket is not None):
                bucket[name] = bucket.get(name, 0) + micros
            cls.record(
                name, micros, task_id = task_id, step = step, run_id = run_id
            )


__all__ = ["Metrics"]
