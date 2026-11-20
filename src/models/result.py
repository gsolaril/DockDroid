"""One scored episode: the run, the verdict, and the screen it ended on."""

from __future__ import annotations

from dataclasses import dataclass

from .episode import Episode
from .task import Task


@dataclass
#▄▄▄▄▄▄▄▄▄▄▄▄
class Result:
    """
    A task, the run that attempted it, and the check's verdict.

    Inputs:
    - task: the definition whose check produced the verdict.
    - episode: the run, with every step in it.
    - passed: what the check said, read from the phone and not the brain.
    - final_screen: where the phone was when the loop stopped.
    Outputs:
    - one row of the suite report.
    Intent:
    - keep the verdict next to the evidence, so a failure can be read later.
    """

    task: Task
    episode: Episode
    passed: bool
    final_screen: str

    @property
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def false_done(self) -> bool:
        """
        Report whether the brain claimed a finish the check disagreed with.

        Outputs:
        - True when the run said `done` and the task still failed.
        Intent:
        - the most expensive failure mode in production agents, so it is a
          first-class field and not a line in a log.
        """

        return (self.episode.claimed_done) and (not self.passed)
