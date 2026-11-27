"""The record of one run: the steps, and what they cost.

If it is not in here, it did not happen. That rule is why an episode is a data
structure and not a pile of print statements.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
#▄▄▄▄▄▄▄▄▄
class Step:
    """
    One action taken, and what the phone said afterwards.

    Inputs:
    - n: the step number inside the episode.
    - screen: the screen the action was chosen on.
    - action: the raw action the brain emitted, or None if it emitted none.
    - result: the status string the phone returned.
    - error: the `ToolError` message, when the phone refused the action.
    - prompt_tokens: tokens the brain reported sending, if any.
    - completion_tokens: tokens the brain reported receiving, if any.
    - micros: how many microseconds each operation of this step took.
    Outputs:
    - one row of the transcript, which is the only evidence a run leaves.
    Intent:
    - keep the row flat, so a scorer reads it without the loop's help.
    """

    n: int
    screen: str
    action: dict[str, Any] | None
    result: str
    error: str | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    micros: dict[str, int] = field(default_factory = dict)


@dataclass
#▄▄▄▄▄▄▄▄▄▄▄▄
class Episode:
    """
    One run of one task: the steps it took and how it ended.

    Inputs:
    - task_id: the id of the task being attempted.
    - run_id: the identifier the timing rows of this run are filed under.
    - goal: the goal text handed to the brain, unchanged.
    - steps: every step, in the order it happened.
    - claimed_done: whether the brain asserted it had finished.
    - summary: the brain's own closing sentence.
    - stop_reason: `done` when the brain stopped, `budget` when the loop did.
    - duration_s: wall-clock seconds the run took.
    - duration_us: the same, in whole microseconds.
    Outputs:
    - the totals below, derived from the steps rather than stored alongside.
    Intent:
    - one object holds a whole run, so scoring never needs a live phone.
    """

    task_id: str
    goal: str
    run_id: str = ""
    steps: list[Step] = field(default_factory = list)
    claimed_done: bool = False
    summary: str = ""
    stop_reason: str = "budget"  # done | budget
    duration_s: float = 0.0
    duration_us: int = 0

    @property
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def tool_calls(self) -> int:
        """
        Count the actions that did something, leaving out `done`.

        Outputs:
        - the number of real tool calls in the run.
        Intent:
        - `done` is a claim, not a tool; counting it would flatter the run.
        """

        acting = [s for s in self.steps if (s.action is not None)]
        return sum(1 for s in acting if (s.action.get("tool") != "done"))

    @property
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def errors(self) -> int:
        """
        Count the steps the phone refused.

        Outputs:
        - how many steps carried a `ToolError` message.
        Intent:
        - a refusal is a normal event, but its count is a quality signal.
        """

        return sum(1 for s in self.steps if (s.error))

    @property
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt_tokens(self) -> int:
        """
        Sum the input tokens the brain reported.

        Outputs:
        - the prompt tokens for the whole run.
        """

        return sum(s.prompt_tokens for s in self.steps)

    @property
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def completion_tokens(self) -> int:
        """
        Sum the output tokens the brain reported.

        Outputs:
        - the completion tokens for the whole run.
        """

        return sum(s.completion_tokens for s in self.steps)

    @property
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def micros(self) -> dict[str, int]:
        """
        Sum the step measurements, by operation.

        Outputs:
        - operation name -> total microseconds across every step.
        Intent:
        - the report asks one question per run: where the time went.
        """

        totals: dict[str, int] = {}
        for step in self.steps:
            for name, micros in step.micros.items():
                totals[name] = totals.get(name, 0) + micros

        return totals
