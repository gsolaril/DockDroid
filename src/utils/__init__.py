"""
Paths, settings and logging that every other module imports.

Outputs:
- `Config`, the resolved repository paths and settings.
- `Log`, the one logger every module writes through.
- `Logging`, the one place its sinks are configured.
Intent:
- a single import surface, so no module reaches into a submodule directly.
"""

from .base import Config
from .logger import LOG_FORMAT, LOGFILE_FORMAT, Log, Logging

__all__ = ["Config", "Log", "Logging", "LOG_FORMAT", "LOGFILE_FORMAT"]
