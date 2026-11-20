"""Observation rendering: turning phone state into text a model can read.

Observation design is the highest-leverage decision in an agent system. This
version is deliberately naive: every element, no filtering, no ranking, no
compression. We need a baseline before we are allowed to improve it.
"""

from __future__ import annotations

import json
from typing import Any

from ..models.episode import Step


#▄▄▄▄▄▄▄▄▄▄▄
class Render:
    """
    Every string the model reads, built in one place.

    Outputs:
    - `observation()`: the current screen, as text.
    - `history()`: the steps already taken, as one block.
    - `tokens()`: a cheap estimate of what one of those strings costs.
    Intent:
    - the prompt is assembled from three fixed shapes, so a transcript can
      be read by eye and by a script.
    """

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def observation(cls, obs: dict[str, Any]) -> str:
        """
        Render one observation as the text the model reads.

        Inputs:
        - obs: the dict `BasePhone.observe()` returned.
        Outputs:
        - the screen name, an optional note, and one line per element.
        Intent:
        - a stable, greppable shape, so the same id stays recognisable.
        """

        lines = [f"SCREEN: {obs['screen']}"]
        if obs.get("toast"):
            lines.append(f"NOTE: {obs['toast']}")

        lines.append("ELEMENTS:")
        for el in obs["elements"]:
            value = f'  value="{el["value"]}"' if el.get("value") else ""
            lines.append(f'  {el["id"]:<16} {el["role"]:<7} "{el["text"]}"{value}')

        return "\n".join(lines)

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def tokens(cls, text: str) -> int:
        """
        Estimate a token count from characters.

        Inputs:
        - text: whatever would be sent or returned.
        Outputs:
        - roughly four characters per token, never below one.
        Intent:
        - good enough to compare two prompts, not good enough to predict an
          invoice; it exists so a run can be costed with no API key.
        """

        return max(1, len(text) // 4)

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def history(cls, steps: list[Step]) -> str:
        """
        Render the steps already taken as one block of text.

        Inputs:
        - steps: every step of the current episode, in order.
        Outputs:
        - one line per step, or a placeholder when nothing has happened yet.
        """

        if not steps:
            return "(nothing yet)"

        lines = []
        for s in steps:
            if s.action:
                action = json.dumps(s.action, ensure_ascii = False)
            else:
                action = "{}"
            outcome = f"ERROR: {s.error}" if s.error else s.result
            lines.append(f"{s.n}. {action} -> {outcome}")

        return "\n".join(lines)
