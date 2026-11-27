"""The harness: the deterministic program that owns the loop.

This file never imports a model SDK. It talks to two narrow bases:

    phone   -> observe() / perform(action)
    brain   -> decide(goal, observation, history, tools) -> (action, usage)

If swapping either one requires editing this file, the abstraction leaked.

Three rules encoded here, and they are the reason this file exists at all:

1. The model is never trusted. Its request is validated before execution, and
   the result of every action is re-read from the phone, not reported by model.
2. A bad request costs one step, not the run. Tool errors become the next
   observation.
3. Every step is recorded. If it is not in the transcript, it did not happen.

Timing is part of that record, not an afterthought: `Metrics.span` wraps
`reset`, `observe`, `decide`, `perform` and the prompt rendering, and every
measurement lands in `Step.micros` and in the telemetry table.
"""

from __future__ import annotations

import json
import time
from uuid import uuid4

from ..models import BaseBrain, BasePhone, Step, TaskRequest, TaskResult
from ..phone.base import ToolError
from ..utils import Log, Metrics
from .render import Render
from .tools import SYSTEM, TOOLS


#▄▄▄▄▄▄▄▄▄▄▄▄▄
class Harness:
    """
    The program that owns the loop: validate, execute, record, repeat.

    Outputs:
    - `run_task()`: the record of one task attempt, timings included.
    Intent:
    - read this class once and "agent" stops being a mystery: a for-loop, a
      budget, a validator, a recording device, and a stop condition.
    """

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def run_task(
        cls,
        phone: BasePhone,
        task: TaskRequest,
        brain: BaseBrain,
        max_steps: int = 15,
    ) -> TaskResult:
        """
        Run one task to a stop condition and return the record.

        Inputs:
        - phone: anything derived from `BasePhone`; reset before use.
        - request: the goal and the step budget.
        - brain: anything derived from `BaseBrain`.
        - max_steps: the budget override, used when the brain does not stop.
        Outputs:
        - the `TaskResult`, with every step, token count and timing in it.
        Intent:
        - the three rules in the module docstring are the whole method.
        """

        # Started before the phone is touched, so wall clock and the sum of the
        # spans describe the same interval.
        t0 = time.perf_counter()
        task_result = TaskResult(
            task_id = task.task_id, goal = task.goal, run_id = uuid4().hex
        )
        with Metrics.span("reset", task_id = task.task_id, run_id = task_result.run_id):
            phone.reset()

        with Metrics.span("observe", task_id = task.task_id, run_id = task_result.run_id):
            obs = phone.observe()

        Log.debug(
            f"run {task.task_id} | goal: {task.goal} | budget {max_steps} steps"
        )

        for n in range(1, max_steps + 1):
            # The dict this step's measurements are collected into.
            micros: dict[str, int] = {}

            with Metrics.span(
                "render",
                task_id = task.task_id,
                step = n,
                run_id = task_result.run_id,
                bucket = micros,
            ):
                observation = Render.observation(obs)
                context = (
                    SYSTEM + task.goal + observation + Render.history(task_result.steps)
                )

            with Metrics.span(
                "decide",
                task_id = task.task_id,
                step = n,
                run_id = task_result.run_id,
                bucket = micros,
            ):
                action, usage = brain.decide(
                    goal = task.goal,
                    observation = observation,
                    history = task_result.steps,
                    tools = TOOLS,
                )

            if (not isinstance(action, dict)) or ("tool" not in action):
                action = {"tool": "__invalid__"}

            with Metrics.span(
                "render",
                task_id = task.task_id,
                step = n,
                run_id = task_result.run_id,
                bucket = micros,
            ):
                prompt_estimate = Render.tokens(context)
                completion_estimate = Render.tokens(json.dumps(action))

            prompt_tokens: int = usage.get("prompt_tokens") or prompt_estimate
            completion_tokens: int = (
                usage.get("completion_tokens") or completion_estimate
            )

            # Stop condition: the model says it is finished.
            if action["tool"] == "done":
                task_result.claimed_done = True
                task_result.summary = str(action.get("summary", ""))
                task_result.stop_reason = "done"
                task_result.steps.append(
                    Step(
                        n = n,
                        screen = obs["screen"],
                        action = action,
                        result = "run ended",
                        prompt_tokens = prompt_tokens,
                        completion_tokens = completion_tokens,
                        micros = micros,
                    )
                )
                Log.debug(f"step {n} | {obs['screen']} | done -> {task_result.summary!r}")
                break

            # Execute, but never believe the outcome without looking.
            error = None
            with Metrics.span(
                "perform",
                task_id = task.task_id,
                step = n,
                run_id = task_result.run_id,
                bucket = micros,
            ):
                try:
                    result = phone.perform(action)
                except ToolError as exc:
                    result, error = "", str(exc)
                    if (action["tool"] == "__invalid__"):
                        error = "the request was not a valid tool call"

            # The screen is the truth, not the model's report.
            with Metrics.span(
                "observe",
                task_id = task.task_id,
                step = n,
                run_id = task_result.run_id,
                bucket = micros,
            ):
                obs = phone.observe()

            task_result.steps.append(
                Step(
                    n = n,
                    screen = obs["screen"],
                    action = action,
                    result = result,
                    error = error,
                    prompt_tokens = prompt_tokens,
                    completion_tokens = completion_tokens,
                    micros = micros,
                )
            )
            outcome = f"ERROR: {error}" if error else result
            Log.debug(f"step {n} | {obs['screen']} | {action} -> {outcome}")

        task_result.duration_s = time.perf_counter() - t0
        task_result.duration_us = int(task_result.duration_s * 1_000_000)
        Log.debug(
            f"run {task.task_id} finished: {len(task_result.steps)} steps, "
            f"{task_result.duration_s:.3f}s"
        )

        return task_result
