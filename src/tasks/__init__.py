"""
What the eval asks for, and what a correct operator would do about it.

Outputs:
- `Tasks`, the ten goals with their independent checks.
- `PLANS`, the oracle trace for each of those goals.
Intent:
- goals and traces live next to each other, so a plan can be compared with
  its check without hunting through the harness.
"""

from .demo import Tasks
from .plans import PLANS

__all__ = ["Tasks", "PLANS"]
