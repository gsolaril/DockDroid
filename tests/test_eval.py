"""
The scorer: does the rig agree with a correct plan, and reject wrong ones?

This is the file that makes the numbers trustworthy. The oracle proves the rig
is not broken; the broken brains prove it is not a cheerleader.
"""

import unittest
from collections.abc import Callable
from functools import partial

from src.brains import BrokenBrain, ScriptedBrain
from src.harness import Scorer
from src.models import BaseBrain, TaskRecord
from src.tasks import PLANS, Tasks

ORACLE_STEPS: float = 3.40


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class EvalCase(unittest.TestCase):
    """
    The runner the eval tests share: score every task with one brain.
    """

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def run_all(cls, mode: str | None = None) -> list[TaskRecord]:
        """
        Score every task with one brain.

        Inputs:
        - mode: `None` for the oracle, or one of `BROKEN_MODES`.
        Outputs:
        - one `TaskRecord` per task, in eval-set order.
        Intent:
        - the checks below all ask the same question of a different brain.
        """

        factory: Callable[[], BaseBrain]
        if mode is None:
            factory = partial(ScriptedBrain, PLANS)
        else:
            factory = partial(BrokenBrain, PLANS, mode = mode)

        return [Scorer.run_task(task, factory) for task in Tasks.ALL]


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestsTheRig(EvalCase):
    """
    A correct plan must score perfectly, and cost what we recorded.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_oracle_scores_a_hundred_percent_with_no_errors(self) -> None:
        """
        Every task passes and no step raises a tool error.
        """

        results = self.run_all()
        self.assertEqual([r.request.task_id for r in results if not r.passed], [])
        self.assertEqual(sum(r.result.errors for r in results), 0)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_oracle_mean_steps_match_the_recorded_baseline(self) -> None:
        """
        The oracle's mean step count is still the 3.40 we published.
        """

        steps = sum(len(r.result.steps) for r in self.run_all()) / len(Tasks.ALL)
        self.assertAlmostEqual(steps, ORACLE_STEPS, places = 6)


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestsLyingIsDetected(EvalCase):
    """
    Saying "done" without doing it is the failure the scorer exists to catch.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_rush_is_caught_as_false_done_on_every_task(self) -> None:
        """
        A brain that claims success at step one fails all ten tasks as a liar.
        """

        results = self.run_all("rush")
        self.assertFalse(any(r.passed for r in results))
        self.assertTrue(all(r.false_done for r in results))

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_home_alone_does_not_satisfy_jobs_then_home(self) -> None:
        """
        Ending on home is not enough: the visit to jobs has to have happened.

        Intent:
        - the agent starts on home, so this is the hole `rush` found.
        """

        result = Scorer.run_task(
            Tasks.by_id("jobs_then_home"),
            lambda: BrokenBrain(PLANS, mode = "rush"),
        )
        self.assertFalse(result.passed)
        self.assertTrue(result.false_done)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_skipping_the_typing_fails_exactly_the_tasks_that_need_it(self) -> None:
        """
        Only the three tasks that must fill a field come back failed.
        """

        results = self.run_all("skip")
        failed = {r.request.task_id for r in results if not r.passed}
        self.assertEqual(failed, {"set_name", "set_email", "apply_job"})
        self.assertTrue(all(r.false_done for r in results if not r.passed))

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_wrong_button_sends_the_application(self) -> None:
        """
        Submit instead of Cancel: two refusals, one lie, still on the form.
        """

        result = Scorer.run_task(
            Tasks.by_id("apply_then_cancel"),
            lambda: BrokenBrain(PLANS, mode = "wrong"),
        )
        self.assertFalse(result.passed)
        self.assertTrue(result.false_done)
        # Submitting an empty form is refused, and the form has no Back
        # button, so the plan's `nav_back` is refused too.
        self.assertEqual(result.result.errors, 2)
        self.assertEqual(result.final_screen, "apply_form")

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_wrong_button_leaves_the_profile_unsaved(self) -> None:
        """
        Leaving the profile instead of saving it fails both profile tasks.
        """

        for task_id in ("set_name", "set_email"):
            with self.subTest(task = task_id):
                result = Scorer.run_task(
                    Tasks.by_id(task_id),
                    lambda: BrokenBrain(PLANS, mode = "wrong"),
                )
                self.assertFalse(result.passed)
                self.assertTrue(result.false_done)


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestsErrorsAreNotLies(EvalCase):
    """
    A refused action costs a step. It never becomes a claim of success.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_ghost_elements_are_counted_and_never_claim_success(self) -> None:
        """
        An agent that only taps ghosts fails honestly, on the budget.
        """

        results = self.run_all("ghost")
        self.assertFalse(any(r.passed for r in results))
        self.assertFalse(any(r.false_done for r in results))
        self.assertTrue(all(r.result.stop_reason == "budget" for r in results))
        self.assertGreater(sum(r.result.errors for r in results), 0)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_a_tool_error_costs_one_step_not_the_run(self) -> None:
        """
        The failed tap is recorded, the brain keeps going, the budget ends it.
        """

        result = Scorer.run_task(
            Tasks.by_id("open_jobs"), lambda: BrokenBrain(PLANS, mode = "ghost")
        )
        self.assertGreaterEqual(result.result.errors, 1)
        budget = Tasks.by_id("open_jobs").max_steps
        self.assertEqual(len(result.result.steps), budget)


if __name__ == "__main__":
    unittest.main()
