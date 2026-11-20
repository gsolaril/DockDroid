"""
The data shapes every other module passes around.

Outputs:
- `Step` and `Episode`, the record of a run.
- `Task` and `Result`, what was attempted and how it scored.
- `BasePhone` and `BaseBrain`, the two seams the loop talks to.
Intent:
- one import surface, so a module never reaches into a sibling file.
"""

from .episode import Episode, Step
from .interfaces import BaseBrain, BasePhone
from .result import Result
from .task import Task

__all__ = ["Step", "Episode", "Task", "Result", "BasePhone", "BaseBrain"]
