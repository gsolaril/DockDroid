"""A real model, with tool calling. Same interface as the other two brains.

Status: NOT yet exercised on a machine without an API key. Treat the first live
run as a debugging session, not as a result.

Design note: this sends a fresh, self-contained message each step instead of
replaying the provider's native tool-call transcript. That is a deliberate
simplification: proper conversation state and memory are a later module, and
the cost is visible, because every reply reports its own token usage. We will
measure exactly how much.
"""

from __future__ import annotations

from typing import Any

from ..harness.render import Render
from ..harness.tools import SYSTEM
from ..models.interfaces import BaseBrain
from ..models.task_result import Step
from ..utils import Log


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class LLMBrain(BaseBrain):
    """
    The same one-decision interface, answered by a hosted model.

    Inputs:
    - model: the provider's model name.
    - api_key: an explicit key, or None to use the provider's environment.
    Outputs:
    - `decide()`: one tool call, plus the usage the provider reported.
    Intent:
    - the only brain that costs money, so it sits behind the same base
      as the free ones and can be swapped without touching the loop.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(
        self, model: str = "claude-sonnet-4-5", api_key: str | None = None
    ) -> None:
        """
        Remember which model to call and with which key.

        Inputs:
        - model: the provider's model name.
        - api_key: an explicit key, or None to read the environment.
        """

        self.model = model
        self.api_key = api_key

    #▄▄▄▄▄▄▄▄▄▄
    def decide(
        self,
        goal: str,
        observation: str,
        history: list[Step],
        tools: list[dict[str, Any]],
    ) -> tuple[dict[str, Any], dict[str, int]]:
        """
        Ask the model for one tool call.

        Inputs:
        - goal: the task text, sent unchanged.
        - observation: the rendered current screen.
        - history: the steps already taken, rendered as text.
        - tools: the tool schema, forwarded as the provider's tool list.
        Outputs:
        - the chosen action, and the provider's token usage.
        - `{"tool": "__invalid__"}` when the reply carried no tool call, which
          the loop records as a refusal rather than a success.
        """

        # Imported here so the oracle brain needs no provider dependency.
        import anthropic

        if self.api_key:
            client = anthropic.Anthropic(api_key = self.api_key)
        else:
            client = anthropic.Anthropic()

        user = (
            f"GOAL: {goal}\n\n"
            f"HISTORY (already done, do not repeat):\n{Render.history(history)}\n\n"
            f"CURRENT SCREEN:\n{observation}\n\n"
            "Choose the single next action."
        )
        schema: list[dict[str, Any]] = [
            {
                "name": t["name"],
                "description": t["description"],
                "input_schema": t["input_schema"],
            }
            for t in tools
        ]
        resp = client.messages.create(
            model = self.model,
            max_tokens = 512,
            system = SYSTEM,
            tools = schema,
            tool_choice = {"type": "any"},
            messages = [{"role": "user", "content": user}],
        )

        action: dict[str, Any] = {"tool": "__invalid__"}
        for block in resp.content:
            if getattr(block, "type", None) == "tool_use":
                action = {"tool": block.name, **block.input}
                break

        usage: dict[str, int] = {
            "prompt_tokens": resp.usage.input_tokens,
            "completion_tokens": resp.usage.output_tokens,
        }
        Log.debug(
            f"[llm] {action} "
            f"({usage['prompt_tokens']} + {usage['completion_tokens']} tokens)"
        )

        return action, usage
