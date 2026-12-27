""" Tests for the fake UI: elements, rendering and performed skills."""

from __future__ import annotations

import asyncio
import json
import unittest
from src.interfaces.base_ui import BaseUI, FakeUI
from src.models.internal import Action, DONE, RESET, Skill

V = FakeUI.View


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestUI(unittest.TestCase):
    """ Each interface method, then navigation together."""

    def setUp(self):
        self.ui = FakeUI(user = "ada@example.com", password = "x")

    def skill(self, name: str) -> Skill:
        return next(s for s in FakeUI.SKILLS if (s.name == name))

    def do_run(self, action: Action):
        return asyncio.run(self.ui.perform(action))

    def test_elements(self):
        """ Elements carry id, role and plain content; containers nest."""
        field = BaseUI.Field("p_email", "Update email", "ada@example.com")
        self.assertEqual(field.role, "field")
        self.assertEqual(field.__dict__["content"],
            {"label": "Update email", "value": "ada@example.com"})
        box = BaseUI.Container("box", [BaseUI.Label("t", "Title")])
        content = box.__dict__["content"]
        self.assertEqual(content[0]["id"], "t")
        self.assertTrue(len(BaseUI.rid(6)) == 6)

    def test_observe_all_views(self):
        """ Every view renders to a valid JSON state with a render delay."""
        ui = self.ui
        for view in list(V):
            ui.view = view
            ui.last_job = "1"
            state = asyncio.run(ui.observe())
            payload = json.loads(state.prompt)
            self.assertEqual(payload["view"], view.name.lower())
            self.assertIn("render", state.delays)
        self.assertTrue(len(ui.render[0]) > 0)

    def test_navigate_and_apply(self):
        """ Tap, type and apply work across views, including nested buttons."""
        ui = self.ui
        r = self.do_run(Action(skill = self.skill("tap"), args = {"id": "nav_jobs"}))
        self.assertTrue(r.success)
        self.assertEqual(ui.view, V.JOBS)
        r = self.do_run(Action(skill = self.skill("tap"), args = {"id": "job_2_open"}))
        self.assertTrue(r.success)
        self.assertEqual((ui.view, ui.last_job), (V.APPLY, "2"))
        r = self.do_run(Action(skill = self.skill("type"),
            args = {"id": "form_cv", "text": " Ada Lovelace "}))
        self.assertTrue(r.success)
        self.assertEqual(ui.last_cv, "Ada Lovelace")
        r = self.do_run(Action(skill = self.skill("tap"), args = {"id": "job_apply"}))
        self.assertTrue(r.success)
        self.assertEqual(ui.view, V.APPLIED)
        self.assertIn("2", ui.applied)
        self.assertTrue(len(ui.visits) == 4)

    def test_profile_and_back(self):
        """ Typing the email saves it; the back button returns to home."""
        ui = self.ui
        self.do_run(Action(skill = self.skill("tap"), args = {"id": "nav_profile"}))
        r = self.do_run(Action(skill = self.skill("type"),
            args = {"id": "p_email", "text": "new@example.com"}))
        self.assertTrue(r.success)
        self.assertEqual(ui.user, "new@example.com")
        r = self.do_run(Action(skill = self.skill("tap"), args = {"id": "back"}))
        self.assertTrue(r.success)
        self.assertEqual(ui.view, V.HOME)

    def test_press_keys(self):
        """ Both OS keys work: `back` steps back, `home` clears the stack."""
        ui = self.ui
        self.do_run(Action(skill = self.skill("tap"), args = {"id": "nav_jobs"}))
        r = self.do_run(Action(skill = self.skill("press"), args = {"key": "back"}))
        self.assertTrue(r.success)
        self.assertEqual(ui.view, V.HOME)
        self.do_run(Action(skill = self.skill("tap"), args = {"id": "nav_jobs"}))
        r = self.do_run(Action(skill = self.skill("press"), args = {"key": "home"}))
        self.assertTrue(r.success)
        self.assertEqual((ui.view, ui.stack), (V.HOME, []))
        r = self.do_run(Action(skill = self.skill("press"), args = {"key": "back"}))
        self.assertFalse(r.success)

    def test_refusals(self):
        """ Bad requests are refused, not raised, and leave the view alone."""
        ui = self.ui
        none = self.do_run(Action(skill = None, args = {}))
        self.assertFalse(none.success)
        unknown = self.do_run(Action(skill = Skill(name = "fly", description = "x"), args = {}))
        self.assertFalse(unknown.success)
        missing = self.do_run(Action(skill = self.skill("tap"), args = {"id": "nope"}))
        self.assertFalse(missing.success)
        wrong = self.do_run(Action(skill = self.skill("tap"), args = {"id": "home_title"}))
        self.assertFalse(wrong.success)
        empty = self.do_run(Action(skill = self.skill("type"),
            args = {"id": "p_email", "text": "   "}))
        self.assertFalse(empty.success)
        self.assertEqual(ui.view, V.HOME)

    def test_apply_without_cv_refused(self):
        """ Tapping apply before typing a CV is refused."""
        ui = self.ui
        self.do_run(Action(skill = self.skill("tap"), args = {"id": "nav_jobs"}))
        self.do_run(Action(skill = self.skill("tap"), args = {"id": "job_1_open"}))
        r = self.do_run(Action(skill = self.skill("tap"), args = {"id": "job_apply"}))
        self.assertFalse(r.success)
        self.assertEqual(ui.view, V.APPLY)

    def test_done_and_reset_skills(self):
        """ `done` is accepted as a no-op; `reset` puts the app at home."""
        ui = self.ui
        self.do_run(Action(skill = self.skill("tap"), args = {"id": "nav_jobs"}))
        done = self.do_run(Action(skill = DONE, args = {"summary": "x"}))
        self.assertTrue(done.success)
        self.assertEqual(ui.view, V.JOBS)
        reset = self.do_run(Action(skill = RESET, args = {}))
        self.assertTrue(reset.success)
        self.assertEqual((ui.view, ui.stack), (V.HOME, []))

    def test_response_prompt(self):
        """ A fake response renders to JSON with both view names."""
        r = self.do_run(Action(skill = self.skill("tap"), args = {"id": "nav_jobs"}))
        payload = json.loads(r.prompt)
        self.assertEqual((payload["source"], payload["target"]), ("home", "jobs"))
        self.assertTrue(payload["success"])


if (__name__ == "__main__"):
    unittest.main()
