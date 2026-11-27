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

from ..models import BaseBrain, TaskRecord, TaskRequest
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
        task: TaskRequest,
        brain_factory: Callable[[], BaseBrain],
        verbose: bool = False,
        max_steps: int | None = None,
    ) -> TaskRecord:
        """
        Run one task on a fresh phone and score it.

        Inputs:
        - request: the definition whose check decides pass or fail.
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
        task_result = Harness.run_task(phone, task, brain, max_steps = budget)
        passed = bool(task.check(phone))
        result = TaskRecord(
            request = task,
            result = task_result,
            passed = passed,
            final_screen = phone.screen,
        )
        if verbose:
            cls.print_transcript(result)

        return result

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def print_transcript(cls, result: TaskRecord) -> None:
        """
        Print one run, step by step, with its verdict.

        Inputs:
        - result: the scored run to print.
        Intent:
        - the transcript is what you read when a number moves and you want to
          know why.
        """

        task_result = result.result
        print(f"\n=== {task_result.task_id} ===")
        print(f"GOAL: {task_result.goal}")

        keys = ("element", "text", "key")
        for s in task_result.steps:
            action = s.action.get("tool") if s.action else "?"
            detail = ", ".join(
                f"{k}={v!r}" for k, v in (s.action or {}).items() if k in keys
            )
            outcome = f"ERROR: {s.error}" if s.error else s.result
            print(f"  {s.n:>2}. [{s.screen}] {action}({detail}) -> {outcome}")

        verdict = "PASS" if result.passed else "FAIL"
        claim = (
            "claimed done"
            if task_result.claimed_done
            else f"stopped: {task_result.stop_reason}"
        )
        print(f"  => {verdict} ({claim}), final screen: {result.final_screen}")

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def summarise(cls, results: list[TaskRecord]) -> str:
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
        errors = sum(r.result.errors for r in results)
        steps = sum(len(r.result.steps) for r in results) / n

        return (
            f"success {passed}/{n} | false-done {false_done} | "
            f"tool errors {errors} | mean steps {steps:.2f}"
        )

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def report(cls, results: list[TaskRecord]) -> None:
        """
        Print the per-task table and the suite totals.

        Inputs:
        - results: every scored task of one brain.
        Intent:
        - the table is the evidence; the totals below it are the headline.
        """

        w = max(len(r.request.task_id) for r in results) + 2

        print()
        header = f"{'task':<{w}}{'result':<12}{'steps':>6}"
        header += f"{'tools':>7}{'errors':>8}{'tokens':>8}"
        print(header)
        print("-" * (w + 41))

        for r in results:
            if r.passed:
                verdict = "PASS"
            elif r.false_done:
                verdict = "FALSE-DONE"
            else:
                verdict = "FAIL"
            print(
                f"{r.request.task_id:<{w}}{verdict:<12}"
                f"{len(r.result.steps):>6}{r.result.tool_calls:>7}"
                f"{r.result.errors:>8}"
                f"{r.result.prompt_tokens + r.result.completion_tokens:>8}"
            )

        print("-" * (w + 41))

        n = len(results)
        passed = sum(r.passed for r in results)
        false_done = sum(r.false_done for r in results)
        steps = sum(len(r.result.steps) for r in results) / n
        totals = [
            r.result.prompt_tokens + r.result.completion_tokens for r in results
        ]
        tokens = sum(totals) / n
        claimed = sum(r.result.claimed_done for r in results)

        print(f"success rate     {passed}/{n}  =  {passed / n:.0%}")
        print(f"claimed done     {claimed}/{n}")
        print(f"false-done       {false_done}/{n}")
        print(f"mean steps       {steps:.2f}")
        print(f"mean tokens      {tokens:.0f}   (estimated: characters / 4)")

        # Timing, split by operation: the whole point of profiling is that
        # "slow" becomes a name and a number.
        ops: dict[str, int] = {}
        for r in results:
            for name, micros in r.result.micros.items():
                ops[name] = ops.get(name, 0) + micros
        spend = "  ".join(
            f"{name} {micros / n:.0f}" for name, micros in sorted(ops.items())
        )
        wall = sum(r.result.duration_us for r in results) / n
        print(f"mean micros      {spend}   (per task)")
        print(f"mean wall clock  {wall / 1000:.1f} ms per task")
        print()
        Log.info(cls.summarise(results))

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄
    def run_suite(
        cls,
        brain_factory: Callable[[], BaseBrain],
        tasks: list[TaskRequest] | None = None,
        verbose: bool = False,
        max_steps: int | None = None,
    ) -> list[TaskRecord]:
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
