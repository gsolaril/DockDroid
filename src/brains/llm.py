#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
from __future__ import annotations

import asyncio, json, time
from typing import Any, ClassVar
from aiohttp import ClientSession
from aiohttp import ClientTimeout
from aiohttp import ClientResponse
from anthropic import AsyncAnthropic as Client
from anthropic.types import Message
from ..models.internal import *
from ..models.external import *
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄
@dataclass#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class Anthropic(BaseBrain):
    """
    The same one-decision interface, answered by an Anthropic-API-compatible model.
    Inputs:
    - id: str = Internal identifier for this `Brain` instance within the system.
    - skills: `list[Skill]` = Skills that harness exposes for brain to interact with interface.
    - model: `str` = The provider's model name.
    Attributes:
    - client: `Client` = The Anthropic Client instance that wraps API endpoints.
    """
    model: str = field(init = True)
    client: Client = field(init = True)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self, id: str, skills: list[Skill], model: str,
                    api_key: str = None, max_tokens: int = 512,
                    timeout: int = 60):
        """
        The same one-decision interface, answered by an Anthropic-API-compatible model.
        Inputs:
        - id: str = Internal identifier for this `Brain` instance within the system.
        - skills: `list[Skill]` = Skills that harness exposes for brain to interact with interface.
        - model: `str` = The provider's model name.
        - api_key: `str` = The API key of our Anthropic-compatible subscription.
        - max_tokens: `int`: The limit for the context window, in tokens.
        - timeout: `int`: The request timeout in seconds.
        """
        super().__init__(id = id, skills = skills)
        self.client = Client(api_key = api_key)
        self.model = model
        self.timeout = timeout
        self.max_tokens = max_tokens

        self.schema = list()
        for skill in skills:
            properties = skill.properties.copy()
            required = properties.pop("required")
            self.schema.append({
                "name": skill.name, "description": skill.description,
                "input_schema": {"type": skill.input_type.__name__,
                    "properties": properties, "required": required}})

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def decide(self, state: State, sysprompt: str = None,
             usrprompt: str = None, history: list[Step] = None) -> Action:

        usrprompt = self._prompt_current(state, usrprompt, history)
        message = {"role": "user", "content": usrprompt}
        start = time.perf_counter_ns()
        args = {"model": self.model, "tools": self.schema,
            "messages": [message], "tool_choice": {"type": "any"}, 
            "max_tokens": self.max_tokens, "timeout": self.timeout}
        if sysprompt: args["system"] = sysprompt
        resp: Message = await self.client.messages.create(**args)
        delay_ppt = (time.perf_counter_ns() - start) // 1000

        response = None
        start = time.perf_counter_ns()
        for block in resp.content:
            if (block.type != "tool_use"): continue
            response = {"skill": block.name, **block.input,
                "tokens_in": resp.usage.input_tokens,
                "tokens_out": resp.usage.output_tokens}
            break
        delay_prs = (time.perf_counter_ns() - start) // 1000

        assert response is not None, "No skill found in Anthropic response."
        response["delays"] = {"prompt": delay_ppt, "parse": delay_prs}
        return Action.from_response(response, self.skills)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class OpenAI(BaseBrain):
    """
    Brain linking to an LLM server that's compatible with OpenAI API V1. Can be
    cloud-hosted or self-hosted, as long as it's reachable.
    Inputs:
    - id: str = Internal identifier for this `Brain` instance within the system.
    - skills: `list[Skill]` = Skills that harness exposes for brain to interact with interface.
    - url: `str` = The API URL, ending in "`/v1`".
    - model: the name the server was started with.
    """
    url: str = field(init = True)
    model: str = field(init = True)

    ENDPOINTS: ClassVar[dict[str, str]] = {"chat": "chat/completions"}
    HEADERS: ClassVar[dict[str, str]] = {"Content-Type": "application/json"}

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self, id: str, skills: list[Skill], url: str, model: str,
              api_key: str = None, max_tokens: int = 512, timeout: int = 60):
        """
        The same one-decision interface, answered by an OpenAI-API-compatible model.
        Inputs:
        - id: str = Internal identifier for this `Brain` instance within the system.
        - skills: `list[Skill]` = Skills that harness exposes for brain to interact with interface.
        - url: `str` = The provider's URL. Has to end in "`/v1`"
        - model: `str` = The provider's model name.
        - api_key: `str` = The API key of our OpenAI-compatible subscription.
        - max_tokens: `int`: The limit for the context window, in tokens.
        - timeout: `int`: The request timeout in seconds.
        """
        self.url, self.model = url.rstrip("/"), model
        self.session_args = {"headers": self.HEADERS.copy()}
        self.session_args["timeout"] = ClientTimeout(timeout)
        if api_key: self.session_args["headers"]["Authorization"] = f"Bearer {api_key}"
        self.max_tokens = max_tokens
        super().__init__(id = id, skills = skills)
        self.client: ClientSession = None
        
        self.schema = list()
        for skill in skills:
            properties = skill.properties.copy()
            required = properties.pop("required")
            self.schema.append({"type": "function", "function": {
                "name": skill.name, "description": skill.description,
                "parameters": {"type": skill.input_type.__name__,
                    "properties": properties, "required": required}}})
                
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def decide(self, state: State, sysprompt: str = None,
             usrprompt: str = None, history: list[Step] = None) -> Action:

        if self.client is None or self.client.closed:
            url = self.url + self.ENDPOINTS["chat"]
            self.client = ClientSession(url, **self.session_args)

        messages = list()
        start = time.perf_counter_ns()
        usrprompt = self._prompt_current(state, usrprompt, history)
        payload = {"model": self.model, "tools": self.schema, "content": messages,
            "max_tokens": self.max_tokens, "tool_choice": "auto", "temperature": 0}
        if sysprompt: messages.append({"role": "system", "content": sysprompt})
        if usrprompt: messages.append({"role": "user", "content": usrprompt})
        
        try:
            response: ClientResponse = None
            async with self.client.post(json = payload) as response:
                try: payload = await response.json()
                except Exception as EXC: pass
        except Exception as EXC:
            self.client.close()

        delay_ppt = (time.perf_counter_ns() - start) // 1000

        start = time.perf_counter_ns()
        tokens_in = payload["usage"]["prompt_tokens"]
        tokens_out = payload["usage"]["completion_tokens"]
        payload: dict = payload["choices"][0]["message"]
        functions = payload.get("tool_calls", list())
        if functions:
            parsed: str = functions[0]["function"]
            # TODO: verify with real API responses...
            if not isinstance(parsed, dict):
                parsed = json.loads(parsed)
        else:
            body = str.strip(payload["content"])
            if "```" in body:
                parts = body.split("```")
                assert (len(parts) >= 2)
                body = parts[1].removeprefix("json")

            # TODO: verify with real API responses...
            start, end = body.find("{"), body.rfind("}")
            assert (start != -1) and (start < end)
            parsed: dict = json.loads(body[start : end + 1])
            assert isinstance(response, dict) and ("tool" in parsed)

        delay_prs = (time.perf_counter_ns() - start) // 1000
        parsed = {"skill": parsed["name"], "args": parsed["args"],
                "tokens_in": tokens_in, "tokens_out": tokens_out,
                "delays": {"prompt": delay_ppt, "parse": delay_prs}}
        return Action.from_response(parsed, self.skills)
