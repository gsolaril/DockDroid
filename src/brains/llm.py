#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
# This is: "`src/brains/llm.py`"
from __future__ import annotations

import json, time
from typing import Any, ClassVar
from dataclasses import dataclass, field
from aiohttp import ClientError, ClientResponse, ClientSession, ClientTimeout
from anthropic import AsyncAnthropic as Client
from anthropic.types import Message

from ..models.internal import Action, Skill, State, Step
from ..models.external import BaseBrain
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class LLMAction(Action):
    """Concrete Action returned by LLM-backed Brain implementations."""
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str: return self.model_dump_json(indent = 4)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄
@dataclass#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class AnthropicBrain(BaseBrain):
    """
    The same one-decision interface, answered by an Anthropic-API-compatible model.
    Inputs:
    - id: `str` = Internal identifier for this `Brain` instance within the system.
    - skills: `dict[str, Skill]` = Skills that harness exposes for brain to interact with interface.
    - model: `str` = The provider's model name.
    Attributes:
    - client: `Client` = The Anthropic Client instance that wraps API endpoints.
    """
    model: str = field(init = True)
    client: Client = field(init = True)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self, id: str, skills: dict[str, Skill], model: str,
      api_key: str | None = None, max_tokens: int = 512, timeout: int = 60):
        """
        The same one-decision interface, answered by an Anthropic-API-compatible model.
        Inputs:
        - id: `str` = Internal identifier for this `Brain` instance within the system.
        - skills: `dict[str, Skill]` = Skills that harness exposes for brain to interact with interface.
        - model: `str` = The provider's model name.
        - api_key: `str | None` = The API key of our Anthropic-compatible subscription.
        - max_tokens: `int` = The limit for the context window, in tokens.
        - timeout: `int` = The request timeout in seconds.
        """
        super().__init__(id = id, skills = skills)
        self.client = Client(api_key = api_key)
        self.schema = [{"name": skill.name, "description": skill.description,
                    "input_schema": skill.schema} for skill in skills.values()]
        self.model, self.timeout, self.max_tokens = model, timeout, max_tokens
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def decide(self, state: State, sysprompt: str | None = None,
             usrprompt: str | None = None, history: list[Step] | None = None) -> Action:
        action = LLMAction()
        usrprompt = self._prompt_current(state, usrprompt, history)
        message = {"role": "user", "content": usrprompt}
        req_args: dict[str, Any] = {
            "model": self.model,
            "tools": self.schema,
            "messages": [message],
            "tool_choice": {"type": "any"},
            "max_tokens": self.max_tokens,
            "timeout": self.timeout,
        }
        if sysprompt: req_args["system"] = sysprompt

        try:
            start = time.perf_counter_ns()
            resp: Message = await self.client.messages.create(**req_args)
            action.delays["prompt"] = (time.perf_counter_ns() - start) // 1000

            start = time.perf_counter_ns()
            if resp.usage is not None:
                action.tokens_in = resp.usage.input_tokens
                action.tokens_out = resp.usage.output_tokens

            tool_block = None
            for block in resp.content:
                if getattr(block, "type", None) == "tool_use":
                    tool_block = block
                    break
            if tool_block is None:
                raise self.EmptyResponse("No skill found in Anthropic response.")

            skill_name = tool_block.name
            if skill_name not in self.skills:
                raise self.UnknownSkill(f"Unknown skill \"{skill_name}\" returned by Anthropic.")

            action.skill = self.skills[skill_name]
            action.args = dict(tool_block.input) if isinstance(tool_block.input, dict) else {}
            action.delays["parse"] = (time.perf_counter_ns() - start) // 1000
            action.success = True
        except Exception as exc:
            print(f"[Anthropic:{self.id}] decide failed: {type(exc).__name__}: {exc}")
            if action.success is None: action.success = False
            if action.error is None: action.error = exc

        return action
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
@dataclass#█▄▄▄▄▄▄▄▄▄▄▄
class OpenAIBrain(BaseBrain):
    """
    Brain linking to an LLM server that's compatible with OpenAI API V1. Can be
    cloud-hosted or self-hosted, as long as it's reachable.
    Inputs:
    - id: `str` = Internal identifier for this `Brain` instance within the system.
    - skills: `dict[str, Skill]` = Skills that harness exposes for brain to interact with interface.
    - url: `str` = The API URL, ending in "`/v1`".
    - model: `str` = The name the server was started with.
    """
    url: str = field(init = True)
    model: str = field(init = True)

    ENDPOINTS: ClassVar[dict[str, str]] = {"chat": "chat/completions"}
    HEADERS: ClassVar[dict[str, str]] = {"Content-Type": "application/json"}
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self, id: str, skills: dict[str, Skill], url: str, model: str,
                api_key: str | None = None, max_tokens: int = 512, timeout: int = 60):
        """
        The same one-decision interface, answered by an OpenAI-API-compatible model.
        Inputs:
        - id: `str` = Internal identifier for this `Brain` instance within the system.
        - skills: `dict[str, Skill]` = Skills that harness exposes for brain to interact with interface.
        - url: `str` = The provider's URL. Has to end in "`/v1`".
        - model: `str` = The provider's model name.
        - api_key: `str | None` = The API key of our OpenAI-compatible subscription.
        - max_tokens: `int` = The limit for the context window, in tokens.
        - timeout: `int` = The request timeout in seconds.
        """
        self.session_args: dict[str, Any] = {"headers": self.HEADERS.copy()}
        self.session_args["timeout"] = ClientTimeout(timeout)
        if api_key: self.session_args["headers"]["Authorization"] = f"Bearer {api_key}"
        self.url, self.model, self.max_tokens = url.rstrip("/"), model, max_tokens
        super().__init__(id = id, skills = skills)
        self.client: ClientSession | None = None

        self.schema = [{"type": "function", "function": {"name": name,
            "description": skill.description, "parameters": skill.schema}}
            for name, skill in skills.items()]
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def decide(self, state: State, sysprompt: str | None = None,
             usrprompt: str | None = None, history: list[Step] | None = None) -> Action:
        action = LLMAction()
        endpoint = self.ENDPOINTS["chat"]
        endpoint = f"{self.url}/{endpoint}"
        if self.client is None or self.client.closed:
            self.client = ClientSession(**self.session_args)

        messages: list[dict[str, str]] = list()
        usrprompt = self._prompt_current(state, usrprompt, history)
        if sysprompt: messages.append({"role": "system", "content": sysprompt})
        if usrprompt: messages.append({"role": "user", "content": usrprompt})

        payload: dict[str, Any] = {
            "model": self.model,
            "tools": self.schema,
            "messages": messages,
            "max_tokens": self.max_tokens,
            "tool_choice": "auto",
            "temperature": 0,
        }

        try:
            start = time.perf_counter_ns()
            async with self.client.post(endpoint, json = payload) as response:
                if response.status >= 400:
                    err_body = await response.text()
                    raise self.HTTPError(response.status, err_body)
                data: dict[str, Any] = await response.json()
            action.delays["prompt"] = (time.perf_counter_ns() - start) // 1000

            start = time.perf_counter_ns()
            usage = data.get("usage")
            if isinstance(usage, dict):
                if "prompt_tokens" in usage: action.tokens_in = usage["prompt_tokens"]
                if "completion_tokens" in usage: action.tokens_out = usage["completion_tokens"]

            try:
                message: dict[str, Any] = data["choices"][0]["message"]
            except (KeyError, IndexError, TypeError) as EXC:
                raise self.MalformedResponse(f"Missing \"choices[0].message\" in OpenAI response: {EXC}")

            tool_calls = message.get("tool_calls", list())
            if tool_calls:
                fn = tool_calls[0]["function"]
                skill_name = fn["name"]
                raw_args = fn.get("arguments", {})
                try:
                    skill_args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                except json.JSONDecodeError as EXC:
                    raise self.MalformedResponse(f"Invalid JSON in tool_calls arguments: {EXC}")
            else:
                body = str.strip(message.get("content") or "")
                if "```" in body:
                    parts = body.split("```")
                    if len(parts) < 2:
                        raise self.MalformedResponse("Malformed fenced JSON in OpenAI response.")
                    body = parts[1].removeprefix("json").strip()

                j_start, j_end = body.find("{"), body.rfind("}")
                if (j_start == -1) or (j_start >= j_end):
                    raise self.EmptyResponse("No JSON object found in OpenAI response.")
                try:
                    parsed: dict[str, Any] = json.loads(body[j_start : j_end + 1])
                except json.JSONDecodeError as EXC:
                    raise self.MalformedResponse(f"Invalid JSON object in OpenAI response: {EXC}")
                if not isinstance(parsed, dict):
                    raise self.MalformedResponse("Parsed OpenAI content is not a dict.")
                skill_name = parsed.get("name") or parsed.get("tool")
                if skill_name is None:
                    raise self.EmptyResponse("No skill name found in OpenAI response.")
                skill_args = parsed.get("arguments") or parsed.get("args") or {}

            if skill_name not in self.skills:
                raise self.UnknownSkill(f"Unknown skill \"{skill_name}\" returned by OpenAI.")

            action.skill = self.skills[skill_name]
            action.args = dict(skill_args) if isinstance(skill_args, dict) else {}
            action.delays["parse"] = (time.perf_counter_ns() - start) // 1000
            action.success = True

        except (ClientError, TimeoutError) as EXC:
            wrapped = self.ConnectionError(f"{type(EXC).__name__}: {EXC}")
            if action.error is None: action.error = wrapped
            if action.success is None: action.success = False
            print(f"[OpenAI:{self.id}] connection error: {wrapped}")
            if self.client is not None and not self.client.closed:
                await self.client.close()

        except Exception as EXC:
            if action.error is None: action.error = EXC
            if action.success is None: action.success = False
            print(f"[OpenAI:{self.id}] decide failed: {type(EXC).__name__}: {EXC}")

        return action