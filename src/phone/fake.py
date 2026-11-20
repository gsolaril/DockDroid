"""A fake Android phone: a tiny job-board app as a state machine.

Debugging two unknowns at the same time is how projects die. Here the model is
the only unknown: the phone is deterministic and can be read top to bottom. A
redroid container later replaces this class behind the *same two methods*,
`observe()` and `perform(action)`.

The contract

- `observe()`   -> a dict describing what is on screen right now. Read-only.
- `perform(a)`  -> one action, a short status string, or a raised `ToolError`.
                   It never returns "success" for something it did not do; the
                   caller re-reads the screen to find out.

One thing a real phone cannot give away for free: `visits`, the screens this
session actually entered, in order. "Open jobs, then go back home" is only
satisfied if the agent went to jobs, and that is what `visits` proves.
"""

from __future__ import annotations

from typing import Any

from ..utils import Log
from .base import ToolError

# The "app" behind the fake phone.
JOBS = [
    (1, "Quant Developer", "Axiom Capital"),
    (2, "Malware Analyst", "Northbridge Security"),
    (3, "Backend Engineer", "Helios Data"),
    (4, "Data Engineer", "Copperline"),
    (5, "Solutions Architect", "Vantage"),
]

CHATS = [
    (1, "Recruiter - Globex"),
    (2, "Team Lead - Axiom"),
    (3, "No-reply - JobBoard"),
]


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def _btn(element_id: str, text: str) -> dict:
    """Build one button element for the rendered screen."""

    return {"id": element_id, "role": "button", "text": text}


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def _txt(element_id: str, text: str) -> dict:
    """Build one static label element for the rendered screen."""

    return {"id": element_id, "role": "text", "text": text}


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def _inp(element_id: str, label: str, value: str) -> dict:
    """Build one text field element, with its label and current value."""

    return {"id": element_id, "role": "input", "text": label, "value": value}


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class FakePhone:
    """
    The offline phone: nine screens, one stack, and a saved profile.

    Inputs:
    - none at construction; the device starts on `home` with nothing saved.
    Outputs:
    - `observe()` and `perform()`, exactly the `Phone` protocol.
    - `visits`, `applications` and `profile`, which the task checks read.
    Intent:
    - every behaviour a real device would show is decided in one readable
      place, so a failing run can be reproduced without a device or a model.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self) -> None:
        """Start the device on the home screen."""

        self.reset()

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def reset(self) -> None:
        """
        Put the device back to a fresh session.

        Outputs:
        - nothing; every field below is overwritten.
        Intent:
        - one run must never inherit another run's screen, draft or stack, so
          the loop calls this before its first observation.
        """

        self.screen = "home"
        self.stack: list[str] = []
        self.visits: list[str] = ["home"]
        self.current_job: int | None = None
        self.form_job: int | None = None
        self.profile = {"name": "", "email": ""}
        self.draft = {"name": "", "email": ""}  # typed but not saved yet
        self.applications: list[dict] = []
        self.chat_open: int | None = None
        self.toast = ""

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def elements(self) -> list[dict]:
        """
        Render the current screen as a flat list of elements.

        Outputs:
        - every element on screen, in reading order, each with a stable id.
        - a raised `ToolError` if the screen name is unknown, which would be
          a bug in this file rather than a bad action.
        Intent:
        - a model sees ids and roles only, so the same id means the same thing
          on every step.
        """

        s = self.screen
        if s == "home":
            return [
                _txt("home_title", "JobBoard"),
                _btn("nav_jobs", "Jobs"),
                _btn("nav_profile", "Profile"),
                _btn("nav_messages", "Messages"),
            ]

        if s == "jobs":
            out = [_txt("jobs_title", "Open positions")]
            for job_id, title, company in JOBS:
                out.append(_txt(f"job_{job_id}_title", f"{title} - {company}"))
                out.append(_btn(f"job_{job_id}_open", "Open"))
                out.append(_btn(f"job_{job_id}_apply", "Easy Apply"))
            out.append(_btn("nav_back", "Back"))
            return out

        if s == "job_detail":
            job_id, title, company = self._job(self.current_job)
            return [
                _txt("detail_title", title),
                _txt("detail_company", company),
                _btn("job_apply", "Easy Apply"),
                _btn("nav_back", "Back"),
            ]

        if s == "apply_form":
            return [
                _txt("form_title", "Apply"),
                _inp("form_name", "Name", self.draft["name"]),
                _inp("form_email", "Email", self.draft["email"]),
                _btn("form_submit", "Submit application"),
                _btn("form_cancel", "Cancel"),
            ]

        if s == "applied":
            return [
                _txt("applied_ok", "Application sent"),
                _btn("applied_close", "Close"),
            ]

        if s == "profile":
            return [
                _txt("profile_title", "My profile"),
                _inp("p_name", "Name", self.draft["name"]),
                _inp("p_email", "Email", self.draft["email"]),
                _btn("p_save", "Save"),
                _btn("nav_back", "Back"),
            ]

        if s == "messages":
            out = [_txt("messages_title", "Messages")]
            for chat_id, name in CHATS:
                out.append(_btn(f"chat_{chat_id}", name))
            out.append(_btn("nav_back", "Back"))
            return out

        if s == "chat":
            chat_id, name = CHATS[self.chat_open - 1]
            return [
                _txt("chat_title", name),
                _txt("chat_body", "Last message: thanks, will revert tomorrow."),
                _btn("chat_back", "Back"),
            ]

        raise ToolError(f"unknown screen {s!r}")

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def observe(self) -> dict[str, Any]:
        """
        Return the current screen as plain data.

        Outputs:
        - the screen name, the last toast, and the element list.
        Intent:
        - read-only, so the loop can look again without changing anything.
        """

        return {
            "screen": self.screen,
            "toast": self.toast,
            "elements": self.elements(),
        }

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def perform(self, action: dict) -> str:
        """
        Execute exactly one action.

        Inputs:
        - action: the tool name and its arguments, as the brain emitted them.
        Outputs:
        - a short status string, or a raised `ToolError` when the action is
          not possible on this screen.
        Intent:
        - a refusal is an ordinary event: the loop turns it into the next
          observation instead of ending the run.
        """

        self.toast = ""
        tool = action.get("tool")
        Log.debug(f"[phone] {self.screen} <- {action}")

        if tool == "observe":
            return "looked again"

        if tool == "tap":
            return self._tap(str(action.get("element", "")))

        if tool == "type_text":
            element = str(action.get("element", ""))
            return self._type(element, str(action.get("text", "")))

        if tool == "press":
            return self._press(str(action.get("key", "")))

        if tool == "scroll":
            return "no more content"

        raise ToolError(f"unknown tool {tool!r}")

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _enter(self, screen: str) -> None:
        """
        Switch screens and record the move.

        Inputs:
        - screen: the screen being entered.
        Intent:
        - every change goes through here, so `visits` cannot drift from
          what the session actually saw.
        """

        self.screen = screen
        self.visits.append(screen)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _goto(self, screen: str) -> None:
        """
        Navigate forward, remembering where to come back to.

        Inputs:
        - screen: the screen being entered.
        """

        self.stack.append(self.screen)
        self._enter(screen)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _job(self, job_id: int | None) -> tuple[int, str, str]:
        """
        Look up one job by id.

        Inputs:
        - job_id: the id to find, possibly None.
        Outputs:
        - the id, title and company, or a raised `ToolError`.
        """

        for jid, title, company in JOBS:
            if jid == job_id:
                return jid, title, company
        raise ToolError("no job is selected")

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _find(self, element_id: str) -> dict:
        """
        Look up one element on the current screen.

        Inputs:
        - element_id: the id the action named.
        Outputs:
        - the element, or a raised `ToolError` if it is not on screen.
        """

        for el in self.elements():
            if el["id"] == element_id:
                return el
        raise ToolError(f"element {element_id!r} is not on this screen")

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _tap(self, element_id: str) -> str:
        """
        Press one button by id.

        Inputs:
        - element_id: the button to press.
        Outputs:
        - a short status string, or a raised `ToolError`.
        Intent:
        - ids carry their own routing rules, which is why this method is the
          longest in the file.
        """

        el = self._find(element_id)
        if el["role"] != "button":
            raise ToolError(f"element {element_id!r} is not tappable")

        if element_id.startswith("job_") and element_id.endswith("_open"):
            self.current_job = int(element_id.split("_")[1])
            self._goto("job_detail")
            return "opened job"

        if element_id.startswith("job_") and element_id.endswith("_apply"):
            # Easy Apply from the list behaves like the real app: it passes
            # through the detail page, so cancelling the form lands there.
            self.current_job = int(element_id.split("_")[1])
            self.form_job = self.current_job
            self.stack.append(self.screen)
            self.stack.append("job_detail")
            self._enter("apply_form")
            return "opened application form"

        if element_id.startswith("chat_"):
            self.chat_open = int(element_id.split("_")[1])
            self._goto("chat")
            return "opened conversation"

        simple = {
            "nav_jobs": lambda: self._goto("jobs"),
            "nav_messages": lambda: self._goto("messages"),
            "nav_profile": self._open_profile,
            "nav_back": self._back,
            "chat_back": self._back,
            "job_apply": self._open_form,
            "form_cancel": self._cancel_form,
            "form_submit": self._submit_form,
            "applied_close": self._close_confirmation,
            "p_save": self._save_profile,
        }
        handler = simple.get(element_id)
        if handler is None:
            raise ToolError(f"element {element_id!r} does nothing")

        handler()
        return "ok"

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _open_profile(self) -> None:
        """Open the profile screen on a copy of the saved values."""

        self.draft = dict(self.profile)  # edit a copy, not the saved values
        self._goto("profile")

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _open_form(self) -> None:
        """Open the application form for the selected job."""

        if self.current_job is None:
            raise ToolError("no job is selected")
        self.form_job = self.current_job
        self._goto("apply_form")

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _cancel_form(self) -> None:
        """Discard the draft and step back one screen."""

        # Cancelling dismisses the form; it does not navigate deeper.
        self.draft = {"name": "", "email": ""}
        self.toast = "application discarded"
        self._back()

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _close_confirmation(self) -> None:
        """Dismiss the confirmation and land on the jobs list."""

        self.stack = ["home"]
        self._enter("jobs")

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _submit_form(self) -> None:
        """
        Send the application, if both fields are filled.

        Outputs:
        - nothing; the confirmation screen is entered on success.
        Intent:
        - a form with an empty field cannot be sent, which is the rule that
          makes the strict path testable.
        """

        if (not self.draft["name"]) or (not self.draft["email"]):
            raise ToolError("both Name and Email are required before submitting")

        application = {
            "job": self.form_job,
            "name": self.draft["name"],
            "email": self.draft["email"],
        }
        self.applications.append(application)

        self._goto("applied")
        self.toast = "1 application submitted"

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _save_profile(self) -> None:
        """Commit the profile draft to the saved values."""

        self.profile = dict(self.draft)
        self.toast = "profile saved"

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _type(self, element_id: str, text: str) -> str:
        """
        Replace the contents of one text field.

        Inputs:
        - element_id: the field to write into.
        - text: the new value, verbatim.
        Outputs:
        - a short status string, or a raised `ToolError`.
        """

        el = self._find(element_id)
        if el["role"] != "input":
            raise ToolError(f"element {element_id!r} is not a text field")

        if element_id in ("form_name", "p_name"):
            self.draft["name"] = text
        elif element_id in ("form_email", "p_email"):
            self.draft["email"] = text
        else:
            raise ToolError(f"element {element_id!r} cannot be typed into")

        return f"typed {len(text)} characters"

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _press(self, key: str) -> str:
        """
        Send one physical key.

        Inputs:
        - key: `back` or `home`.
        Outputs:
        - a short status string, or a raised `ToolError`.
        """

        if key == "back":
            self._back()
            return "went back"

        if key == "home":
            self.stack.clear()
            self._enter("home")
            return "went home"

        raise ToolError(f"unknown key {key!r}")

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _back(self) -> None:
        """Return to the previous screen, or refuse if there is none."""

        if not (self.stack):
            raise ToolError("nothing to go back to")

        self._enter(self.stack.pop())
