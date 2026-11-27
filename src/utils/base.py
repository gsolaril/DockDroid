"""Base configuration: paths and settings shared by every module.

One place knows where the repository lives, so no other module has to guess
with `..` or `os.getcwd()`. Settings come from the environment rather than a
config file: there is nothing to configure that a shell one-liner cannot
express, and fewer moving parts is the point.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import NamedTuple

_FOLDER_UTILS = Path(__file__).resolve().parent
_FOLDER_ROOT = _FOLDER_UTILS.parent.parent


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class Config(NamedTuple):
    """
    Every path and setting the package reads, resolved once at import.

    Inputs:
    - FOLDER_ROOT: the repository root, two levels above this file.
    - FOLDER_SRC: the package directory itself.
    - FOLDER_LOG: where the daily log files are written.
    - FOLDER_DB: where the telemetry database is written.
    - DB_TELEMETRY: the file name of the timing timeseries.
    - PROFILE: whether timings are written, from `DOCKDROID_PROFILE`.
    - LOG_TO_FILE: whether the file sink is built at all.
    - LOG_LEVEL: the console level, from `DOCKDROID_LOG_LEVEL`.
    - MODEL: the default hosted model name, from `DOCKDROID_MODEL`.
    - QWEN_BASE_URL: the self-hosted root, from `DOCKDROID_QWEN_URL`.
    - QWEN_MODEL: the served model name, from `DOCKDROID_QWEN_MODEL`.
    Outputs:
    - an immutable record, so no module can reassign a path at runtime.
    Intent:
    - one source of truth for locations; no module walks `..` on its own.
    """

    FOLDER_ROOT: Path = _FOLDER_ROOT
    FOLDER_SRC: Path = _FOLDER_ROOT / "src"
    FOLDER_LOG: Path = _FOLDER_ROOT / "log"
    FOLDER_DB: Path = _FOLDER_ROOT / "db"
    DB_TELEMETRY: str = "telemetry.sqlite"
    PROFILE: bool = os.getenv("DOCKDROID_PROFILE", "1") == "1"
    LOG_TO_FILE: bool = True
    LOG_LEVEL: str = os.getenv("DOCKDROID_LOG_LEVEL", "INFO").upper()
    MODEL: str = os.getenv("DOCKDROID_MODEL", "claude-sonnet-4-5")
    QWEN_BASE_URL: str = os.getenv(
        "DOCKDROID_QWEN_URL", "http://127.0.0.1:8000/v1"
    )
    QWEN_MODEL: str = os.getenv("DOCKDROID_QWEN_MODEL", "qwen3-27b")

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __repr__(self) -> str:
        """
        Render the settings one per line, prefixed with an arrow.

        Outputs:
        - a block a run can print above its first step.
        Intent:
        - a run's paths and model are visible in the log, not implied.
        """

        pairs = (f"{key}: {value}" for key, value in self._asdict().items())
        return "\n => ".join(pairs)
