"""The oracle: a lookup table that replays a fixed plan.

Deterministic: same input, same output, always. No network, no randomness, no
cost. If this brain does not score 100%, the bug is in the phone, the tools or
the checks -- never in a model.

That is the whole reason it exists. When a real model scores 40% and this scores
100%, you know exactly where the problem is. Without it, every failure is
ambiguous.
"""

from __future__ import annotations

from typing import Any

from ..models.interfaces import BaseBrain
from ..models.task_result import Step
from ..utils import Log


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ScriptedBrain(BaseBrain):
    """
    A brain that reads its answer out of a table.

    Inputs:
    - plans: one action list per goal string, keyed exactly as the task
      wrote it.
    Outputs:
    - `decide()`: the next action of the plan, then `done` once it runs out.
    Intent:
    - the reference line every other brain is measured against, at zero cost.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self, plans: dict[str, list[dict[str, Any]]]) -> None:
        """
        Hold the plans, without copying or validating them.

        Inputs:
        - plans: goal text mapped to the action list for that goal.
        """

        self.plans = plans

    #▄▄▄▄▄▄▄▄▄▄
    def decide(
        self,
        goal: str,
        observation: str,
        history: list[Step],
        tools: list[dict[str, Any]],
    ) -> tuple[dict[str, Any], dict[str, int]]:
        """
        Return the next planned action.

        Inputs:
        - goal: the key to look up, verbatim from the task.
        - observation: ignored; the plan does not react to the screen.
        - history: its length is the plan index, so replay stays stateless.
        - tools: ignored; the plan is trusted to be well formed.
        Outputs:
        - the action, and an empty usage dict because no tokens were spent.
        Intent:
        - the index comes from history, so the brain keeps no cursor of its
          own and two runs cannot interfere.
        """

        plan = self.plans.get(goal, [])
        i = len(history)
        if i < len(plan):
            action = plan[i]
        else:
            action = {"tool": "done", "summary": "plan exhausted"}

        Log.debug(f"[scripted] step {i + 1}/{len(plan)}: {action}")
        return action, {}
