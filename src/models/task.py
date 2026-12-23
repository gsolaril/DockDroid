#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any
from contextlib import contextmanager
from pandas import Timestamp
from numpy import base_repr
from models.internal import Step, Record
from models.internal import Skill, DONE, RESET
from models.external import BaseBrain, BaseInterface
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class Task(Record):
    """
    Base object for requesting and tracking a task.
    Inputs:
    - alias: `int` = Some short name, readable to understand what the task is about.
    - brain: `str` = String which will locate the brain in charge of deciding on the task. Can be its name, or a regex.
    - inter: `str` = String which will locate the interface where the task will be done. Can be its name, or a regex.
    - prompt: `str` = Instructions and purposes in natural language for the brain to read. 
    - check: `f(Interface) => bool` = This function will read the interface and decide whether the task has been successfully finished.
    - retries: `int` = How many times we'll try doing this task before being seen as failure.
    Attributes:
    - tf: `Timestamp` = Timestamp when object is closed.
    - steps: `List[Step]` = Every step, in the order it happened.
    - summary: `str` = What the brain returned after closing the task.
    - success: `bool` = `True` when the brain stopped, `False` when the loop became interrupted.
    - duration: `int` = How many microseconds the whole task took.
    """
    alias: str = field(repr = True)
    brain: str = field(repr = True)
    inter: str = field(repr = True)
    prompt: str = field(repr = True)
    retries: int = field(repr = False, default = 15)
    check: Callable[[BaseInterface], bool] = field(repr = False)
    history: list[Step] = field(init = False, default_factory = list)
    summary: str = field(init = False, default = "")
    success: bool = field(init = False, default = None)
    tf: Timestamp = field(init = False, default = None)
    duration: int = field(init = False, default = None)
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄
    def calls(self) -> int:
        """ Count the steps that interacted with the interface through some tool calling."""
        return sum(1 for step in self.history if step.action and (step.action.skill is not None))
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄
    def errors(self) -> int:
        """ Count the steps that ended up in some error (`success = False`)."""
        return len(self.history) - sum(step.response.success for step in self.history)
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def tokens_ctx(self) -> int:
        """ Get total context tokens."""
        return sum(step.action.tokens_ctx for step in self.history)
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def tokens_act(self) -> int:
        """ Get total action tokens."""
        return sum(step.action.tokens_act for step in self.history)
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄
    def delay(self) -> int:
        """ Get total duration of the whole process."""
        return sum(step.delay for step in self.history)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def report(self):
        """ Log the current state of the task, including the number of steps, errors, and tokens used."""
        raise NotImplementedError("TODO")
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def record(self, step: Step):
        """ Add a step to the task's history."""
        self.history.append(step)
        self.report()

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def run(self, brain: BaseBrain, interface: BaseInterface):
        """
        Run one task to a stop condition and return the record.
        Inputs:
        - brain: `Brain` = The object that will process state and make decisions. (e.g.: LLM model)
        - interface: `Interface` = The object where the decisions will take place. (e.g.: REST API)
        """
        
        start = time.perf_counter_ns()
        n, done, started = 0, False, False

        while not done:
            retries = self.retries
            delays = dict[str, int]()
            while (retries := retries - 1 >= 0):
                if not started: 
                    state = await interface.reset()
                    started = True
                try:
                    action = await brain.decide(state, self.prompt, self.history)
                    response = await interface.perform(action)
                    state = await interface.observe(); break
                except Exception as EXC: print(EXC)

            done = (action.skill == DONE) and self.check(interface)
            delays.update(action.delays, response.delays, state.delays)
            self.record(Step(n := n + 1, state, action, response, delays))

        self.duration = (time.perf_counter_ns() - start) // 1000

        #task_result = TaskResult(
        #    task_id = task.task_id, goal = task.goal, run_id = uuid4().hex
        #)
        #with Metrics.span("reset", task_id = task.task_id, run_id = task_result.run_id):
        #    phone.reset()

        #with Metrics.span("observe", task_id = task.task_id, run_id = task_result.run_id):
        #    obs = phone.observe()

        #Log.debug(
        #    f"run {task.task_id} | goal: {task.goal} | budget {max_steps} steps"
        #)

        # for n in range(self.retries):
            # The dict this step's measurements are collected into.
            #micros: dict[str, int] = {}

            #with Metrics.span(
            #    "render",
            #    task_id = task.task_id,
            #    step = n,
            #    run_id = task_result.run_id,
            #    bucket = micros,
            #):
            #    observation = Render.observation(obs)
            #    context = (
            #        SYSTEM + task.goal + observation + Render.history(task_result.steps)
            #    )

            #with Metrics.span(
            #    "decide",
            #    task_id = task.task_id,
            #    step = n,
            #    run_id = task_result.run_id,
            #    bucket = micros,
            #):

            #    action, usage = brain.decide(
            #        goal = task.goal,
            #        observation = observation,
            #        history = task_result.steps,
            #        tools = TOOLS,
            #    )

            #if (not isinstance(action, dict)) or ("tool" not in action):
            #    action = {"tool": "__invalid__"}

            #with Metrics.span(
            #    "render",
            #    task_id = task.task_id,
            #    step = n,
            #    run_id = task_result.run_id,
            #    bucket = micros,
            #):
            #    prompt_estimate = Render.tokens(context)
            #    completion_estimate = Render.tokens(json.dumps(action))

            #prompt_tokens: int = usage.get("prompt_tokens") or prompt_estimate
            #completion_tokens: int = (
            #    usage.get("completion_tokens") or completion_estimate
            #)

            # Stop condition: the model says it is finished.
            #if action["tool"] == "done":
            #    task_result.claimed_done = True
            #    task_result.summary = str(action.get("summary", ""))
            #    task_result.stop_reason = "done"
            #    task_result.steps.append(
            #        Step(
            #            n = n,
            #            screen = obs["screen"],
            #            action = action,
            #            result = "run ended",
            #            prompt_tokens = prompt_tokens,
            #            completion_tokens = completion_tokens,
            #            micros = micros,
            #        )
            #    )
            #    Log.debug(f"step {n} | {obs['screen']} | done -> {task_result.summary!r}")
            #    break

            # Execute, but never believe the outcome without looking.
            #error = None
            #with Metrics.span(
            #    "perform",
            #    task_id = task.task_id,
            #    step = n,
            #    run_id = task_result.run_id,
            #    bucket = micros,
            #):
            #    try:
            #        result = phone.perform(action)
            #    except ToolError as exc:
            #        result, error = "", str(exc)
            #        if (action["tool"] == "__invalid__"):
            #            error = "the request was not a valid tool call"
            
            # The screen is the truth, not the model's report.
            #with Metrics.span(
            #    "observe",
            #    task_id = task.task_id,
            #    step = n,
            #    run_id = task_result.run_id,
            #    bucket = micros,
            #):
            #    obs = phone.observe()

            #task_result.steps.append(
            #    Step(
            #        n = n,
            #        screen = obs["screen"],
            #        action = action,
            #        result = result,
            #        error = error,
            #        prompt_tokens = prompt_tokens,
            #        completion_tokens = completion_tokens,
            #        micros = micros,
            #    )
            #)

            #outcome = f"ERROR: {error}" if error else result
            #Log.debug(f"step {n} | {obs['screen']} | {action} -> {outcome}")

        #task_result.duration_s = time.perf_counter() - t0
        #task_result.duration_us = int(task_result.duration_s * 1_000_000)
        #Log.debug(
        #    f"run {task.task_id} finished: {len(task_result.steps)} steps, "
        #    f"{task_result.duration_s:.3f}s"
        #)

        #return task_result
