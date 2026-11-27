"""
Who decides the next action: an oracle, a set of negative controls, a model.

Outputs:
- `ScriptedBrain`, the deterministic reference line.
- `BrokenBrain` with `BROKEN_MODES`, one failure class per mode.
- `LLMBrain`, the same interface answered by a hosted model.
- `QwenBrain`, the same interface answered by a self-hosted one.
Intent:
- one import surface, so the CLI and the tests never touch a sibling file.
"""

from .broken import BROKEN_MODES, BrokenBrain
from .llm import LLMBrain
from .qwen import QwenBrain, QwenError
from .scripted import ScriptedBrain

__all__ = [
    "ScriptedBrain",
    "BrokenBrain",
    "LLMBrain",
    "QwenBrain",
    "QwenError",
    "BROKEN_MODES",
]
