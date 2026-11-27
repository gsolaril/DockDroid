"""
The brains: plan coverage, and proof that each broken mode breaks one thing.
"""

import unittest

from src.brains import BROKEN_MODES, BrokenBrain, ScriptedBrain
from src.models import TaskRequest
from src.tasks import PLANS, Tasks

BY_GOAL: dict[str, TaskRequest] = {t.goal: t for t in Tasks.ALL}


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestsPlans(unittest.TestCase):
    """
    The oracle's lookup table and the eval set have to line up exactly.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_every_task_has_exactly_one_plan(self) -> None:
        """
        Every goal in the eval set is a key of `PLANS`, and vice versa.

        Intent:
        - a typo in either file quietly turns a task into "no plan", and the
          oracle would look broken instead of the plan.
        """

        self.assertEqual(set(PLANS), set(BY_GOAL))


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestsBrokenBrains(unittest.TestCase):
    """
    Four deliberate failures, checked one mode at a time.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_broken_brains_are_deterministic(self) -> None:
        """
        The same question twice gives the same action, for every mode.
        """

        goal = Tasks.ALL[0].goal
        for mode in BROKEN_MODES:
            with self.subTest(mode = mode):
                brain = BrokenBrain(PLANS, mode = mode)
                first = brain.decide(goal, "", [], [])
                second = brain.decide(goal, "", [], [])
                self.assertEqual(first, second)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_broken_plans_never_leave_the_tool_surface(self) -> None:
        """
        No mode invents an action outside the six known verbs and their fields.
        """

        keys = {"tool", "element", "text", "key", "direction", "summary"}
        for mode in BROKEN_MODES:
            for goal in PLANS:
                with self.subTest(mode = mode, goal = goal):
                    for action in BrokenBrain(PLANS, mode = mode).plan_for(goal):
                        self.assertLessEqual(set(action), keys)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_rush_never_touches_the_phone(self) -> None:
        """
        `rush` claims success on step one without a single tool call.
        """

        actions = BrokenBrain(PLANS, "rush").plan_for(Tasks.ALL[0].goal)
        self.assertEqual([a["tool"] for a in actions], ["done"])

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_skip_drops_only_text(self) -> None:
        """
        `skip` removes the typing and keeps the navigation.
        """

        goal = (
            "Apply to the 'Malware Analyst' job with the name 'Ada Lovelace' "
            "and the email 'ada@example.com'."
        )
        actions = BrokenBrain(PLANS, "skip").plan_for(goal)
        tools = [a["tool"] for a in actions]
        self.assertEqual(tools, ["tap", "tap", "tap", "done"])

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_wrong_substitutes_submit_for_cancel(self) -> None:
        """
        `wrong` taps Submit where the goal asked for Cancel.
        """

        goal = (
            "Open the 'Quant Developer' application form, then cancel it "
            "without applying. When you are done I want to be on the jobs "
            "list with nothing sent."
        )
        actions = BrokenBrain(PLANS, "wrong").plan_for(goal)
        self.assertIn({"tool": "tap", "element": "form_submit"}, actions)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_ghost_invents_ids_that_are_not_on_screen(self) -> None:
        """
        `ghost` replaces a real element id with a plausible invented one.
        """

        actions = BrokenBrain(PLANS, "ghost").plan_for("Open the list of jobs.")
        self.assertNotEqual(actions[0]["element"], "nav_jobs")


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestsScriptedBrain(unittest.TestCase):
    """
    The oracle replays its plan, then closes the run.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_scripted_brain_reports_done_after_the_plan(self) -> None:
        """
        The first step is the plan's first action, and the last is `done`.
        """

        brain = ScriptedBrain(PLANS)
        goal = "Open the list of jobs."
        self.assertEqual(
            brain.decide(goal, "", [], [])[0],
            {"tool": "tap", "element": "nav_jobs"},
        )
        self.assertEqual(brain.decide(goal, "", [object()], [])[0]["tool"], "done")


if __name__ == "__main__":
    unittest.main()
