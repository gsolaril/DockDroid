"""The phone layer's contract: one error type and the base every phone fills.

`ToolError` is not an exception in the "something went wrong" sense. It is the
phone saying *no*: a button that is not there, a form that cannot be submitted
empty. The harness catches it and shows it to the model as the next observation,
so a bad action costs one step instead of the run.
"""

from __future__ import annotations

from ..models.interfaces import BasePhone


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ToolError(Exception):
    """
    An action the phone refused. A normal event, not a crash.

    Inputs:
    - message: what was wrong with the action, handed to the model verbatim.
    Outputs:
    - nothing; the harness records the message as the step's error.
    Intent:
    - a refusal is data the model can act on, so it travels as an exception
      the loop already expects instead of a crashed process.
    """


__all__ = ["BasePhone", "ToolError"]
