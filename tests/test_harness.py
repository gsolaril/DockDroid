""" Tests for the harness outer loop and the full stack together."""

from __future__ import annotations

import asyncio
import unittest
from src.interfaces.base_ui import FakeUI
from src.models.external import FakeScriptedBrain
from src.models.harness import BaseHarness
from src.models.internal import Action
from src.models.task import Task

V = FakeUI.View


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestHarness(unittest.TestCase):
    """ The harness alone, then harness, task, brain and UI together."""

    def setUp(self):
        self.ui = FakeUI(user = "", password = "")
        self.tap = next(s for s in FakeUI.SKILLS if (s.name == "tap"))
        self.plan = [
            Action(skill = self.tap, args = {"id": "nav_jobs"}),
            Action(skill = self.tap, args = {"id": "back"}),
        ]
        self.brain = FakeScriptedBrain({"go": self.plan})
        self.harness = BaseHarness(inters = {"ui": self.ui},
            brains = {"scripted": self.brain})

    def task(self, prompt: str, check, retries: int = 4) -> Task:
        return Task(alias = prompt, brain = "scripted", inter = "ui",
            prompt = prompt, check = check, retries = retries)

    def do_run(self, tasks: list[Task]) -> list[Task]:
        async def stream():
            for task in tasks:
                yield task
        return asyncio.run(self.harness.run(stream()))

    def test_post_init_and_pipeline(self):
        """ The harness tracks its timestamp and resolves its pipeline."""
        self.assertIsNotNone(self.harness.ts)
        self.assertEqual(list(self.harness.tokens_ctx), ["scripted"])
        task = self.task("go", lambda ui: True)
        brain, inter = self.harness.get_pipeline(task)
        self.assertIs(brain, self.brain)
        self.assertIs(inter, self.ui)

    def test_run_returns_tasks_in_order(self):
        """ Tasks run one at a time and come back in arrival order."""
        first = self.task("go", lambda ui: ui.view == V.HOME)
        second = self.task("go", lambda ui: ui.view == V.HOME)
        done = self.do_run([first, second])
        self.assertEqual(done, [first, second])
        self.assertTrue(all(task.success for task in done))

    def test_shared_ui_stays_clean(self):
        """ Each task resets the shared UI, so a failure does not leak."""
        bad = self.task("go", lambda ui: ui.view == V.PROFILE)
        good = self.task("go", lambda ui: ui.view == V.HOME)
        done = self.do_run([bad, good])
        self.assertFalse(done[0].success)
        self.assertTrue(done[1].success)
        self.assertEqual(self.ui.view, V.HOME)
        self.assertEqual(len(done[0].history), 3)

    def test_budget_task_does_not_block_next(self):
        """ A task cut off at its budget still lets the next task run."""
        nav = Action(skill = self.tap, args = {"id": "nav_jobs"})
        brain = FakeScriptedBrain({"loop": [nav, nav]})
        harness = BaseHarness(inters = {"ui": self.ui}, brains = {"scripted": brain})
        stuck = Task(alias = "stuck", brain = "scripted", inter = "ui",
            prompt = "loop", check = lambda ui: ui.view == V.PROFILE, retries = 2)
        ok = Task(alias = "ok", brain = "scripted", inter = "ui",
            prompt = "go", check = lambda ui: ui.view == V.HOME, retries = 4)
        async def stream():
            yield stuck
            yield ok
        done = asyncio.run(harness.run(stream()))
        self.assertEqual(len(stuck.history), 2)
        self.assertFalse(stuck.success)
        self.assertTrue(ok.success)


if (__name__ == "__main__"):
    unittest.main()
