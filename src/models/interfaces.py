"""The two seams of the whole system, written down as types.

Everything above the phone and everything below the brain depends only on these
two shapes. That is why the real phone layer can replace `FakePhone` with a
redroid container, and a real model can replace `ScriptedBrain`, without
touching the loop: the loop was never talking to a concrete class.

`Protocol` rather than an abstract base class on purpose: structural typing
keeps both sides ignorant of each other, which is what makes the fake phone a
real substitute instead of a mock.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class Phone(Protocol):
    """
    What the loop is allowed to assume about a phone. Two methods, no more.

    Outputs:
    - `observe()`: the current screen as plain data.
    - `perform()`: a short status for one action, or a raised `ToolError`.
    Intent:
    - the loop holds a `Phone`, never a concrete class, so the fake and a real
      device are interchangeable behind these two methods.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def observe(self) -> dict[str, Any]:
        """
        Return the current screen as plain data.

        Outputs:
        - the screen, keyed by element id, with no objects the model can touch.
        Intent:
        - read-only and never raising, so observing cannot fail a run.
        """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def perform(self, action: dict[str, Any]) -> str:
        """
        Execute one action and return a short status, or raise `ToolError`.

        Inputs:
        - action: the tool name plus its arguments, as the brain emitted them.
        Outputs:
        - a status line for the transcript.
        Intent:
        - never report success for something it did not do; the caller
          re-reads the screen to find out what actually happened.
        """


@runtime_checkable
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class Brain(Protocol):
    """
    What the loop is allowed to assume about a model. One method.

    Outputs:
    - `decide()`: one action, plus whatever token usage the model reported.
    Intent:
    - the loop never knows whether an oracle or a real model answered, so the
      two stay measurable against each other.
    """

    #▄▄▄▄▄▄▄▄▄▄▄
    def decide(
        self, goal: str, observation: str, history: list, tools: list
    ) -> tuple[dict[str, Any], dict[str, int]]:
        """
        Choose the single next action.

        Inputs:
        - goal: the task text, unchanged from the task definition.
        - observation: the rendered current screen.
        - history: the steps already taken.
        - tools: the tool schema the action must respect.
        Outputs:
        - the action, and a usage dict that may be empty.
        Intent:
        - one decision per call, so a step is reproducible and countable.
        """
