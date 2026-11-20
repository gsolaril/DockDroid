"""
The phone layer: the contract, and the fake that stands in for a device.

Outputs:
- `Phone` and `ToolError`, what the loop is allowed to expect.
- `FakePhone`, the offline state machine every test runs against.
Intent:
- the loop imports this package and never a device SDK, so the fake and the
  real phone stay interchangeable.
"""

from .base import Phone, ToolError
from .fake import CHATS, JOBS, FakePhone

__all__ = ["Phone", "ToolError", "FakePhone", "JOBS", "CHATS"]
