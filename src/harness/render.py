"""Observation rendering: turning phone state into text a model can read.

Observation design is the highest-leverage decision in an agent system. This
version is deliberately naive: every element, no filtering, no ranking, no
compression. We need a baseline before we are allowed to improve it.
"""

from __future__ import annotations

import json

from ..models.episode import Step


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def render(obs: dict) -> str:
    """
    Render one observation as the text the model reads.

    Inputs:
    - obs: the dict `Phone.observe()` returned.
    Outputs:
    - the screen name, an optional note, and one line per element.
    Intent:
    - a stable, greppable shape, so a transcript can be read by eye and by
      a script.
    """

    lines = [f"SCREEN: {obs['screen']}"]
    if obs.get("toast"):
        lines.append(f"NOTE: {obs['toast']}")

    lines.append("ELEMENTS:")
    for el in obs["elements"]:
        value = f'  value="{el["value"]}"' if el.get("value") else ""
        lines.append(f'  {el["id"]:<16} {el["role"]:<7} "{el["text"]}"{value}')

    return "\n".join(lines)


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def approx_tokens(text: str) -> int:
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


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def history_text(steps: list[Step]) -> str:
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
        action = json.dumps(s.action, ensure_ascii = False) if s.action else "{}"
        outcome = f"ERROR: {s.error}" if s.error else s.result
        lines.append(f"{s.n}. {action} -> {outcome}")

    return "\n".join(lines)
