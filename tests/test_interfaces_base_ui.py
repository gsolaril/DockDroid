#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
# This is: "`tests/test_interfaces_base_ui.py`"
from __future__ import annotations

import json
from unittest import IsolatedAsyncioTestCase, TestCase, main

from src.interfaces.base_ui import BaseUI, FakeUI
from src.models.external import BaseInterface
from src.models.internal import Action, DONE, Skill
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def _skill(name: str) -> Skill:
    """Look up a FakeUI Skill by name."""
    for skill in FakeUI.SKILLS:
        if skill.name == name: return skill
    raise KeyError(f"Skill \"{name}\" not found in FakeUI.SKILLS.")
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestBaseUI(TestCase):
    """Tests for BaseUI elements, recursive serialization, and error hierarchy."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_error_hierarchy(self) -> None:
        self.assertTrue(issubclass(BaseInterface.UnknownSkill, BaseInterface.Error))
        self.assertTrue(issubclass(BaseInterface.InvalidArguments, BaseInterface.Error))
        self.assertTrue(issubclass(BaseUI.ElementNotFound, BaseInterface.Error))
        self.assertTrue(issubclass(FakeUI.InvalidRole, BaseUI.Error))
        self.assertTrue(issubclass(FakeUI.InvalidRole, BaseInterface.Error))
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_elements_and_as_dict(self) -> None:
        lbl = BaseUI.Label("t1", "Title")
        btn = BaseUI.Button("b1", "Open")
        fld = BaseUI.Field("f1", "Email", "a@b.com")
        box = BaseUI.Container("c1", [lbl, btn])

        self.assertEqual(lbl.as_dict, {"id": "t1", "role": "label", "content": "Title"})
        self.assertEqual(btn.as_dict, {"id": "b1", "role": "button", "content": "Open"})
        self.assertEqual(fld.as_dict, {"id": "f1", "role": "field", "content": "Email: a@b.com"})
        self.assertEqual(box.as_dict, {
            "id": "c1",
            "role": "container",
            "content": [lbl.as_dict, btn.as_dict],
        })
        self.assertEqual(set(BaseUI.KEYS.keys()), {"back", "home"})
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestFakeUI(IsolatedAsyncioTestCase):
    """Tests for FakeUI state-machine navigation, rendering, and error handling."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def _make_ui(self) -> FakeUI:
        ui = FakeUI(id = "ui_1", user = "dev@dockdroid.io", password = "secret")
        await ui.reset()
        return ui
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_reset_and_observe_home(self) -> None:
        ui = await self._make_ui()
        state = await ui.observe()

        self.assertTrue(state.success)
        self.assertEqual(state.view, FakeUI.View.HOME)
        self.assertEqual(ui.stack, [])
        self.assertIsNone(ui.last_job)
        self.assertIsNone(ui.last_cv)
        self.assertIn("render", state.delays)

        parsed = json.loads(state.prompt)
        self.assertEqual(parsed["view"], "home")
        self.assertIn("nav_jobs", parsed["elements"])
        self.assertIn("nav_profile", parsed["elements"])
        self.assertNotIn("back", parsed["elements"])
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_home_back_and_home_keys_noop(self) -> None:
        ui = await self._make_ui()
        press = _skill("press")

        resp_back = await ui.perform(Action(skill = press, args = {"key": "back"}))
        self.assertTrue(resp_back.success)
        self.assertEqual(ui.view, FakeUI.View.HOME)
        self.assertEqual(ui.stack, [])

        resp_home = await ui.perform(Action(skill = press, args = {"key": "home"}))
        self.assertTrue(resp_home.success)
        self.assertEqual(ui.view, FakeUI.View.HOME)
        self.assertEqual(ui.stack, [])
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_full_job_application_happy_path(self) -> None:
        ui = await self._make_ui()
        tap, type_ = _skill("tap"), _skill("type")

        # HOME -> JOBS
        r1 = await ui.perform(Action(skill = tap, args = {"id": "nav_jobs"}))
        self.assertTrue(r1.success)
        self.assertEqual(ui.view, FakeUI.View.JOBS)
        self.assertEqual(ui.stack, [FakeUI.View.HOME])

        # JOBS -> APPLY (nested inside Container)
        r2 = await ui.perform(Action(skill = tap, args = {"id": "job_QD1024_open"}))
        self.assertTrue(r2.success)
        self.assertEqual(ui.view, FakeUI.View.APPLY)
        self.assertEqual(ui.last_job, "QD1024")
        self.assertEqual(ui.stack, [FakeUI.View.HOME, FakeUI.View.JOBS])

        # Applying without CV fails and stays on APPLY
        r_no_cv = await ui.perform(Action(skill = tap, args = {"id": "job_apply"}))
        self.assertFalse(r_no_cv.success)
        self.assertIsInstance(r_no_cv.error, BaseInterface.InvalidArguments)
        self.assertEqual(ui.view, FakeUI.View.APPLY)

        # Type CV
        r_cv = await ui.perform(Action(skill = type_, args = {"id": "form_cv", "text": "# My CV"}))
        self.assertTrue(r_cv.success)
        self.assertEqual(ui.last_cv, "# My CV")

        # APPLY -> APPLIED (does not push APPLY, clears last_job and last_cv)
        r3 = await ui.perform(Action(skill = tap, args = {"id": "job_apply"}))
        self.assertTrue(r3.success)
        self.assertEqual(ui.view, FakeUI.View.APPLIED)
        self.assertIn("QD1024", ui.applied)
        self.assertIsNone(ui.last_job)
        self.assertIsNone(ui.last_cv)
        self.assertEqual(ui.stack, [FakeUI.View.HOME, FakeUI.View.JOBS])

        # APPLIED -> back returns cleanly to JOBS (no KeyError crash)
        r4 = await ui.perform(Action(skill = tap, args = {"id": "back"}))
        self.assertTrue(r4.success)
        self.assertEqual(ui.view, FakeUI.View.JOBS)
        self.assertEqual(ui.stack, [FakeUI.View.HOME])
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_last_cv_reset_on_leaving_apply(self) -> None:
        ui = await self._make_ui()
        tap, type_, press = _skill("tap"), _skill("type"), _skill("press")

        # Enter APPLY, type CV, leave via back tap
        await ui.perform(Action(skill = tap, args = {"id": "nav_jobs"}))
        await ui.perform(Action(skill = tap, args = {"id": "job_MA2011_open"}))
        await ui.perform(Action(skill = type_, args = {"id": "form_cv", "text": "CV A"}))
        self.assertEqual(ui.last_cv, "CV A")

        await ui.perform(Action(skill = tap, args = {"id": "back"}))
        self.assertEqual(ui.view, FakeUI.View.JOBS)
        self.assertIsNone(ui.last_cv)

        # Enter APPLY again, type CV, leave via press("back")
        await ui.perform(Action(skill = tap, args = {"id": "job_BE8765_open"}))
        await ui.perform(Action(skill = type_, args = {"id": "form_cv", "text": "CV B"}))
        await ui.perform(Action(skill = press, args = {"key": "back"}))
        self.assertEqual(ui.view, FakeUI.View.JOBS)
        self.assertIsNone(ui.last_cv)

        # Enter APPLY again, type CV, leave via press("home")
        await ui.perform(Action(skill = tap, args = {"id": "job_DE1596_open"}))
        await ui.perform(Action(skill = type_, args = {"id": "form_cv", "text": "CV C"}))
        await ui.perform(Action(skill = press, args = {"key": "home"}))
        self.assertEqual(ui.view, FakeUI.View.HOME)
        self.assertEqual(ui.stack, [])
        self.assertIsNone(ui.last_job)
        self.assertIsNone(ui.last_cv)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_profile_update_email(self) -> None:
        ui = await self._make_ui()
        tap, type_ = _skill("tap"), _skill("type")

        await ui.perform(Action(skill = tap, args = {"id": "nav_profile"}))
        self.assertEqual(ui.view, FakeUI.View.PROFILE)

        r_bad = await ui.perform(Action(skill = type_, args = {"id": "p_email", "text": "   "}))
        self.assertFalse(r_bad.success)
        self.assertIsInstance(r_bad.error, BaseInterface.InvalidArguments)
        self.assertEqual(ui.user, "dev@dockdroid.io")

        r_ok = await ui.perform(Action(skill = type_, args = {"id": "p_email", "text": " new@dockdroid.io "}))
        self.assertTrue(r_ok.success)
        self.assertEqual(ui.user, "new@dockdroid.io")
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_perform_error_paths(self) -> None:
        ui = await self._make_ui()
        tap, type_ = _skill("tap"), _skill("type")

        # Unknown skill
        r_unknown = await ui.perform(Action(skill = DONE, args = {"summary": "x"}))
        self.assertFalse(r_unknown.success)
        self.assertIsInstance(r_unknown.error, BaseInterface.UnknownSkill)

        # Missing required argument
        r_missing = await ui.perform(Action(skill = tap, args = {}))
        self.assertFalse(r_missing.success)
        self.assertIsInstance(r_missing.error, BaseInterface.InvalidArguments)

        # Element not found
        r_not_found = await ui.perform(Action(skill = tap, args = {"id": "ghost_btn"}))
        self.assertFalse(r_not_found.success)
        self.assertIsInstance(r_not_found.error, BaseUI.ElementNotFound)

        # Invalid role (label tapped as button, button typed as field)
        r_bad_role = await ui.perform(Action(skill = tap, args = {"id": "home_title"}))
        self.assertFalse(r_bad_role.success)
        self.assertIsInstance(r_bad_role.error, FakeUI.InvalidRole)

        r_bad_type_role = await ui.perform(Action(skill = type_, args = {"id": "nav_jobs", "text": "hi"}))
        self.assertFalse(r_bad_type_role.success)
        self.assertIsInstance(r_bad_type_role.error, FakeUI.InvalidRole)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
if (__name__ == "__main__"): main()