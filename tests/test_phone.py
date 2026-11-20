"""
The phone is deterministic, so it gets ordinary unit tests.

Everything above it is only as trustworthy as this layer: if the fake phone
disagrees with reality, or with itself, every number above it is fiction.
"""

import unittest

from src.phone import FakePhone, ToolError


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def tap(phone, element):
    """
    Press one element on the current screen.

    Inputs:
    - phone: the fake phone under test.
    - element: the element id to press.
    Outputs:
    - the status string the phone returned, or a raised ToolError.
    Intent:
    - spell the tap action once, so the tests read like an operator's script.
    """
    return phone.perform({"tool": "tap", "element": element})


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def type_text(phone, element, text):
    """
    Type into one field on the current screen.

    Inputs:
    - phone: the fake phone under test.
    - element: the element id of the field.
    - text: what to put in it.
    Outputs:
    - the status string the phone returned, or a raised ToolError.
    Intent:
    - the action dict is noise; a test should read like a user step.
    """
    return phone.perform({"tool": "type_text", "element": element, "text": text})


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestsNavigation(unittest.TestCase):
    """
    Screens the operator can reach, and the trail left behind.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_navigation_opens_jobs(self):
        """
        Tapping Jobs lands on the jobs screen and records the visit.
        """
        phone = FakePhone()
        tap(phone, "nav_jobs")
        self.assertEqual(phone.screen, "jobs")
        self.assertEqual(phone.visits, ["home", "jobs"])

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_cancel_discards_the_draft_and_lands_on_job_detail(self):
        """
        Cancelling a form drops the draft and returns to the detail page.
        """
        phone = FakePhone()
        tap(phone, "nav_jobs")
        tap(phone, "job_1_apply")
        tap(phone, "form_cancel")
        self.assertEqual(phone.applications, [])
        self.assertEqual(phone.draft, {"name": "", "email": ""})
        self.assertEqual(phone.screen, "job_detail")

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_back_with_an_empty_stack_is_refused(self):
        """
        Back on the first screen is a refusal, not a silent no-op.
        """
        phone = FakePhone()
        with self.assertRaises(ToolError):
            phone.perform({"tool": "press", "key": "back"})


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestsApplications(unittest.TestCase):
    """
    Filling a form, and every way the phone may say no to it.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_apply_records_an_application(self):
        """
        A complete form produces exactly one recorded application.
        """
        phone = FakePhone()
        tap(phone, "nav_jobs")
        tap(phone, "job_2_apply")
        type_text(phone, "form_name", "Ada")
        type_text(phone, "form_email", "ada@example.com")
        tap(phone, "form_submit")
        expected = [{"job": 2, "name": "Ada", "email": "ada@example.com"}]
        self.assertEqual(phone.applications, expected)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_submit_with_an_empty_field_is_refused(self):
        """
        Submitting an empty form raises and leaves the screen untouched.
        """
        phone = FakePhone()
        tap(phone, "nav_jobs")
        tap(phone, "job_2_apply")
        with self.assertRaises(ToolError):
            tap(phone, "form_submit")
        self.assertEqual(phone.screen, "apply_form")


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestsStateMachine(unittest.TestCase):
    """
    Unknown actions change nothing, and unsaved edits stay unsaved.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_unknown_element_is_refused_and_state_is_unchanged(self):
        """
        An element id that is not on screen is refused, state intact.
        """
        phone = FakePhone()
        with self.assertRaises(ToolError):
            tap(phone, "nav_settings")
        self.assertEqual(phone.screen, "home")

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_unsaved_profile_change_does_not_stick(self):
        """
        Typing into the profile and walking away saves nothing.
        """
        phone = FakePhone()
        tap(phone, "nav_profile")
        type_text(phone, "p_name", "Ada Lovelace")
        tap(phone, "nav_back")
        self.assertEqual(phone.profile["name"], "")


if __name__ == "__main__":
    unittest.main()
