"""
The phone layer: the contract, and the fake that stands in for a device.

Outputs:
- `BasePhone` and `ToolError`, what the loop is allowed to expect.
- `FakePhone`, the offline state machine every test runs against.
- `FakeGUI`, the element builders that class renders its screens with.
Intent:
- the loop imports this package and never a device SDK, so the fake and the
  real phone stay interchangeable.
"""

from .base import BasePhone, ToolError
from .fake import CHATS, JOBS, FakeGUI, FakePhone

__all__ = ["BasePhone", "ToolError", "FakePhone", "FakeGUI", "JOBS", "CHATS"]
