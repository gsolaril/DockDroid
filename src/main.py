"""Command line: the only entry point you need.

    python -m src                              all ten tasks, scripted brain
    python -m src -v                           same, with step log and transcripts
    python -m src -t apply_job -v              one task only
    python -m src --brain broken               all four deliberately-broken brains
    python -m src --brain broken --mode rush   one of them
    python -m src --brain qwen                 the self-hosted model
    python -m src --brain llm                  a hosted model (needs a key)
"""

from __future__ import annotations

import argparse
import os
from collections.abc import Callable

from .brains import (
    BROKEN_MODES,
    BrokenBrain,
    LLMBrain,
    QwenBrain,
    QwenError,
    ScriptedBrain,
)
from .harness import Scorer
from .models import BaseBrain
from .tasks import PLANS, Tasks
from .utils import Config, Log, Logging, Secrets


#▄▄▄▄▄▄▄▄▄
class CLI:
    """
    The command line: one flag per decision, and no configuration file.

    Outputs:
    - `run()`: 0 when the requested suites ran, 2 when the model brain has no
      key to call with.
    Intent:
    - the process-level concerns, arguments and exit codes, live here so the
      harness stays a library.
    """

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def run(cls, argv: list[str] | None = None) -> int:
        """
        Parse the arguments, build one brain, run the requested tasks.

        Inputs:
        - argv: the arguments to parse, or None for the real command line.
        Outputs:
        - the process exit code: 0 for a completed run, 2 for a missing key.
        """

        parser = argparse.ArgumentParser(
            prog = "dockdroid",
            description = "DockDroid eval harness.",
        )
        parser.add_argument(
            "-b",
            "--brain",
            choices = ["scripted", "broken", "qwen", "llm"],
            default = "scripted",
            help = "who decides the next action (default: scripted oracle)",
        )
        parser.add_argument(
            "-m",
            "--mode",
            choices = list(BROKEN_MODES),
            help = "which broken brain to run (default: all four)",
        )
        parser.add_argument("-t", "--task", help = "run a single task id")
        parser.add_argument(
            "-v",
            "--verbose",
            action = "store_true",
            help = "DEBUG log + transcripts",
        )
        parser.add_argument("-n", "--max-steps", type = int, help = "step budget")
        parser.add_argument(
            "--model",
            help = "model name (default: per brain, from the environment)",
        )
        args = parser.parse_args(argv)

        if (args.mode) and (args.brain != "broken"):
            parser.error("--mode only applies to --brain broken")

        if args.verbose:
            Logging.configure("DEBUG")

        suites: list[tuple[str, Callable[[], BaseBrain]]] = []

        if args.brain == "scripted":
            suites = [("scripted (oracle)", lambda: ScriptedBrain(PLANS))]

        elif args.brain == "broken":
            modes = [args.mode] if args.mode else list(BROKEN_MODES)
            suites = [
                (f"broken ({m})", lambda mode = m: BrokenBrain(PLANS, mode = mode))
                for m in modes
            ]

        elif args.brain == "llm":
            if not os.environ.get("ANTHROPIC_API_KEY"):
                Log.error(
                    "ANTHROPIC_API_KEY is not set. "
                    "Nothing to call, nothing to measure."
                )
                return 2
            hosted = args.model or Config().MODEL
            suites = [("llm", lambda: LLMBrain(model = hosted))]

        else:
            key = Secrets.api_key()
            if not (key):
                Log.warning(
                    "no key in DOCKDROID_API_KEY or Vault: assuming the "
                    "server accepts unauthenticated calls"
                )
            served = args.model or Config().QWEN_MODEL
            Log.info(f"endpoint: {Config().QWEN_BASE_URL}")
            suites = [
                (
                    f"qwen ({served})",
                    lambda: QwenBrain(
                        base_url = Config().QWEN_BASE_URL,
                        model = served,
                        api_key = key,
                    ),
                )
            ]

        tasks = [Tasks.by_id(args.task)] if args.task else Tasks.ALL
        try:
            for title, factory in suites:
                Log.info(f"brain: {title}")
                Scorer.run_suite(
                    factory,
                    tasks = tasks,
                    verbose = args.verbose,
                    max_steps = args.max_steps,
                )
        except QwenError as exc:
            Log.error(f"the model server did not answer: {exc}")
            return 2

        return 0


if __name__ == "__main__":
    raise SystemExit(CLI.run())
