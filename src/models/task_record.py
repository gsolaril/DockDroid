"""One task recorded: the request, its result, the verdict and the screen it ended on."""

from __future__ import annotations

from dataclasses import dataclass

from .task_request import TaskRequest
from .task_result import TaskResult


@dataclass
#▄▄▄▄▄▄▄▄▄▄▄
class TaskRecord:
    """
    A task request, the result of attempting it, and the check's verdict.

    Inputs:
    - request: the definition whose check produced the verdict.
    - result: the `TaskResult` of the attempt, with every step in it.
    - passed: what the check said, read from the phone and not the brain.
    - final_screen: where the phone was when the loop stopped.
    Outputs:
    - one row of the suite report.
    Intent:
    - keep the verdict next to the evidence, so a failure can be read later.
    """

    request: TaskRequest
    result: TaskResult
    passed: bool
    final_screen: str

    @property
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def false_done(self) -> bool:
        """
        Report whether the brain claimed a finish the check disagreed with.

        Outputs:
        - True when the run said `done` and the task still failed.
        Intent:
        - the most expensive failure mode in production agents, so it is a
          first-class field and not a line in a log.
        """

        return (self.result.claimed_done) and (not self.passed)
