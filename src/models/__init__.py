"""
The data shapes every other module passes around.

Outputs:
- `Step` and `TaskResult`, the record of a run.
- `TaskRequest` and `TaskRecord`, the ask and the record that answers it.
- `BasePhone` and `BaseBrain`, the two seams the loop talks to.
Intent:
- one import surface, so a module never reaches into a sibling file.
"""

from .interfaces import BaseBrain, BasePhone
from .task_record import TaskRecord
from .task_request import TaskRequest
from .task_result import Step, TaskResult

__all__ = ["Step", "TaskResult", "TaskRequest", "TaskRecord", "BasePhone", "BaseBrain"]
