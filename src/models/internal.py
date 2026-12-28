#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
# This is: "`src/models/internal.py`"
from __future__ import annotations

from abc import ABC, abstractmethod
from pandas import Timestamp
from numpy import base_repr
from typing import ClassVar, Any
from pydantic import BaseModel, ConfigDict
from pydantic import Field, field_serializer

TAB = " " * 4
FROZEN = ConfigDict(arbitrary_types_allowed = True, frozen = True)
SET_ONCE = ConfigDict(arbitrary_types_allowed = True, validate_assignment = True)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class Base(BaseModel):
    """
    Base record object
    Attributes:
    - id: `str` = Request ID. Equal to `ts` in Base36.
    - ts: `Timestamp` = Timestamp when object is opened.
    - success: `bool` = "`True`" if the interaction was successful. "`None`" if undetermined.
    - error: `Exception | None` = Exception captured when `success` is `False`. "`None`" otherwise.
    """
    model_config = SET_ONCE
    id: str | None = Field(init = False, default = None, repr = True)
    ts: Timestamp | None = Field(init = False, default = None, repr = False)
    success: bool | None = Field(init = False, default = None)
    error: Exception | None = Field(init = False, default = None)
    ERROR_FINAL: ClassVar[str] = "\"{field}\" is already set"
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    @field_serializer("error")#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _serialize_error(self, value: Exception | None) -> str | None:
        if value is not None: return f"[{type(value).__name__}] {value}"
        else: return None
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def model_post_init(self, __context: Any) -> None:
        if self.ts is None:
            self.ts = Timestamp.now("UTC")
        if self.id is None:
            us = int(self.ts.timestamp() * 1e6)
            self.id = base_repr(us, 36).upper()
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __setattr__(self, name: str, value: Any) -> None:
        if name in self.__class__.model_fields and self.__dict__.get(name) is not None:
            raise ValueError(self.ERROR_FINAL.format(field = name))
        super().__setattr__(name, value)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class Skill(BaseModel):
    """
    A tool shared to the `Brain` to be used when making a decision. When replying, the
    brain's answer (`Action`) may specify one `Skill`, which the `Harness` will acknowledge
    and execute on the `Interface` side.
    Inputs:
    - name: `str` = Name that identifies the skill (e.g.: `"type_text"`) 
    - description: `str` = Understandable by the brain (e.g.: `"Replace contents of a text field"`)
    - input_type: `str` = The data type of the response delivered by the brain (e.g.: `"object"`)
    - properties: `dict[str, Any]` = In the functional sense, arguments that can be specified (e.g.: `{"element": {
        "type": "string", "required": True, "description": "Tag of the text field in the website source code (HTML)"},
        "text": {"type": "string", "required": True, "description": "Text that will overwrite the content of such text
        field"}}`)
    """
    model_config = FROZEN
    name: str
    description: str
    input_type: str
    properties: dict[str, dict]
    schema: dict[str, Any] = Field(default_factory = dict, init = False)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def model_post_init(self, __context: Any):
        schema, required = dict[str, dict](), list()
        for name, property in self.properties.items():
            schema[name] = property.copy()
            if schema[name].pop("required", False):
                required.append(name)
        schema = {"type": self.input_type,
          "properties": schema, "required": required}
        object.__setattr__(self, "schema", schema)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
DONE = Skill(name = "done",
    description = "Task finished, no more steps", input_type = "object",
    properties = { "summary": {"required": True, "type": "string",
        "description": "Text describing state after finishing task."}})
RESET = Skill(name = "reset",
    description = "Reset state and start over", input_type = "object",
    properties = {"reason": {"required": True, "type": "string",
        "description": "Text describing the cause of reset."}})
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄
class Interaction(Base, ABC):
    """
    Abstract template for any object provided by the `Brain` or the `Interface`.
    """
    delays: dict[str, int] = Field(default_factory = dict)
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄
    @abstractmethod#█▄▄▄▄▄▄
    def prompt(self) -> str:
        """
        Returns a string representation of the state. Usually JSON-like. This string will
        be provided to the `Brain` so that it can make a decision on what to do next.
        """
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class Action(Interaction):
    """
    The response provided by the `Brain` after it has "`decided`". In raw format, it should be
    a JSON-like object.
    Inputs:
    - skill: `Skill` = The skill that the `Brain` chose to use for this action.  
    - args: `dict[str, Any]` = The arguments that the `Brain` provided for the skill.
    - tokens_in: `int` = Tokens that the brain model will consume due to input (our request).
    - tokens_out: `int` = Tokens that the brain model will consume due to output (its response).
    - bid: `str` = The ID of the `Brain` that emitted this action.
    """
    skill: Skill | None = None
    args: dict[str, Any] | None = None
    tokens_in: int | None = None
    tokens_out: int | None = None
    bid: str | None = None
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str:
        if self.skill is None: return "None"
        args = self.args or {}
        formatted = ", ".join(f"{k} = \"{v}\"" for k, v in args.items())
        return f"{self.skill.name}({formatted})"
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class State(Interaction):
    """
    The state returned by the `Interface` when the environment is "`observed`" at a given moment. Each
    `Interface` implementation should provide its own `State` children class, which inherits from
    this one. It must be given to the `Brain` as a necessary piece of information so that it can
    make a decision on what to do next.
    """
    iid: str | None = None
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __repr__(self): raise NotImplementedError(f"Define for each State subclass")
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class Response(Interaction):
    """
    The response returned by the `Interface` after a certain skill is "`performed`" on it. Each
    `Interface` implementation should provide its own `Response` children class, which inherits from
    this one. It may be given to the `Brain` as an optional piece of information so that it can
    make a decision on what to do next.
    """
    iid: str | None = None
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __repr__(self): raise NotImplementedError(f"Define for each Response subclass")
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class Step(Base):
    """
    Object for a single step during the execution of any task. 
    Inputs:
    - n: `int` = The step number inside the task run.
    - source: `State` = The state the action was chosen on.
    Attributes:
    - action: `Action` = The raw action proposed by the brain. `None` is no action required.
    - response: `Response` = The structure returned by the `Interface`. `None` is no response needed.
    - result: `State` = The state the action caused to happen. `None` is no change in state.
    - success: `bool` = Whether state, action and response were all successful. `None` if not yet defined.
    - delays: `dict[str, int]` = To be progressively filled by how many microseconds each operation of this step took.
    """
    n: int = Field(repr = True)
    source: State = Field(repr = False)
    action: Action | None = None
    response: Response | None = None
    result: State | None = None
    delays: dict[str, int] = Field(default_factory = dict)

    DELAYING_FIELDS: ClassVar[set[str]] = {"action", "response", "result"}
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄
    def delay(self) -> int:
        return sum(self.delays.values())
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def as_table(self) -> str:
        action = self.action.prompt if self.action else None
        return f"""
    * Step #{self.n}: \"{self.source!r} => {self.result!r}\"
      Action: \"{action}\"
      Response: \"{self.response!r}\"
    """
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str:
        action = self.action.prompt if self.action else None
        action = f"Action: \"{action}\""
        response = f"Response: \"{self.response!r}\""
        return f" - {self.n}) {action} ==> {response}"
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __setattr__(self, name: str, value: Any) -> None:
        super().__setattr__(name, value)
        if name in self.DELAYING_FIELDS and isinstance(value, Interaction):
            self.delays.update(value.delays)