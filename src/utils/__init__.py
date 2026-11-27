"""
Paths, settings, logging and timing that every other module imports.

Outputs:
- `Config`, the resolved repository paths and settings.
- `Log`, the one logger every module writes through.
- `Logging`, the one place its sinks are configured.
- `Metrics`, the microsecond stopwatch behind the timing table.
Intent:
- a single import surface, so no module reaches into a submodule directly.
"""

from .base import Config
from .logger import LOG_FORMAT, LOGFILE_FORMAT, Log, Logging
from .metrics import Metrics

__all__ = ["Config", "Log", "Logging", "Metrics", "LOG_FORMAT", "LOGFILE_FORMAT"]
