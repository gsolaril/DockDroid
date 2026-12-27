#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
from __future__ import annotations

from typing import TYPE_CHECKING, Any
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
from pandas import Timestamp
from numpy import base_repr

TAB = " " * 4
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄
@dataclass
class Record:
    """
    Base record object
    Attributes:
    - id: `str` = Request ID. Equal to `ts` in Base36.
    - ts: `Timestamp` = Timestamp when object is opened.
    """
    id: str = field(init = False, repr = True)
    ts: Timestamp = field(init = False, repr = False)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __post_init__(self):
        self.ts = Timestamp.now("UTC")
        us = self.ts.timestamp() * 1e6
        self.id = base_repr(us, 36).upper()
#▄▄▄▄▄▄▄▄▄
@dataclass
class Skill:
    """
    A tool shared to the `Brain` to be used when making a decision. When replying, the
    brain's answer (`Action`) may specify one `Skill`, which the `Harness` will acknowledge
    and execute on the `Interface` side.
    Inputs:
    - name: `str` = Name that identifies the skill (e.g.: `"type_text"`) 
    - description: `str` = Understandable by the brain (e.g.: `"Replace contents of a text field"`)
    - input_type: `str` = The data type of the response delivered by the brain (e.g.: `object`)
    - properties: `dict[str, str]` = In the functional sense, arguments that can be specified (e.g.: `{"element": {
      "type": "string", "required": True, "description": "Tag of the text field in the website source code (HTML)"},
      "text": {"type": "string", "required": True, "description": "Text that will overwrite the content of such text
      field"}}`)
    """
    name: str = field()
    description: str = field()
    input_type: type = field(default = object)
    properties: dict[str, str] = field()

#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
DONE = Skill(name = "done",
    description = "Task finished, no more steps", input_type = object,
    properties = { "summary": {"required": True, "type": "string",
        "description": "Text describing state after finishing task."}})
RESET = Skill(name = "reset",
    description = "Reset state and start over", input_type = object,
    properties = {"reason": {"required": True, "type": "string",
        "description": "Text describing the cause of reset."}})
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄
@dataclass#█▄▄▄▄▄▄▄▄▄▄
class Interaction(ABC):
    """
    Abstract template for any object provided by the `Brain` or the `Interface`.
    Attributes:
    - success: `bool` = "`True`" if the interaction was successful.
    - delays: `dict[str, str]` = How many microseconds each operation of this step took.
    """
    success: bool = field(init = False, default = False)
    delays: dict[str, int] = field(init = False, default_factory = dict)
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄
    @abstractmethod#█▄▄▄▄▄▄
    def prompt(self) -> str:
        """
        Returns a string representation of the state. Usually JSON-like. This string will
        be provided to the `Brain` so that it can make a decision on what to do next.
        """
#▄▄▄▄▄▄▄▄▄▄▄
@dataclass#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class Action(Record, Interaction):
    """
    The response provided by the `Brain` after it has "`decided`". In raw format, it should be
    a JSON-like object.
    Inputs:
    - skill: `Skill` = The skill that the `Brain` chose to use for this action.  
    - args: `dict[str, Any]` = The arguments that the `Brain` provided for the skill.
    - tokens_in: `int` = Tokens that the brain model will consume due to input (our request).
    - tokens_out: `int` = Tokens that the brain model will consume due to output (its response).
    """
    skill: Skill = field()
    args: dict[str, Any] = field()
    tokens_in: int = field(init = False, default = 0)
    tokens_out: int = field(init = False, default = 0)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄
    @classmethod#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def from_response(cls, response: dict, skills: dict[str, Skill]):
        skill = skills.get(response.pop("skill"), None)
        return cls(skill = skill, **response)
#▄▄▄▄▄▄▄▄▄▄▄
@dataclass#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class State(Record, Interaction):
    """
    The state returned by the `Interface` when the environment is "`observed`" at a given moment. Each
    `Interface` implementation should provide its own `State` children class, which inherits from
    this one. It must be given to the `Brain` as a necessary piece of information so that it can
    make a decision on what to do next.
    """
#▄▄▄▄▄▄▄▄▄▄▄
@dataclass#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class Response(Record, Interaction):
    """
    The response returned by the `Interface` after a certain skill is "`performed`" on it. Each
    `Interface` implementation should provide its own `State` children class, which inherits from
    this one. It may be given to the `Brain` as an optional piece of information so that it can
    make a decision on what to do next.
    """
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄
@dataclass#█▄▄▄▄▄▄
class Step(Record):
    """
    Object for a single step during the execution of any task. 
    Inputs:
    - n: `int` = The step number inside the task run.
    - source: `State` = The state the action was chosen on.
    Attributes:
    - result: `State` = The state the action caused to happen.
    - action: `Action` = The raw action proposed by the brain. `None` is no action.
    - success: `bool` = `True` if allegedly successful. Will need to be checked in `Request` however.
    - delays: `dict` = How many microseconds each operation of this step took.
    - success: `bool` = No errors during the course of the step.
    """
    n: int = field(repr = True)
    source: State = field(init = True)
    result: State = field(init = False, kw_only = False, default = None)
    action: Action = field(init = False, kw_only = False, default = None)
    response: Response = field(init = False, kw_only = False, default = None)
    delays: dict[str, int] = field(init = False, kw_only = False, default_factory = dict)
    success: bool = field(init = False, kw_only = False, default = None)
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄
    def delay(self) -> int:
        return sum(self.delays.values())
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str:
        action = f"Action: \"{self.action.prompt}\""
        result = f"Result: \"{self.response.prompt}\""
        return f"{TAB}{self.n}) {action} ==> {result}"
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __setattr__(self, name: str, value: Any):
        if getattr(self, name) is not None:
            error = f"\"{name}\" already defined."
            raise AttributeError(error)
        super().__setattr__(name, value)
        if name in {"result", "action", "response"}:
            delays = getattr(value, "delays")
            assert isinstance(delays, dict)
            self.delays.update(delays)