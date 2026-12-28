#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
# This is: "`src/interfaces/base_ui.py`"
from __future__ import annotations

import json, time
from typing import Any
from enum import IntEnum
from pandas import Timestamp
from dataclasses import field
from pydantic.dataclasses import dataclass
from ..models.external import BaseInterface
from ..models.internal import *
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class BaseUI(BaseInterface):
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    class ElementNotFound(BaseInterface.Error, LookupError):
        """Target element ID was not found on the current screen."""
    #▄▄▄▄▄▄▄▄▄
    @dataclass
    class Element:
        id: str = field()
        role: str = field()
        content: Any = field()
        #▄▄▄▄▄▄▄▄▄▄
        @property#█▄▄▄▄▄▄▄
        def as_dict(self) -> dict[str, Any]:
            content = self.content
            if isinstance(content, BaseUI.Element): content = content.as_dict
            elif isinstance(content, list):
                content = [c.as_dict if isinstance(c, BaseUI.Element) else c for c in content]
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
        def __init__(self, id: str, content: str, value: str = ""):
            super().__init__(id, "field", content = f"{content}: {value}" if value else content)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    class Container(Element):
        def __init__(self, id: str, content: list[BaseUI.Element]):
            super().__init__(id, "container", content = content)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self, id: str, uri: str):
        super().__init__(id) ; self.uri = uri
    KEYS = {"back": Element("back", "key", "Back"),
            "home": Element("home", "key", "Home")}
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class FakeUI(BaseUI):
    URL = "https://www.whatever.com"
    DB = dict(
        QD1024 = ("Quant Developer", "Axiom Capital", "[JD here]"),
        MA2011 = ("Malware Analyst", "Northbridge Security", "[JD here]"),
        BE8765 = ("Backend Engineer", "Helios Data", "[JD here]"),
        DE1596 = ("Data Engineer", "Copperline", "[JD here]"),
        SA7491 = ("Solutions Architect", "Vantage", "[JD here]"),
    )
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    class View(IntEnum):
        HOME, JOBS, APPLY, APPLIED, PROFILE = range(5)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    class InvalidRole(BaseUI.Error, TypeError):
        """Target element exists, but its role does not match the skill."""

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    class Response(Response):
        source: FakeUI.View
        target: FakeUI.View | str
        element_id: str
        desc: str | None = None
        #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
        def __repr__(self) -> str:
            return self.desc or self.prompt
        #▄▄▄▄▄▄▄▄▄▄
        @property#█▄▄▄▄▄▄▄▄▄▄▄▄
        def prompt(self) -> str:
            if self.desc: return self.desc
            return f"{self.source.name.lower()} ({self.element_id}) => {self.target}"

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    class State(State):
        view: FakeUI.View
        toast: str
        elements: list[BaseUI.Element]
        #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
        def __repr__(self) -> str:
            elements = [f"{element.id}: {element.role}" for element in self.elements]
            elements_str = str.join(", ", elements)
            return f"{self.view.name.lower()}({elements_str})"
        #▄▄▄▄▄▄▄▄▄▄
        @property#█▄▄▄▄▄▄▄▄▄▄▄▄
        def prompt(self) -> str:
            elements = dict[str, dict]()
            payload = {"view": self.view.name.lower(),
              "toast": self.toast, "elements": elements}
            for element in self.elements:
                elements[element.id] = element.as_dict
            return json.dumps(payload, indent = 4)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self, id: str, user: str, password: str):
        self.user, self.password = user, password
        super().__init__(id = id, uri = self.URL)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def reset(self):
        self.view = FakeUI.View.HOME
        self.stack = list[FakeUI.View]()
        self.visits = list[str]()
        self.applied = dict[str, str]()
        self.last_job: str | None = None
        self.last_cv: str | None = None
        self.toast: str = ""
        return await self.observe()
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
                tag, title = f"job_{id}", f"{role} @ {company}"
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
                BaseUI.Field("form_cv", "Write CV in markdown here", self.last_cv or ""),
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
        state = FakeUI.State(iid = self.id, view = self.view,
                    toast = self.toast, elements = render)
        state.success = True
        state.delays["render"] = delay
        return state
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████

    SKILLS = [
        Skill(name = "tap", input_type = "object", properties = {
            "id": {"required": True, "type": "string",
                "description": "Element ID of the button to be tapped"},
            },
            description = "Tap onto a button on the current screen, of given element ID",
        ),
        Skill(name = "type", input_type = "object", properties = {
            "id": {"required": True, "type": "string",
                "description": "Element ID of the text field"},
            "text": {"required": True, "type": "string",
                "description": "Alphanumeric content to be typed"},
            },
            description = "Replace the contents of one text field, of given element ID",
        ),
        Skill(name = "press", input_type = "object", properties = {
            "key": {"required": True, "type": "string", "enum": ["back", "home"],
                "description": "OS key to press."},
            },
            description = "Press an OS key. Available keys: \"back\", \"home\"",
        ),
    ]

    ERROR_INVALID_ID = "{0} \"{1}\" doesn't correspond to a valid {2}"

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    @classmethod#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _find_element(cls, elements: list[BaseUI.Element], id: str) -> BaseUI.Element | None:
        for element in elements:
            if element.id == id: return element
            if isinstance(element.content, list):
                found = cls._find_element(element.content, id)
                if found is not None: return found
        return None

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def perform(self, action: Action) -> Response:

        self.toast = ""
        delays = dict[str, int]()
        args = (action.args or {}).copy()
        funcs = {
            "tap": (self._tap, "button"),
            "type": (self._type, "field"),
            "press": (self._press, "key"),
        }

        skill_name = action.skill.name if action.skill else None
        if skill_name not in funcs:
            err = self.UnknownSkill(f"Unknown skill \"{skill_name}\" for FakeUI.")
            resp = FakeUI.Response(iid = self.id, source = self.view,
                target = self.view, element_id = "", desc = str(err))
            resp.success, resp.error = False, err
            return resp

        func, role = funcs[skill_name]
        id_key = "key" if role == "key" else "id"
        if id_key not in args:
            err = self.InvalidArguments(f"Missing required argument \"{id_key}\" for \"{skill_name}\".")
            resp = FakeUI.Response(iid = self.id, source = self.view,
                target = self.view, element_id = "", desc = str(err))
            resp.success, resp.error = False, err
            return resp

        id = args.pop(id_key)
        if (role == "key") and (id in FakeUI.KEYS):
            element: BaseUI.Element = FakeUI.KEYS[id]
        else:
            render, delay_rdr = self.render
            delays["render"] = delay_rdr
            start = time.perf_counter_ns()
            element = self._find_element(render, id)
            delays["find_id"] = (time.perf_counter_ns() - start) // 1000
            if element is None:
                msg = self.ERROR_INVALID_ID.format("ID", id, "element")
                resp = FakeUI.Response(iid = self.id, source = self.view,
                    target = self.view, element_id = id, delays = delays,
                    desc = msg)
                resp.success, resp.error = False, self.ElementNotFound(msg)
                return resp
            if (element.role != role):
                msg = self.ERROR_INVALID_ID.format("ID", id, role)
                resp = FakeUI.Response(iid = self.id, source = self.view,
                    target = self.view, element_id = id, delays = delays,
                    desc = msg)
                resp.success, resp.error = False, self.InvalidRole(msg)
                return resp

        start = time.perf_counter_ns()
        response = await func(element, **args)
        delays[skill_name] = (time.perf_counter_ns() - start) // 1000
        response.delays.update(delays)
        return response

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def _tap(self, element: FakeUI.Element):

        view = None
        if element.id.startswith("job_") and element.id.endswith("_open"):
            self.last_job = element.id.split("_")[1]
            self.last_cv = None
        if (self.view == FakeUI.View.HOME):
            if (element.id == "nav_jobs"): view = FakeUI.View.JOBS
            elif (element.id == "nav_profile"): view = FakeUI.View.PROFILE
        elif (self.view == FakeUI.View.JOBS):
            if element.id.endswith("_open"):
                view = FakeUI.View.APPLY
        elif (self.view == FakeUI.View.APPLY):
            if element.id.endswith("_apply") and self.last_cv:
                datetime = Timestamp.now("UTC").isoformat()[:19]
                self.applied[self.last_job] = datetime
                view = FakeUI.View.APPLIED
                self.last_job = None
                self.last_cv = None

        if (element.id == "back"):
            if self.view == FakeUI.View.APPLY: self.last_cv = None
            view = self.stack.pop() if self.stack else FakeUI.View.HOME
        elif (self.view != FakeUI.View.APPLY):
            if view is not None: self.stack.append(self.view)
        elif (view != FakeUI.View.APPLIED):
            if view is not None: self.stack.append(self.view)

        if view is not None:
            transition = f"{self.view.name.lower()}({element.id}) => {view.name.lower()}"
            response = FakeUI.Response(iid = self.id, source = self.view,
                target = view, element_id = element.id, desc = transition)
            response.success = True
            self.view = view
        else:
            msg = self.ERROR_INVALID_ID.format("ID", element.id, "button")
            response = FakeUI.Response(iid = self.id, source = self.view,
                  target = self.view, element_id = element.id, desc = msg)
            response.success, response.error = False, self.InvalidArguments(msg)

        return response

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def _type(self, element: FakeUI.Element, text: str):

        if not (text := text.strip()):
            tag = f"entry for \"{element.id}\""
            msg = self.ERROR_INVALID_ID.format("Text", text, tag)
            resp = FakeUI.Response(iid = self.id, source = self.view,
                  target = text, element_id = element.id, desc = msg)
            resp.success, resp.error = False, self.InvalidArguments(msg)
            return resp
        if (self.view == FakeUI.View.PROFILE):
            if (element.id == "p_email"): self.user = text
        elif (self.view == FakeUI.View.APPLY):
            if (element.id == "form_cv"): self.last_cv = text
        else:
            msg = self.ERROR_INVALID_ID.format("ID", element.id, "field")
            resp = FakeUI.Response(id = self.id, source = self.view,
                  target = text, element_id = element.id, desc = msg)
            resp.success, resp.error = False, self.ElementNotFound(msg)
            return resp
        resp = FakeUI.Response(iid = self.id, source = self.view,
                          target = text, element_id = element.id)
        resp.success = True
        return resp

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def _press(self, element: FakeUI.Element):

        view = self.view
        if (element.id == "home"):
            self.stack = list()
            self.last_job = None
            self.last_cv = None
            view = FakeUI.View.HOME
        elif (element.id == "back") and self.stack:
            if (self.view == FakeUI.View.APPLY):
                self.last_cv = None
            view = self.stack.pop()

        resp = FakeUI.Response(source = self.view,
            target = view, element_id = element.id)
        resp.success = True
        self.view = view
        return resp