"""A task: one goal in plain English plus one independent way to check it."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..phone.fake import FakePhone


@dataclass(frozen = True)
#▄▄▄▄▄▄▄▄▄
class TaskRequest:
    """
    One goal, one check, one step budget.

    Inputs:
    - task_id: the short name the CLI and the report use.
    - goal: the sentence a user would say, handed to the brain verbatim.
    - check: a predicate over the fake phone's own state, written without the
      plan.
    - max_steps: the budget the loop stops at, when the brain does not.
    Outputs:
    - a frozen definition, so no run can widen its own budget.
    Intent:
    - the check never asks the brain anything, which is what makes a run
      scoreable at all.
    """

    task_id: str
    goal: str
    check: Callable[[FakePhone], bool]
    max_steps: int = 15
