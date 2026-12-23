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
    - skills: `list[Skill]` = Skills that harness exposes for brain to interact with interface.
    - model: `str` = The provider's model name.
    Attributes:
    - client: `Client` = The Anthropic Client instance that wraps API endpoints.
    """
    model: str = field(init = True)
    client: Client = field(init = True)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self, skills: list[Skill], model: str,
            api_key: str = None, max_tokens: int = 512,
            timeout: int = 60):
        """
        The same one-decision interface, answered by an Anthropic-API-compatible model.
        Inputs:
        - skills: `list[Skill]` = Skills that harness exposes for brain to interact with interface.
        - model: `str` = The provider's model name.
        - api_key: `str` = The API key of our Anthropic-compatible subscription.
        - max_tokens: `int`: The limit for the context window, in tokens.
        - timeout: `int`: The request timeout in seconds.
        """
        self.model = model
        self.client = Client(api_key = api_key)
        self.max_tokens = max_tokens
        self.timeout = timeout
        super().__init__(skills = skills)

        self.schema = list()
        for skill in self.skills:
            self.schema.append({
                "name": skill.name, "description": skill.description,
                "input_schema": {"type": skill.input_type.__name__,
                    "properties": skill.properties,
                    "required": skill.required}})

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def decide(self, prompt_ctx: str, prompt_act: str,
                state: State, history: list[Step]) -> Action:

        prompt = self._prompt_current(state, prompt_act, history)
        message = {"role": "user", "content": prompt}
        start = time.perf_counter_ns()
        resp: Message = await self.client.messages.create(model = self.model,
              system = prompt_ctx, tools = self.schema, messages = [message],
              tool_choice = {"type": "any"}, max_tokens = self.max_tokens,
              timeout = self.timeout)
        delay_req = (time.perf_counter_ns() - start) // 1000

        response = None
        start = time.perf_counter_ns()
        for block in resp.content:
            if (block.type != "tool_use"): continue
            response = {"skill": block.name, **block.input,
                "tokens_ctx": resp.usage.input_tokens,
                "tokens_act": resp.usage.output_tokens}
            break
        delay_prs = (time.perf_counter_ns() - start) // 1000

        assert response is not None, "No skill found in Anthropic response."
        response["delays"] = {"request": delay_req, "parse": delay_prs}
        return Action.from_response(response, self.skills)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class OpenAI(BaseBrain):
    """
    Brain linking to an LLM server that's compatible with OpenAI API V1. Can be
    cloud-hosted or self-hosted, as long as it's reachable.
    Inputs:
    - skills: `list[Skill]` = Skills that harness exposes for brain to interact with interface.
    - url: `str` = The API URL, ending in "`/v1`".
    - model: the name the server was started with.
    """
    url: str = field(init = True)
    model: str = field(init = True)

    ENDPOINTS: ClassVar[dict[str, str]] = dict(
        chat = "chat/completions"
    )

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self, skills: list[Skill], url: str, model: str,
        api_key: str = None, max_tokens: int = 512, timeout: int = 60):
        """
        The same one-decision interface, answered by an OpenAI-API-compatible model.
        Inputs:
        - skills: `list[Skill]` = Skills that harness exposes for brain to interact with interface.
        - url: `str` = The provider's URL. Has to end in "`/v1`"
        - model: `str` = The provider's model name.
        - api_key: `str` = The API key of our OpenAI-compatible subscription.
        - max_tokens: `int`: The limit for the context window, in tokens.
        - timeout: `int`: The request timeout in seconds.
        """
        self.url, self.model = url.rstrip("/"), model
        self.session_args = {"timeout": ClientTimeout(timeout)}
        self.session_args["headers"] = {"Content-Type": "application/json"}
        if api_key: self.session_args["headers"]["Authorization"] = f"Bearer {api_key}"
        self.max_tokens = max_tokens
        super().__init__(skills = skills)
        self.client: ClientSession = None
        
        self.schema = list()
        for skill in self.skills:
            self.schema.append({"type": "function", "function": {
                "name": skill.name, "description": skill.description,
                "parameters": {"type": skill.input_type.__name__,
                    "properties": skill.properties,
                    "required": skill.required}}})
                
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def decide(self, prompt_ctx: str, prompt_act: str,
                state: State, history: list[Step]) -> Action:

        if self.client is None or self.client.closed:
            url = self.url + self.ENDPOINTS["chat"]
            self.client = ClientSession(url, **self.session_args)

        start = time.perf_counter_ns()
        prompt = self._prompt_current(state, prompt_act, history)
        messages = {"model": self.model, "tools": self.schema,
            "max_tokens": self.max_tokens, "temperature": 0,
            "tool_choice": "auto", "content": [
                {"role": "system", "content": prompt_ctx},
                {"role": "user", "content": prompt}]}
        try:
            response: ClientResponse = None
            async with self.client.post(json = messages) as response:
                try: payload: dict = await response.json()["choices"][0]["message"]
                except Exception as EXC: pass
        except Exception as EXC:
            self.client.close()

        delay_req = (time.perf_counter_ns() - start) // 1000

        start = time.perf_counter_ns()
        functions = payload.get("tool_calls", list())
        if functions:
            parsed: str = functions[0]["function"]
            if not isinstance(parsed): parsed = json.loads(parsed)
            # TODO: verify with real API responses...
            parsed = {"skill": parsed["name"], "args": parsed["args"],
                    "tokens_ctx": parsed[""], "tokens_act": parsed[""]}
        else:
            body = str.strip(payload["content"])
            if "```" in body:
                parts = body.split("```")
                assert (len(parts) >= 2)
                body = parts[1].removeprefix("json")

            start, end = body.find("{"), body.rfind("}")
            assert (start != -1) and (start < end)
            parsed: dict = json.loads(body[start : end + 1])
            assert isinstance(response, dict) and ("tool" in parsed)
            # TODO: verify with real API responses...
            parsed = {"skill": parsed["name"], "args": parsed["args"],
                    "tokens_ctx": parsed[""], "tokens_act": parsed[""]}

        delay_prs = (time.perf_counter_ns() - start) // 1000

        parsed["delays"] = {"request": delay_req, "parse": delay_prs}
        return Action.from_response(parsed, self.skills)
