""" Tests for the task loop: stop rules, refusals, budget and the check."""

from __future__ import annotations

import asyncio
import unittest
from src.interfaces.base_ui import FakeUI
from src.models.external import BaseBrain, FakeScriptedBrain
from src.models.internal import Action, DONE, Skill, State, Step
from src.models.task import Task

V = FakeUI.View


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestTask(unittest.TestCase):
    """ Task properties, record and run, alone and with a brain."""

    def setUp(self):
        self.ui = FakeUI(user = "", password = "")
        self.tap = next(s for s in FakeUI.SKILLS if (s.name == "tap"))

    def make(self, prompt: str, check, retries: int = 5) -> Task:
        return Task(alias = "t", brain = "scripted", inter = "ui",
            prompt = prompt, check = check, retries = retries)

    def do_run(self, task: Task, plans: dict):
        brain = FakeScriptedBrain(plans)
        asyncio.run(task.run(brain, self.ui))
        return task

    def test_fields_and_properties(self):
        """ A task gets an id and a timestamp; counters start at zero."""
        task = self.make("goal", lambda ui: True)
        self.assertTrue(len(task.id) > 0)
        self.assertEqual((task.calls, task.errors), (0, 0))
        self.assertEqual((task.tokens_ctx, task.tokens_act, task.delay), (0, 0, 0))
        self.assertIsNone(task.success)

    def test_record_and_report(self):
        """ `record` appends the step; `report` does not block it yet."""
        task = self.make("goal", lambda ui: True)
        action = Action(skill = self.tap, args = {"id": "nav_jobs"})
        action.tokens_in, action.tokens_out = 3, 4
        response = self.ui.Response(True, V.HOME, V.HOME, "nav_jobs")
        step = Step(1, None, action, response, {"decide": 2})
        task.record(step)
        task.record(Step(2, None, action, response, {"decide": 1}))
        self.assertEqual(len(task.history), 2)
        self.assertEqual(task.calls, 2)
        self.assertEqual(task.errors, 0)
        self.assertEqual(task.tokens_ctx, 6)
        self.assertEqual(task.tokens_act, 8)
        self.assertEqual(task.delay, 3)

    def test_run_success(self):
        """ A plan that reaches the goal and says `done` passes the check."""
        plan = [Action(skill = self.tap, args = {"id": "nav_jobs"})]
        task = self.make("open jobs", lambda ui: ui.view == V.JOBS)
        self.do_run(task, {"open jobs": plan})
        self.assertTrue(task.success)
        self.assertEqual(len(task.history), 2)
        self.assertEqual(task.summary, "plan exhausted")
        self.assertIsNotNone(task.tf)
        self.assertTrue(task.duration > 0)
        self.assertEqual(task.errors, 0)
        self.assertEqual(task.calls, 2)
        self.assertTrue(task.history[0].delays != {})

    def test_check_is_the_verdict(self):
        """ The brain may claim `done`; the check still decides success."""
        task = self.make("impossible", lambda ui: ui.view == V.PROFILE)
        self.do_run(task, {"impossible": []})
        self.assertFalse(task.success)
        self.assertEqual(len(task.history), 1)
        self.assertEqual(task.history[-1].action.skill, DONE)

    def test_refusal_costs_one_step(self):
        """ A refused action is one step with an error, then the plan goes on."""
        plan = [
            Action(skill = self.tap, args = {"id": "nope"}),
            Action(skill = self.tap, args = {"id": "nav_jobs"}),
        ]
        task = self.make("open jobs", lambda ui: ui.view == V.JOBS)
        self.do_run(task, {"open jobs": plan})
        self.assertTrue(task.success)
        self.assertEqual(len(task.history), 3)
        self.assertEqual(task.errors, 1)
        self.assertFalse(task.history[0].response.success)
        self.assertTrue(task.history[1].response.success)

    def test_budget_stop(self):
        """ A brain that never stops is cut off at the step budget."""
        nav = Action(skill = self.tap, args = {"id": "nav_jobs"})
        back = Action(skill = self.tap, args = {"id": "back"})
        plan = [nav, back, nav, back, nav, back]
        task = self.make("loop", lambda ui: ui.view == V.PROFILE, retries = 3)
        self.do_run(task, {"loop": plan})
        self.assertEqual(len(task.history), 3)
        self.assertFalse(task.success)

    def test_run_resets_first(self):
        """ A run always starts from a fresh interface state."""
        self.ui.view = V.PROFILE
        self.ui.stack = [V.HOME]
        task = self.make("go home", lambda ui: ui.view == V.HOME)
        self.do_run(task, {"go home": []})
        self.assertTrue(task.success)
        self.assertEqual((self.ui.view, self.ui.stack), (V.HOME, []))

    def test_unknown_goal_still_stops(self):
        """ With no plan, the scripted brain says `done` at once."""
        task = self.make("no plan", lambda ui: ui.view == V.HOME)
        self.do_run(task, {})
        self.assertTrue(task.success)
        self.assertEqual(len(task.history), 1)


if (__name__ == "__main__"):
    unittest.main()
