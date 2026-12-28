#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
# This is: "`tests/test_models_task.py`"
from __future__ import annotations

import json
from collections import deque
from unittest import IsolatedAsyncioTestCase, TestCase, main

from src.models.external import BaseBrain, BaseInterface
from src.models.internal import Action, DONE, RESET, Response, Skill, State, Step
from src.models.task import Task
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ConcreteState(State):
    """Concrete State for Task tests."""
    view: str = "home"
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str: return f"State({self.view})"
    def __repr__(self) -> str: return self.prompt
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ConcreteResponse(Response):
    """Concrete Response for Task tests."""
    status: str = "ok"
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str: return f"Response({self.status})"
    def __repr__(self) -> str: return self.prompt
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class QueueBrain(BaseBrain):
    """Brain that pops scripted Actions (or raises exceptions) in sequence."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self, id: str, queue: list[Action | Exception]):
        super().__init__(id = id, skills = {"done": DONE, "reset": RESET})
        self.queue: deque[Action | Exception] = deque(queue)
        self.seen_history_lens: list[int] = []
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def decide(self, state: State, sysprompt: str | None = None,
      usrprompt: str | None = None, history: list[Step] | None = None) -> Action:
        self.seen_history_lens.append(len(history or []))
        item = self.queue.popleft()
        if isinstance(item, Exception): raise item
        return item
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ScriptedInterface(BaseInterface):
    """Interface that returns scripted responses and tracks reset/observe calls."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self, id: str, responses: list[Response] | None = None,
      observe_success: bool = True, observe_error: Exception | None = None):
        super().__init__(id = id)
        self.responses: deque[Response] = deque(responses or [])
        self.observe_success = observe_success
        self.observe_error = observe_error
        self.resets = 0
        self.observes = 0
        self.flag = False
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def reset(self) -> State:
        self.resets += 1
        s = ConcreteState(view = "root")
        s.success = True
        return s
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def observe(self) -> State:
        self.observes += 1
        s = ConcreteState(view = f"obs_{self.observes}")
        s.delays["observe"] = 50
        s.success = self.observe_success
        if not self.observe_success and self.observe_error is not None:
            s.error = self.observe_error
        return s
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def perform(self, action: Action) -> Response:
        if self.responses:
            return self.responses.popleft()
        self.flag = True
        r = ConcreteResponse(status = "performed")
        r.delays["perform"] = 100
        r.success = True
        return r
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def _make_action(skill: Skill | None = None, args: dict | None = None,
  success: bool = True, error: Exception | None = None,
  tokens_in: int | None = None, tokens_out: int | None = None,
  delay: int = 0) -> Action:
    a = Action(skill = skill, args = args,
        tokens_in = tokens_in, tokens_out = tokens_out)
    if delay: a.delays["decide"] = delay
    a.success = success
    if error is not None: a.error = error
    return a
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestTaskErrors(TestCase):
    """Tests for Task exception hierarchy and messages."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_error_hierarchy_and_messages(self) -> None:
        self.assertTrue(issubclass(Task.RetryError, Task.Error))
        self.assertTrue(issubclass(Task.StepError, Task.Error))
        self.assertTrue(issubclass(Task.CheckError, Task.Error))

        self.assertIn("3", str(Task.RetryError(3)))
        self.assertIn("DECISION", str(Task.StepError("decision")))
        self.assertIn("DONE", str(Task.CheckError()))
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestTaskRun(IsolatedAsyncioTestCase):
    """Tests for Task.run() orchestration, retries, and counter accumulation."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_happy_path_and_counters(self) -> None:
        a1 = _make_action(skill = RESET, args = {"reason": "step1"},
            tokens_in = 100, tokens_out = 20, delay = 200)
        a2 = _make_action(skill = DONE, args = {"summary": "all done"},
            tokens_in = 150, tokens_out = 10, delay = 80)
        brain = QueueBrain(id = "b1", queue = [a1, a2])
        iface = ScriptedInterface(id = "i1")

        task = Task(
            alias = "happy",
            sysprompt = "sys",
            usrprompt = "usr",
            check = lambda ui: getattr(ui, "flag", False),
            retries = 3,
        )
        ok = await task.run(brain = brain, interface = iface)

        self.assertTrue(ok)
        self.assertTrue(task.success)
        self.assertIsNone(task.error)
        self.assertEqual(task.summary, "all done")
        self.assertEqual(len(task.history), 2)
        self.assertEqual(iface.resets, 1)
        self.assertEqual(iface.observes, 1)
        self.assertIsNotNone(task.tt)
        self.assertIsNotNone(task.tf)
        self.assertIsNotNone(task.duration)
        self.assertGreaterEqual(task.duration, 0)

        # Counters accumulated in Task.record()
        self.assertEqual(task.calls, 2)
        self.assertEqual(task.errors, 0)
        self.assertEqual(task.tokens_in, 250)
        self.assertEqual(task.tokens_out, 30)
        # step1: 200 (decide) + 100 (perform) + 50 (observe) = 350; step2: 80 (decide)
        self.assertEqual(task.delay, 430)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_done_before_check_passes_raises_check_error_and_retries(self) -> None:
        a_bad_done = _make_action(skill = DONE, args = {"summary": "too early"},
            tokens_in = 50, tokens_out = 5)
        a_act = _make_action(skill = RESET, args = {"reason": "do work"},
            tokens_in = 60, tokens_out = 10)
        a_good_done = _make_action(skill = DONE, args = {"summary": "verified"},
            tokens_in = 70, tokens_out = 8)
        brain = QueueBrain(id = "b2", queue = [a_bad_done, a_act, a_good_done])
        iface = ScriptedInterface(id = "i2")

        task = Task(
            alias = "check_retry",
            sysprompt = "sys",
            usrprompt = "usr",
            check = lambda ui: getattr(ui, "flag", False),
            retries = 3,
        )
        ok = await task.run(brain = brain, interface = iface)

        self.assertTrue(ok)
        self.assertEqual(task.summary, "verified")
        self.assertEqual(len(task.history), 3)
        self.assertFalse(task.history[0].success)
        self.assertIsInstance(task.history[0].error, Task.CheckError)
        self.assertIsNotNone(task.history[0].result)
        self.assertTrue(task.history[1].success)
        self.assertTrue(task.history[2].success)
        self.assertEqual(task.errors, 1)
        self.assertEqual(task.calls, 3)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_recovers_from_brain_and_interface_failures(self) -> None:
        a_brain_fail = _make_action(skill = None, success = False,
            error = RuntimeError("llm blip"), tokens_in = 10, tokens_out = 0)
        a_iface_fail = _make_action(skill = RESET, args = {"reason": "bad"},
            tokens_in = 20, tokens_out = 5)
        bad_resp = ConcreteResponse(status = "bad")
        bad_resp.success = False
        bad_resp.error = ValueError("invalid element")
        a_ok = _make_action(skill = DONE, args = {"summary": "recovered"},
            tokens_in = 30, tokens_out = 5)

        brain = QueueBrain(id = "b3", queue = [a_brain_fail, a_iface_fail, a_ok])
        iface = ScriptedInterface(id = "i3", responses = [bad_resp])

        task = Task(
            alias = "recover",
            sysprompt = "sys",
            usrprompt = "usr",
            check = lambda ui: True,
            retries = 3,
        )
        ok = await task.run(brain = brain, interface = iface)

        self.assertTrue(ok)
        self.assertEqual(task.summary, "recovered")
        self.assertEqual(task.errors, 2)
        self.assertEqual(task.calls, 2)
        self.assertEqual(task.tokens_in, 60)
        self.assertEqual(task.tokens_out, 10)
        self.assertIsInstance(task.history[0].error, RuntimeError)
        self.assertIsInstance(task.history[1].error, ValueError)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_exhausted_retries_fails_task_and_sets_error(self) -> None:
        err1 = RuntimeError("fail 1")
        err2 = RuntimeError("fail 2")
        brain = QueueBrain(id = "b4", queue = [err1, err2])
        iface = ScriptedInterface(id = "i4")

        task = Task(
            alias = "exhausted",
            sysprompt = "sys",
            usrprompt = "usr",
            check = lambda ui: True,
            retries = 2,
        )
        ok = await task.run(brain = brain, interface = iface)

        self.assertFalse(ok)
        self.assertFalse(task.success)
        self.assertIs(task.error, err2)
        self.assertIsNone(task.summary)
        self.assertEqual(len(task.history), 2)
        self.assertEqual(task.errors, 2)
        self.assertEqual(task.calls, 0)
        self.assertIsNotNone(task.duration)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_observe_failure_triggers_retry_then_fails(self) -> None:
        a1 = _make_action(skill = RESET, args = {"reason": "r1"})
        a2 = _make_action(skill = RESET, args = {"reason": "r2"})
        brain = QueueBrain(id = "b5", queue = [a1, a2])
        iface = ScriptedInterface(id = "i5", observe_success = False,
            observe_error = RuntimeError("observe failed"))

        task = Task(
            alias = "obs_fail",
            sysprompt = "sys",
            usrprompt = "usr",
            check = lambda ui: True,
            retries = 2,
        )
        ok = await task.run(brain = brain, interface = iface)

        self.assertFalse(ok)
        self.assertFalse(task.success)
        self.assertIsInstance(task.error, RuntimeError)
        self.assertIn("observe failed", str(task.error))
        self.assertEqual(task.errors, 2)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_zero_retries_raises_retry_error_immediately(self) -> None:
        brain = QueueBrain(id = "b6", queue = [])
        iface = ScriptedInterface(id = "i6")

        task = Task(
            alias = "zero_retries",
            sysprompt = "sys",
            usrprompt = "usr",
            check = lambda ui: True,
            retries = 0,
        )
        ok = await task.run(brain = brain, interface = iface)

        self.assertFalse(ok)
        self.assertFalse(task.success)
        self.assertIsInstance(task.error, Task.RetryError)
        self.assertIn("0", str(task.error))
        self.assertEqual(len(task.history), 0)
        self.assertIsNone(task.summary)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_step_error_fallbacks_when_stage_error_is_none(self) -> None:
        # Decision failure with error=None
        a_dec = _make_action(skill = None, success = False, error = None)
        # Execution failure with error=None
        a_exec = _make_action(skill = RESET, args = {"reason": "x"})
        bad_resp = ConcreteResponse(status = "bad")
        bad_resp.success = False
        # Observation failure with error=None
        a_obs = _make_action(skill = RESET, args = {"reason": "y"})
        ok_resp = ConcreteResponse(status = "ok")
        ok_resp.success = True

        brain = QueueBrain(id = "b7", queue = [a_dec, a_exec, a_obs])
        iface = ScriptedInterface(id = "i7", responses = [bad_resp, ok_resp],
            observe_success = False, observe_error = None)

        task = Task(
            alias = "step_errors",
            sysprompt = "sys",
            usrprompt = "usr",
            check = lambda ui: True,
            retries = 3,
        )
        ok = await task.run(brain = brain, interface = iface)

        self.assertFalse(ok)
        self.assertEqual(len(task.history), 3)
        self.assertIsInstance(task.history[0].error, Task.StepError)
        self.assertIn("DECISION", str(task.history[0].error))
        self.assertIsInstance(task.history[1].error, Task.StepError)
        self.assertIn("EXECUTION", str(task.history[1].error))
        self.assertIsInstance(task.history[2].error, Task.StepError)
        self.assertIn("OBSERVATION", str(task.history[2].error))
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_done_with_none_args_or_missing_summary(self) -> None:
        for args in (None, {}):
            a_done = _make_action(skill = DONE, args = args)
            brain = QueueBrain(id = "b8", queue = [a_done])
            iface = ScriptedInterface(id = "i8")
            task = Task(
                alias = "no_summary",
                sysprompt = "sys",
                usrprompt = "usr",
                check = lambda ui: True,
                retries = 1,
            )
            ok = await task.run(brain = brain, interface = iface)
            self.assertTrue(ok)
            self.assertTrue(task.success)
            self.assertIsNone(task.summary)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_retry_budget_resets_per_step(self) -> None:
        # With retries=2: fail once + succeed (step 1), then fail once + succeed (step 2)
        fail1 = _make_action(skill = None, success = False, error = RuntimeError("f1"))
        ok1 = _make_action(skill = RESET, args = {"reason": "s1"})
        fail2 = _make_action(skill = None, success = False, error = RuntimeError("f2"))
        done = _make_action(skill = DONE, args = {"summary": "finished"})

        brain = QueueBrain(id = "b9", queue = [fail1, ok1, fail2, done])
        iface = ScriptedInterface(id = "i9")

        task = Task(
            alias = "reset_budget",
            sysprompt = "sys",
            usrprompt = "usr",
            check = lambda ui: True,
            retries = 2,
        )
        ok = await task.run(brain = brain, interface = iface)

        self.assertTrue(ok)
        self.assertEqual(task.summary, "finished")
        self.assertEqual(len(task.history), 4)
        self.assertEqual(task.errors, 2)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_check_exception_is_caught_and_retried(self) -> None:
        calls = {"n": 0}
        #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
        def flaky_check(ui: BaseInterface) -> bool:
            calls["n"] += 1
            if calls["n"] == 1: raise RuntimeError("check boom")
            return True

        a1 = _make_action(skill = DONE, args = {"summary": "attempt 1"})
        a2 = _make_action(skill = DONE, args = {"summary": "attempt 2"})
        brain = QueueBrain(id = "b10", queue = [a1, a2])
        iface = ScriptedInterface(id = "i10")

        task = Task(
            alias = "flaky_check",
            sysprompt = "sys",
            usrprompt = "usr",
            check = flaky_check,
            retries = 2,
        )
        ok = await task.run(brain = brain, interface = iface)

        self.assertTrue(ok)
        self.assertEqual(task.summary, "attempt 2")
        self.assertEqual(task.errors, 1)
        self.assertIsInstance(task.history[0].error, RuntimeError)
        self.assertIn("check boom", str(task.history[0].error))
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_model_dump_json_includes_counters_and_serialized_error(self) -> None:
        err = RuntimeError("fatal boom")
        brain = QueueBrain(id = "b11", queue = [err])
        iface = ScriptedInterface(id = "i11")

        task = Task(
            alias = "dump_test",
            sysprompt = "sys",
            usrprompt = "usr",
            check = lambda ui: True,
            retries = 1,
        )
        await task.run(brain = brain, interface = iface)

        parsed = json.loads(task.model_dump_json(indent = 4))
        self.assertFalse(parsed["success"])
        self.assertEqual(parsed["error"], "[RuntimeError] fatal boom")
        self.assertEqual(parsed["calls"], 0)
        self.assertEqual(parsed["errors"], 1)
        self.assertEqual(parsed["tokens_in"], 0)
        self.assertEqual(parsed["tokens_out"], 0)
        self.assertEqual(parsed["delay"], 0)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
if (__name__ == "__main__"): main()