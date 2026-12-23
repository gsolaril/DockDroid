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
class Skill:
    """
    A tool shared to the `Brain` to be used when making a decision. When replying, the
    brain's answer (`Action`) may specify one `Skill`, which the `Harness` will acknowledge
    and execute on the `Interface` side.
    Inputs:
    - name: `str` = Name that identifies the skill (e.g.: `"type_text"`) 
    - description: `str` = Understandable by the brain (e.g.: `"Replace contents of a text field"`)
    - input_type: `str` = The data type of the response delivered by the brain (e.g.: `object`)
    - properties: `dict[str, str]` = In the functional sense, arguments that can be specified (e.g.: `{
      "element": {"type": "string", "description": "Tag of the text field in the website source code (HTML)"},
      "text": {"type": "string", "description": "Text that will overwrite the content of such text field"}}`)
    - required: `list[str]` = In the functional sense, arguments that are required (e.g.: `["element", "text"]`)
    """
    name: str = field()
    description: str = field()
    input_type: type = field(default = object)
    properties: dict[str, str] = field()
    required: list[str] = field()

#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
DONE = Skill(name = "done", description = "Task is finished, no more steps")
RESET = Skill(name = "reset", description = "Reset the state and start over")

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
@dataclass#█▄▄▄▄▄▄▄▄▄▄▄▄▄
class Action(Interaction):
    """
    The response provided by the `Brain` after it has "`decided`". In raw format, it should be
    a JSON-like object.
    Inputs:
    - skill: `Skill` = The skill that the `Brain` chose to use for this action.  
    - args: `dict[str, Any]` = The arguments that the `Brain` provided for the skill.
    - tokens_ctx: `int` = Tokens that the brain will consume due to context/prompt.
    - tokens_act: `int` = Tokens that the brain will consume due to action/execution.
    """
    skill: Skill = field()
    args: dict[str, Any] = field()
    tokens_ctx: int = field(init = False, default = 0)
    tokens_act: int = field(init = False, default = 0)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄
    @classmethod#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def from_response(cls, response: dict, skills: dict[str, Skill]):
        skill = skills.get(response.pop("skill"), None)
        return cls(skill = skill, **response)
#▄▄▄▄▄▄▄▄▄▄▄
@dataclass#█▄▄▄▄▄▄▄▄▄▄▄▄
class State(Interaction):
    """
    The state returned by the `Interface` when the environment is "`observed`" at a given moment. Each
    `Interface` implementation should provide its own `State` children class, which inherits from
    this one. It must be given to the `Brain` as a necessary piece of information so that it can
    make a decision on what to do next.
    """
#▄▄▄▄▄▄▄▄▄▄▄
@dataclass#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class Response(Interaction):
    """
    The response returned by the `Interface` after a certain skill is "`performed`" on it. Each
    `Interface` implementation should provide its own `State` children class, which inherits from
    this one. It may be given to the `Brain` as an optional piece of information so that it can
    make a decision on what to do next.
    """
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

#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄
@dataclass#█▄▄▄▄▄▄
class Step(Record):
    """
    Object for a single step during the execution of any task. 
    Inputs:
    - n: `int` = The step number inside the task run.
    - state: `State` = The state the action was chosen on.
    - action: `Action` = The raw action proposed by the brain. `None` is no action.
    - success: `bool` = `True` if allegedly successful. Will need to be checked in `Request` however.
    - result: `str` = The status string the phone returned. Can be an error.
    - delays: `dict` = How many microseconds each operation of this step took.
    """
    n: int = field(repr = True)
    state: State = field(repr = False, default = None)
    action: Action = field(repr = False, default = None)
    response: Response = field(repr = False, default = None)
    delays: dict[str, int] = field(repr = False, default_factory = dict)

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