#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
from __future__ import annotations

import asyncio, json, time
from uuid import uuid4
from typing import Any
from enum import IntEnum
from pandas import Timestamp
from collections.abc import Callable
from dataclasses import dataclass, field
from ..models.external import BaseInterface
from ..models.internal import *
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class BaseUI(BaseInterface):
    #▄▄▄▄▄▄▄▄▄▄▄▄▄
    @classmethod#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def rid(cls, n: int = 8) -> str:
        id = uuid4().__str__().upper()
        return id.replace("-", "")[:n]
    #▄▄▄▄▄▄▄▄▄
    @dataclass
    class Element:
        id: str = field()
        role: str = field()
        content: Any = field()
        #▄▄▄▄▄▄▄▄▄▄
        @property#█▄▄▄▄▄▄▄
        def __dict__(self):
            content = self.content
            if isinstance(content, BaseUI.Element): content = content.__dict__
            return {"id": self.id, "role": self.role, "content": content}
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    class Button(Element):
        def __init__(self, id: str, content: str):
            super().__init__(id, "button", content = content)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    class Label(Element):
        def __init__(self, id: str, content: str):
            super().__init__(id, "label", content = content)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    class Field(Element):
        def __init__(self, id: str, content: str):
            super().__init__(id, "field", content = content)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    class Container(Element):
        def __init__(self, id: str, content: list[BaseUI.Element]):
            super().__init__(id, "container", content = content)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self, uri: str):
        super().__init__() ; self.uri = uri

    KEYS = {"back": Element("back", "key", "Back"),
            "home": Element("home", "key", "Home")}
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class FakeUI(BaseUI):
    URL = "https://www.whatever.com"
    DB = {
        BaseUI.rid(): ("Quant Developer", "Axiom Capital", "[JD here]"),
        BaseUI.rid(): ("Malware Analyst", "Northbridge Security", "[JD here]"),
        BaseUI.rid(): ("Backend Engineer", "Helios Data", "[JD here]"),
        BaseUI.rid(): ("Data Engineer", "Copperline", "[JD here]"),
        BaseUI.rid(): ("Solutions Architect", "Vantage", "[JD here]"),
    }
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    class View(IntEnum):
        HOME, JOBS, APPLY, APPLIED, PROFILE = range(5)

    #▄▄▄▄▄▄▄▄▄▄▄
    @dataclass#█▄▄▄▄▄▄▄▄▄▄▄▄
    class Response(Response):
        source: FakeUI.View
        target: FakeUI.View | str
        success: bool; id: str
        desc: str = None

    #▄▄▄▄▄▄▄▄▄▄▄
    @dataclass#█▄▄▄▄▄▄
    class State(State):
        view: FakeUI.View; toast: str
        elements: list[BaseUI.Element]
        #▄▄▄▄▄▄▄▄▄▄
        @property#█▄▄▄▄▄▄▄▄▄▄▄▄
        def prompt(self) -> str:
            elements = dict[str, dict]()
            payload = {"view": self.view.name.lower(),
                "toast": self.toast, "elements": elements}
            for element in self.elements:
                elements[element.id] = element.__dict__
            return json.dumps(payload, indent = 4)
    
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self, user: str, password: str):
        self.user, self.password = user, password
        super().__init__(self.URL)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def reset(self):
        self.view = FakeUI.View.HOME
        self.stack = list[str]()
        self.visits = list[str]()
        self.applied = dict[str, Timestamp]()
        self.last_job: str = None
        self.last_cv: str = None
        self.toast: str = ""
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄
    def render(self):
        elements = list[BaseUI.Element]()
        start = time.perf_counter_ns()
        if (self.view == FakeUI.View.HOME): elements = [
            BaseUI.Label("home_title", "JobBoard"),
            BaseUI.Button("nav_jobs", "Jobs"),
            BaseUI.Button("nav_profile", "Profile")]

        elif (self.view == FakeUI.View.JOBS):
            elements = [BaseUI.Label("jobs_title", "Open positions")]
            for id, (role, company, JD) in self.DB.items():
                tag, title = f"job_{id}_", f"{role} @ {company}"
                elements.append(
                    BaseUI.Container(f"{tag}_container", [
                      BaseUI.Label(f"{tag}_title", title),
                      BaseUI.Button(f"{tag}_open", "Open"), ]))

        elif (self.view == FakeUI.View.APPLY):
            role, company, JD = self.DB[self.last_job]
            ts = self.applied.get(self.last_job, None)
            elements = [BaseUI.Label("job_role", f"Role: {role}"),
                BaseUI.Label("job_company", f"Company: {company}"),
                BaseUI.Label("job_desc", f"Job Description:\n{JD}")]
            if ts: elements.append(BaseUI.Label("job_applied", f"Applied @ {ts}"))
            else: elements.extend([
                BaseUI.Field("form_cv", "Write CV in markdown here", self.user),
                BaseUI.Button("job_apply", "Apply")])

        elif (self.view == FakeUI.View.APPLIED): elements = [
            BaseUI.Label("applied_ok", "Application sent"), ]

        elif (self.view == FakeUI.View.PROFILE): elements = [
            BaseUI.Label("profile_title", "My profile"),
            BaseUI.Field("p_email", "Update email", self.user), ]

        if (self.view != FakeUI.View.HOME):
            elements.append(BaseUI.Button("back", "Back"))

        delay = (time.perf_counter_ns() - start) // 1000
        return elements, delay

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def observe(self):
        render, delay = self.render
        state = FakeUI.State(self.view, self.toast, render)
        state.delays["render"] = delay
        return state
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████

    SKILLS = [
        Skill(name = "tap", required = ["id"], properties = {
            "id": {"type": "string", "description": "Element ID of the button to be tapped"},
            },
            description = "Tap onto a button on the current screen, of given element ID",
        ),
        Skill(name = "type", required = ["id", "text"], properties = {
            "id": {"type": "string", "description": "Element ID of the text field"},
            "text": {"type": "string", "description": "Alphanumeric content to be typed"}
            },
            description = "Replace the contents of one text field, of given element ID",
        ),
        Skill(name = "press", required = ["key"], properties = {
            "key": {"type": "string", "enum": ["back", "home"]}
            },
            description = "Press an OS key. Available keys: \"back\", \"home\"",
        ),
    ]

    ERROR_INVALID_ID = "{0} \"{1}\" doesn't correspond to a valid {2}"

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def perform(self, action: Action) -> Response:

        self.toast = "" 
        delays = dict[str, int]()
        args = action.args.copy()
        funcs: dict[Callable] = {
            "tap": (self._tap, "button"),
            "type": (self._press, "key"),
            "press": (self._type, "field")}
        func, role = funcs.get(action.skill.name)

        id = args.pop("id")
        response: FakeUI.Response = None
        if (role == "press") and (id in FakeUI.KEYS):
            element: FakeUI.Element = FakeUI.KEYS[id]
        else:
            render, delay_rdr = self.render
            delays["render"] = delay_rdr
            start = time.perf_counter_ns()
            for element in render:
                # TODO: nested look in containers
                if (element.id == id): break
            else: response = FakeUI.Response(
                False, self.view, self.view, id,
                self.ERROR_INVALID_ID.format("ID", id, "element"))
            if (element.role != role): response = FakeUI.Response(
                False, self.view, self.view, id,
                self.ERROR_INVALID_ID.format("ID", id, role))
            delay = (time.perf_counter_ns() - start) / 1000
            delays["find_id"] = delay

        start = time.perf_counter_ns()
        response = await func(element, **args)
        delay = (time.perf_counter_ns() - start) / 1000
        delays[action.skill.name] = delay
        response.delays.update(delays)
        return response

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def _tap(self, element: FakeUI.Element):

        view = None
        if element.id.startswith("job_"):
            self.last_job = element.id.split("_")[1]
        if (self.view == FakeUI.View.HOME):
            if (element.id == "nav_jobs"): view = FakeUI.View.JOBS
            elif (element.id): view = FakeUI.View.PROFILE
        elif (self.view == FakeUI.View.JOBS):
            if element.id.endswith("_open"):
                view = FakeUI.View.APPLY
        elif (self.view == FakeUI.View.APPLY):
            if element.id.endswith("_apply") and self.last_cv:
                datetime = Timestamp.now("UTC").isoformat()[:19]
                self.applied[self.last_job] = datetime
                view = FakeUI.View.APPLIED
                self.last_job = None

        if (element.id == "back"):
            view = self.stack.pop()
        else: self.stack.append(self.view)
        if view is not None:
            response = FakeUI.Response(
                True, self.view, view, element.id,
                f"{self.view} ({element.id}) => {view}")
            self.view = view
        else: response = FakeUI.Response(
            False, self.view, self.view, element.id,
            self.ERROR_INVALID_ID.format("ID", element.id, "button"))

        return response

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def _type(self, element: FakeUI.Element, text: str):

        if not (text := text.strip()):
            tag = f"entry for \"{element.id}\""
            return FakeUI.Response(False, self.view, text, element.id,
                self.ERROR_INVALID_ID.format("Text", text, tag))
        if (self.view == FakeUI.View.PROFILE):
            if (element.id == "p_email"): self.user = text
        elif (self.view == FakeUI.View.APPLY):
            if (element.id == "form_cv"): self.last_cv = text
        else: return FakeUI.Response(False, self.view, text, element.id,
            self.ERROR_INVALID_ID.format("ID", element.id, "field"))
        return FakeUI.Response(True, self.view, text, element.id)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def _press(self, element: FakeUI.Element):

        view = self.view
        if (element.id == "home"):
            self.stack = list()
            self.last_job = None
            view = "home"
        elif (len(self.stack) > 1):
            view = self.stack.pop()

        response = FakeUI.Response(True,
            self.view, view, element.id)
        self.view = view
        return response

        
        
        

        



