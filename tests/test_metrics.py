"""
Delay profiling: does every operation leave one microsecond figure behind?

The risk here is silent. A stopwatch that never records looks exactly like a
run with nothing to report, and a report with no timings still prints.
"""

import shutil
import tempfile
import time
import unittest
from pathlib import Path

from src.brains import ScriptedBrain
from src.harness import Scorer
from src.tasks import PLANS, Tasks
from src.utils import Metrics


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class MetricsCase(unittest.TestCase):
    """
    Every test here profiles into its own throwaway database.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def setUp(self) -> None:
        """
        Point the profiler at a temporary folder, then put it back.
        """

        saved = (Metrics.FOLDER, Metrics.ENABLED)
        Metrics.close()
        Metrics.FOLDER = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, Metrics.FOLDER, True)
        self.addCleanup(Metrics.close)
        self.addCleanup(setattr, Metrics, "FOLDER", saved[0])
        self.addCleanup(setattr, Metrics, "ENABLED", saved[1])


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestsTheStopwatch(MetricsCase):
    """
    A span measures microseconds, stores one row, and can be switched off.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_a_span_stores_its_duration_in_microseconds(self) -> None:
        """
        A two-millisecond sleep lands as one row of at least 2000 us.
        """

        with Metrics.span("perform", task_id = "t", step = 1, run_id = "r"):
            time.sleep(0.002)

        rows = Metrics.rows("r")
        self.assertEqual([row[:3] for row in rows], [("t", 1, "perform")])
        self.assertGreaterEqual(rows[0][3], 2000)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_the_bucket_receives_the_same_measurement(self) -> None:
        """
        A span that adds to a dict adds exactly what it stored.
        """

        micros: dict[str, int] = {}
        with Metrics.span("decide", run_id = "r", bucket = micros):
            time.sleep(0.001)

        self.assertEqual(set(micros), {"decide"})
        self.assertEqual(micros["decide"], Metrics.rows("r")[0][3])

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_switching_profiling_off_writes_no_file(self) -> None:
        """
        With `ENABLED` false the span still runs and nothing reaches disk.
        """

        Metrics.ENABLED = False
        with Metrics.span("decide", task_id = "t", run_id = "r"):
            time.sleep(0.001)

        self.assertFalse((Metrics.FOLDER / Metrics.FILE).exists())
        self.assertEqual(Metrics.rows(), [])


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestsARunIsProfiled(MetricsCase):
    """
            One scored run records every operation, on the step and in the table.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_a_scored_run_records_every_operation(self) -> None:
        """
        `reset`, `observe`, `render`, `decide` and `perform` all appear.
        """

        Scorer.run_task(Tasks.by_id("open_jobs"), lambda: ScriptedBrain(PLANS))

        operations = {row[2] for row in Metrics.rows()}
        self.assertEqual(
            operations, {"reset", "observe", "render", "decide", "perform"}
        )

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_each_step_carries_its_own_breakdown(self) -> None:
        """
        `TaskResult.micros` is the sum of what its steps measured.
        """

        result = Scorer.run_task(
            Tasks.by_id("apply_job"), lambda: ScriptedBrain(PLANS)
        )
        task_result = result.result
        self.assertTrue(all(step.micros for step in task_result.steps))
        self.assertEqual(
            task_result.micros["decide"],
            sum(step.micros.get("decide", 0) for step in task_result.steps),
        )
        self.assertGreater(task_result.duration_us, 0)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_the_rows_of_one_run_share_its_run_id(self) -> None:
        """
        Querying by `run_id` returns that run and nothing else.
        """

        result = Scorer.run_task(
            Tasks.by_id("open_jobs"), lambda: ScriptedBrain(PLANS)
        )
        rows = Metrics.rows(result.result.run_id)
        self.assertGreater(len(rows), 0)
        self.assertEqual({row[0] for row in rows}, {"open_jobs"})


if __name__ == "__main__":
    unittest.main()
