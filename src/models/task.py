#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
# This is: "`src/models/task.py`"
from __future__ import annotations

from collections.abc import Callable
from pandas import Timestamp, DataFrame
from pydantic import Field
from .internal import *
from .external import *
from src.utils import Log
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class Task(Base):
    """
    Base object for requesting and tracking a task.
    Inputs:
    - alias: `str` = Some short name, readable to understand what the task is about.
    - sysprompt: `str` = System prompt; agent-level initial instructions given to the `Brain`, with global context and rules.
    - usrprompt: `str` = User prompt; task-level sequential instructions given to the `Brain`, with current details and goals.
    - check: `f(Interface) => bool` = This function will read the interface and decide whether the task has been successfully finished.
    - retries: `int` = How many times we'll try executing a step of this task before we consider the step (and the task) as failed.
    Attributes:
    - tt: `Timestamp` = Timestamp since when the task has effectively been started.
    - tf: `Timestamp` = Timestamp when the task was closed for whatever reason.
    - history: `List[Step]` = Every step, in the order it happened.
    - summary: `str` = What the brain returned after closing the task.
    - success: `bool` = `True` when the brain stopped, `False` when the loop became interrupted, `None` when undefined/pending.
    - duration: `int` = How many microseconds the whole task took.
    """
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    class Error(Exception):
        """Base exception for Task execution failures."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    class RetryError(Error):
        def __init__(self, n: int): return super().__init__(f"Exceeded {n} retries") 
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    class StepError(Error, RuntimeError):
        def __init__(self, stage: str): return super().__init__(f"{stage.upper()} error")
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    class CheckError(Error, RuntimeError):
        def __init__(self): return super().__init__("Brain DONE, but interface state is not acceptable.")
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████

    alias: str = Field(repr = True)
    sysprompt: str = Field(repr = True)
    usrprompt: str = Field(repr = True)
    retries: int = Field(default = 15, repr = False)
    check: Callable[[BaseInterface], bool] = Field(
        repr = False, exclude = True)

    tt: Timestamp | None = Field(default = None, repr = False)
    tf: Timestamp | None = Field(default = None, repr = False)
    duration: int | None = Field(default = None, repr = False)
    summary: str | None = Field(default = None, repr = False)
    history: list[Step] = Field(default_factory = list, repr = False)
    
    calls: int = Field(init = False, default = 0, repr = False)
    errors: int = Field(init = False, default = 0, repr = False)
    tokens_in: int = Field(init = False, default = 0, repr = False)
    tokens_out: int = Field(init = False, default = 0, repr = False)
    delay: int = Field(init = False, default = 0, repr = False)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def record(self, step: Step):
        """ Add a step to the task's history and accumulate counters."""
        self.history.append(step)
        if step.action is not None:
            if step.action.skill is not None:
                object.__setattr__(self, "calls", self.calls + 1)
            if step.action.tokens_in is not None:
                object.__setattr__(self, "tokens_in", self.tokens_in + step.action.tokens_in)
            if step.action.tokens_out is not None:
                object.__setattr__(self, "tokens_out", self.tokens_out + step.action.tokens_out)
        if step.success is False:
            object.__setattr__(self, "errors", self.errors + 1)
        object.__setattr__(self, "delay", self.delay + step.delay)
        self.report(step)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def report(self, step: Step | None = None):
        """ Log the current state of the step or task, depending on the stage."""
        if step is not None:
            if step.success:
                Log.info("Success; " + step.as_table)
            else: Log.warning("Failure; " + step.as_table)
        else:
            if self.success:
                Log.success("Task successful...\n" + self.as_table)
            else: Log.error("Task failed..." + self.as_table)
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def as_table(self) -> str:
        rows = dict[str, Any]()
        for step in self.history: rows[step.id] = {
            "ts": step.ts.isoformat(" ")[10 : 19],
            "action": step.action.prompt if step.action else None,
            "source": repr(step.source), "result": repr(step.result),
            "response": repr(step.response),
            "tokens_in": step.action.tokens_in if step.action else 0,
            "tokens_out": step.action.tokens_out if step.action else 0,
        }
        tt = self.tt.isoformat(" ")[10 : 19] if self.tt else None
        tf = self.tf.isoformat(" ")[10 : 19] if self.tf else None
        df = DataFrame.from_dict(rows, orient = "index").fillna(0)
        df[["tokens_in", "tokens_out"]] = df[["tokens_in", "tokens_out"]].astype(int)
        history_str = df.to_string(max_colwidth = 32) if not df.empty else "(empty)"
        tokens_total = self.tokens_in + self.tokens_out
        verb = "finished" if self.success else "failed"
        title = f"Task #{self.id} {verb}:"
        overline = "_" * len(title)
        underline = "‾" * len(title)
        return f"""{overline}\n{title}\n{underline}
- Timeline: {self.ts.isoformat(" ")[: 19]} -> {tt} -> {tf}
- Steps: {len(self.history)}, Calls: {self.calls}, Errors: {self.errors}
- Tokens: {self.tokens_in} (in) + {self.tokens_out} (out) = {tokens_total}
- History:\n{history_str}\n{underline}""".strip()
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def run(self, brain: BaseBrain, interface: BaseInterface):
        """
        Run one task to a stop condition and return the record.
        Inputs:
        - brain: `Brain` = The object that will process state and make decisions. (e.g.: LLM model)
        - interface: `Interface` = The object where the decisions will take place. (e.g.: REST API)
        """
        n_step = 1
        self.tt = Timestamp.now("UTC")
        source = await interface.reset()
        last_error: Exception | None = None
        step: Step | None = None

        while self.success is None:
            for n_retry in range(1, self.retries + 1):
                step = Step(n = n_step, source = source)
                n_step = n_step + 1
                try:
                    step.action = await brain.decide(step.source,
                        self.sysprompt, self.usrprompt, self.history)
                    if step.action.skill == DONE:
                        if not self.check(interface):
                            source = await interface.observe()
                            step.result = (source)
                            raise self.CheckError()
                        else: step.success = self.success = True
                    else:
                        if not step.action.success: raise step.action.error or self.StepError("Decision")
                        step.response = await interface.perform(step.action)
                        if not step.response.success: raise step.response.error or self.StepError("Execution")
                        step.result = await interface.observe()
                        if not step.result.success: raise step.result.error or self.StepError("Observation")
                        step.success, source = True, step.result
                except Exception as exc:
                    last_error = exc
                    if (step.error is None): step.error = last_error
                    if (step.success is None): step.success = False
                if (step.success is not None): self.record(step)
                if (step.success or self.success): break
            else:
                self.success = False
                if (self.error is None):
                    self.error = last_error or self.RetryError(self.retries)

        self.tf = Timestamp.now("UTC")
        delta = self.tf - self.tt
        self.duration = int(delta.total_seconds() * 1e6)
        if (step and step.action):
            args = step.action.args or dict()
            self.summary = args.get("summary")
        self.report()
        return self.success