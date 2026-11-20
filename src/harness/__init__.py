"""
The loop, the observation renderer, the tool schema and the scorer.

Outputs:
- `Harness`, the class that owns one run.
- `Scorer`, the class that runs a suite and prints its numbers.
- `Render`, which builds every string the model reads.
- `SYSTEM` and `TOOLS`, the tool surface itself.
Intent:
- the harness is the program; a brain is a plug-in, and nothing here imports
  a model SDK.
"""

from .loop import Harness
from .render import Render
from .scorer import Scorer
from .tools import SYSTEM, TOOLS

__all__ = ["Harness", "Scorer", "Render", "SYSTEM", "TOOLS"]
