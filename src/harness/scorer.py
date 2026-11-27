"""The scorer. This is our backtest.

It runs every task, applies the task's independent check, and prints numbers.
Nothing here knows how the agent works, which is why it can be trusted to
compare two agents.

The headline numbers, in the order that matters:

  success          of the tasks, how many actually passed the check
  false_done       tasks where the model said 'done' and was wrong
  steps / tokens   what success cost
"""

from __future__ import annotations

from collections.abc import Callable

from ..models import BaseBrain, Result, Task
from ..phone.fake import FakePhone
from ..tasks import Tasks
from ..utils import Log
from .loop import Harness


#▄▄▄▄▄▄▄▄▄▄▄
class Scorer:
    """
    The scoring side: run tasks on fresh objects, then print the numbers.

    Outputs:
    - `run_task()` and `run_suite()`: results carrying the phone's verdict.
    - `print_transcript()`, `summarise()` and `report()`: the evidence.
    Intent:
    - the scorer never asks the brain how it did, so two brains can be
      compared by a number instead of by an opinion.
    """

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄
    def run_task(
        cls,
        task: Task,
        brain_factory: Callable[[], BaseBrain],
        verbose: bool = False,
        max_steps: int | None = None,
    ) -> Result:
        """
        Run one task on a fresh phone and score it.

        Inputs:
        - task: the definition whose check decides pass or fail.
        - brain_factory: a zero-argument callable returning a brain, so every
          task starts from a clean brain too.
        - verbose: print the transcript as well as returning the result.
        - max_steps: the budget override, or None for the task's own.
        Outputs:
        - the result, with the phone's own verdict in `passed`.
        Intent:
        - a fresh phone and a fresh brain per task, so no task inherits state.
        """

        phone = FakePhone()
        brain = brain_factory()
        budget = max_steps or task.max_steps
        ep = Harness.run_episode(phone, task, brain, max_steps = budget)
        passed = bool(task.check(phone))
        result = Result(
            task = task,
            episode = ep,
            passed = passed,
            final_screen = phone.screen,
        )
        if verbose:
            cls.print_transcript(result)

        return result

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def print_transcript(cls, result: Result) -> None:
        """
        Print one run, step by step, with its verdict.

        Inputs:
        - result: the scored run to print.
        Intent:
        - the transcript is what you read when a number moves and you want to
          know why.
        """

        ep = result.episode
        print(f"\n=== {ep.task_id} ===")
        print(f"GOAL: {ep.goal}")

        keys = ("element", "text", "key")
        for s in ep.steps:
            action = s.action.get("tool") if s.action else "?"
            detail = ", ".join(
                f"{k}={v!r}" for k, v in (s.action or {}).items() if k in keys
            )
            outcome = f"ERROR: {s.error}" if s.error else s.result
            print(f"  {s.n:>2}. [{s.screen}] {action}({detail}) -> {outcome}")

        verdict = "PASS" if result.passed else "FAIL"
        claim = "claimed done" if ep.claimed_done else f"stopped: {ep.stop_reason}"
        print(f"  => {verdict} ({claim}), final screen: {result.final_screen}")

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def summarise(cls, results: list[Result]) -> str:
        """
        Reduce a suite to the one line that matters.

        Inputs:
        - results: every scored task of one brain.
        Outputs:
        - success, false-done, tool errors and mean steps, on one line.
        Intent:
        - two brains are compared by this line and nothing else.
        """

        n = len(results)
        passed = sum(r.passed for r in results)
        false_done = sum(r.false_done for r in results)
        errors = sum(r.episode.errors for r in results)
        steps = sum(len(r.episode.steps) for r in results) / n

        return (
            f"success {passed}/{n} | false-done {false_done} | "
            f"tool errors {errors} | mean steps {steps:.2f}"
        )

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def report(cls, results: list[Result]) -> None:
        """
        Print the per-task table and the suite totals.

        Inputs:
        - results: every scored task of one brain.
        Intent:
        - the table is the evidence; the totals below it are the headline.
        """

        w = max(len(r.task.id) for r in results) + 2

        print()
        header = f"{'task':<{w}}{'result':<12}{'steps':>6}"
        header += f"{'tools':>7}{'errors':>8}{'tokens':>8}"
        print(header)
        print("-" * (w + 41))

        for r in results:
            ep = r.episode
            if r.passed:
                verdict = "PASS"
            elif r.false_done:
                verdict = "FALSE-DONE"
            else:
                verdict = "FAIL"
            print(
                f"{r.task.id:<{w}}{verdict:<12}{len(ep.steps):>6}{ep.tool_calls:>7}"
                f"{ep.errors:>8}{ep.prompt_tokens + ep.completion_tokens:>8}"
            )

        print("-" * (w + 41))

        n = len(results)
        passed = sum(r.passed for r in results)
        false_done = sum(r.false_done for r in results)
        steps = sum(len(r.episode.steps) for r in results) / n
        totals = [
            r.episode.prompt_tokens + r.episode.completion_tokens for r in results
        ]
        tokens = sum(totals) / n
        claimed = sum(r.episode.claimed_done for r in results)

        print(f"success rate     {passed}/{n}  =  {passed / n:.0%}")
        print(f"claimed done     {claimed}/{n}")
        print(f"false-done       {false_done}/{n}")
        print(f"mean steps       {steps:.2f}")
        print(f"mean tokens      {tokens:.0f}   (estimated: characters / 4)")

        # Timing, split by operation: the whole point of profiling is that
        # "slow" becomes a name and a number.
        ops: dict[str, int] = {}
        for r in results:
            for name, micros in r.episode.micros.items():
                ops[name] = ops.get(name, 0) + micros
        spend = "  ".join(
            f"{name} {micros / n:.0f}" for name, micros in sorted(ops.items())
        )
        wall = sum(r.episode.duration_us for r in results) / n
        print(f"mean micros      {spend}   (per task)")
        print(f"mean wall clock  {wall / 1000:.1f} ms per task")
        print()
        Log.info(cls.summarise(results))

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄
    def run_suite(
        cls,
        brain_factory: Callable[[], BaseBrain],
        tasks: list[Task] | None = None,
        verbose: bool = False,
        max_steps: int | None = None,
    ) -> list[Result]:
        """
        Run every task on one brain, print the report, return the results.

        Inputs:
        - brain_factory: a zero-argument callable returning a brain.
        - tasks: the tasks to run, or None for the whole eval set.
        - verbose: print every transcript as well.
        - max_steps: the budget override for every task, or None.
        Outputs:
        - one result per task, in the order the tasks were given.
        """

        tasks = tasks or Tasks.ALL
        results = [
            cls.run_task(t, brain_factory, verbose = verbose, max_steps = max_steps)
            for t in tasks
        ]
        cls.report(results)

        return results
