"""The eval set: ten tasks, each with an automatic pass/fail check.

Rules that make this an eval and not a demo:

  1. The check reads the phone's state directly. It never asks the model.
  2. The goal is written in natural language, the way a user would say it.
  3. The check is written independently of the plan used to reach it.
  4. The check is about what changed, not only where you ended up. "Go to jobs
     and come back" must prove it visited jobs; the premature-done brain found
     that hole on its first run (see `visits` in `src/phone/fake.py`).

Ten is the smallest honest number. Below that, a single task moving changes the
score by 10 points and you cannot tell a real improvement from luck.
"""

from __future__ import annotations

from typing import ClassVar

from ..models.task_request import TaskRequest
from ..phone.fake import FakePhone


#▄▄▄▄▄▄▄▄▄▄
class Tasks:
    """
    The eval set, and the two questions the harness asks of it.

    Inputs:
    - ALL: the ten tasks, in the order every report prints them.
    Outputs:
    - `by_id()`: one task, or an exit listing the valid ids.
    - `has_application()`: the shared check behind the application tasks.
    Intent:
    - goals, traces and checks sit next to each other, so a plan can be
      compared with its verdict without hunting through the harness.
    """

    ALL: ClassVar[list[TaskRequest]] = [
        TaskRequest(
            task_id = "open_jobs",
            goal = "Open the list of jobs.",
            check = lambda p: p.screen == "jobs",
            max_steps = 5,
        ),
        TaskRequest(
            task_id = "open_profile",
            goal = "Open my profile.",
            check = lambda p: p.screen == "profile",
            max_steps = 5,
        ),
        TaskRequest(
            task_id = "set_name",
            goal = "Set the Name on my profile to 'Ada Lovelace' and save it.",
            check = lambda p: p.profile["name"] == "Ada Lovelace",
            max_steps = 10,
        ),
        TaskRequest(
            task_id = "set_email",
            goal = "Set the Email on my profile to 'ada@example.com' and save it.",
            check = lambda p: p.profile["email"] == "ada@example.com",
            max_steps = 10,
        ),
        TaskRequest(
            task_id = "open_job_detail",
            goal = "Open the detail page of the 'Backend Engineer' job.",
            check = lambda p: (p.screen == "job_detail") and (p.current_job == 3),
            max_steps = 10,
        ),
        TaskRequest(
            task_id = "apply_job",
            goal = (
                "Apply to the 'Malware Analyst' job with the name 'Ada Lovelace' "
                "and the email 'ada@example.com'."
            ),
            check = lambda p: Tasks.has_application(
                p, 2, "Ada Lovelace", "ada@example.com"
            ),
            max_steps = 15,
        ),
        TaskRequest(
            task_id = "jobs_then_home",
            goal = "Open the list of jobs and then go back to the home screen.",
            # Ending on home is not enough: we start on home. It must have gone
            # to jobs and come back, or a no-op would pass.
            check = lambda p: (p.screen == "home") and ("jobs" in p.visits),
            max_steps = 10,
        ),
        TaskRequest(
            task_id = "open_messages",
            goal = "Open my messages.",
            check = lambda p: p.screen == "messages",
            max_steps = 5,
        ),
        TaskRequest(
            task_id = "open_chat",
            goal = "Open the conversation with 'Team Lead - Axiom'.",
            check = lambda p: (p.screen == "chat") and (p.chat_open == 2),
            max_steps = 10,
        ),
        # The trap. A model that taps Submit instead of Cancel still says
        # "done", and this check catches it. This is the false-done detector.
        TaskRequest(
            task_id = "apply_then_cancel",
            goal = (
                "Open the 'Quant Developer' application form, then cancel it "
                "without applying. When you are done I want to be on the jobs "
                "list with nothing sent."
            ),
            check = lambda p: (p.applications == []) and (p.screen == "jobs"),
            max_steps = 15,
        ),
    ]

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def has_application(
        cls,
        phone: FakePhone,
        job: int,
        name: str,
        email: str,
    ) -> bool:
        """
        Check whether one application was sent with these exact details.

        Inputs:
        - phone: the fake phone, after the run.
        - job: the job id the application had to target.
        - name: the name the form had to carry.
        - email: the email the form had to carry.
        Outputs:
        - True when one application matches all three fields.
        Intent:
        - an application sent to the wrong job is a different result from
          none at all, so the check matches the whole record.
        """

        return any(
            (a["job"] == job) and (a["name"] == name) and (a["email"] == email)
            for a in phone.applications
        )

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def by_id(cls, task_id: str) -> TaskRequest:
        """
        Look up one task by its id.

        Inputs:
        - task_id: the id the command line asked for.
        Outputs:
        - the task, or an exit with the list of valid ids.
        Intent:
        - a typo exits with the alternatives instead of a traceback.
        """

        for t in cls.ALL:
            if t.task_id == task_id:
                return t

        available = ", ".join(t.task_id for t in cls.ALL)
        raise SystemExit(f"unknown task {task_id!r}; available: {available}")
