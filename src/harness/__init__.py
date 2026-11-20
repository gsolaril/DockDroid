"""
The loop, the observation renderer, the tool schema and the scorer.

Outputs:
- `run_episode`, the loop that owns one run.
- `run_task`, `run_suite`, `report` and `print_transcript`, the scoring side.
- `render`, `history_text`, `approx_tokens`, `SYSTEM` and `TOOLS`, the text
  the model sees.
Intent:
- the harness is the program; a brain is a plug-in, and nothing here imports
  a model SDK.
"""

from .loop import run_episode
from .render import approx_tokens, history_text, render
from .scorer import print_transcript, report, run_suite, run_task, summarise
from .tools import SYSTEM, TOOLS

__all__ = [
    "run_episode",
    "run_task",
    "run_suite",
    "report",
    "print_transcript",
    "summarise",
    "render",
    "history_text",
    "approx_tokens",
    "SYSTEM",
    "TOOLS",
]
