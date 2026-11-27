"""A self-hosted model, spoken to over the OpenAI chat-completions shape.

vLLM is the reference server: it serves the same `/v1/chat/completions` a
hosted provider does, so this brain needs no provider SDK, only one POST per
step. The key it sends comes from `Secrets`, never from this file.

Two protocols are supported because a self-hosted server may not have a
function-call parser wired into its chat template: native `tool_calls` when the
server accepts a tool list, and one bare JSON object in the message text when
it does not. The first rejection switches the brain to the second for the rest
of the run, instead of failing every step with the same 400.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from ..harness.render import Render
from ..harness.tools import SYSTEM
from ..models.interfaces import BaseBrain
from ..models.task_result import Step
from ..utils import Log


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class QwenError(RuntimeError):
    """
    A model call that never produced a reply.

    Inputs:
    - message: what went wrong, worded so it can be logged as it is.
    - status: the HTTP status, or None when the request never left.
    Intent:
    - the status is kept because a 400 means "stop sending the tool list"
      while a 503 means "the GPU is busy", and the two call for different
      reactions.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(self, message: str, status: int | None = None) -> None:
        """
        Keep the status alongside the message.

        Inputs:
        - message: the text of the failure.
        - status: the HTTP status, when there was one.
        """

        super().__init__(message)
        self.status = status


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class QwenBrain(BaseBrain):
    """
    One chat-completion call per step against a self-hosted server.

    Inputs:
    - base_url: the OpenAI-compatible root, ending in `/v1`.
    - model: the name the server was started with.
    - api_key: the key the server expects, or None for an open endpoint.
    - timeout: seconds before one call is abandoned; a 27B model on a
      single GPU can take far longer than an HTTP default allows.
    Outputs:
    - `decide()`: one action, plus the usage the server reported.
    - `complete()`: plain text, for the probe script.
    Intent:
    - own hardware and own key: the same seam as a hosted brain, so a
      baseline costs GPU time instead of an invoice.
    """

    MAX_TOKENS = 512

    PROTOCOL = (
        "Reply with one JSON object and nothing else: no prose, no fence.\n"
        'Example: {"tool": "tap", "element": "nav_jobs"}\n'
        "The verbs and their arguments are:"
    )

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000/v1",
        model: str = "qwen3-27b",
        api_key: str | None = None,
        timeout: float = 300.0,
    ) -> None:
        """
        Remember the endpoint, the model name and the key.

        Inputs:
        - base_url: the OpenAI-compatible root.
        - model: the served model name.
        - api_key: the bearer token, or None.
        - timeout: seconds per call.
        """

        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout = timeout
        # Cleared for good the first time the server refuses a tool list.
        self.native = True

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def decide(
        self,
        goal: str,
        observation: str,
        history: list[Step],
        tools: list[dict[str, Any]],
    ) -> tuple[dict[str, Any], dict[str, int]]:
        """
        Ask the server for one action.

        Inputs:
        - goal: the task text, sent unchanged.
        - observation: the rendered current screen.
        - history: the steps already taken, rendered as text.
        - tools: the tool schema, forwarded as the server's function list.
        Outputs:
        - the chosen action, and the usage the server reported.
        - `{"tool": "__invalid__"}` when the reply carried no usable call,
          which the loop records as a refusal rather than a success.
        """

        try:
            reply = self.ask(goal, observation, history, tools)
        except QwenError as exc:
            if not (self.native) or (exc.status not in (400, 422)):
                raise
            Log.warning(
                f"[qwen] server rejected the tool list ({exc.status}); "
                "switching to one JSON object in the text"
            )
            self.native = False
            reply = self.ask(goal, observation, history, tools)

        message = ((reply.get("choices") or [{}])[0] or {}).get("message")
        action = self.read(message or {})
        usage = self.usage(reply)
        Log.debug(
            f"[qwen] {action} "
            f"({usage['prompt_tokens']} + {usage['completion_tokens']} tokens)"
        )

        return action, usage

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def complete(self, prompt: str) -> tuple[str, dict[str, int]]:
        """
        Ask one plain question, with no tools and no phone.

        Inputs:
        - prompt: the user message, sent unchanged.
        Outputs:
        - the reply text, and the usage the server reported.
        Intent:
        - the probe script needs to reach the model without pretending to be
          an agent; this is the same POST with the tool list left out.
        """

        reply = self.post(
            {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": self.MAX_TOKENS,
                "temperature": 0,
            }
        )
        message = ((reply.get("choices") or [{}])[0] or {}).get("message") or {}
        return str(message.get("content") or ""), self.usage(reply)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def ask(
        self,
        goal: str,
        observation: str,
        history: list[Step],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Build one request for the current step and POST it.

        Inputs:
        - goal, observation, history: the three pieces of the prompt.
        - tools: the schema, sent only in native mode.
        Outputs:
        - the decoded reply body.
        """

        # Greedy decoding: a harness wants the same answer twice, and the
        # server's default temperature is a coin flip.
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": self.messages(goal, observation, history, tools),
            "max_tokens": self.MAX_TOKENS,
            "temperature": 0,
        }
        if (self.native) and (tools):
            payload["tools"] = self.schema(tools)
            payload["tool_choice"] = "auto"

        return self.post(payload)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def messages(
        self,
        goal: str,
        observation: str,
        history: list[Step],
        tools: list[dict[str, Any]],
    ) -> list[dict[str, str]]:
        """
        Assemble the two messages one step consists of.

        Inputs:
        - goal, observation, history: the three pieces of the prompt.
        - tools: the schema, listed in words when native calling is off.
        Outputs:
        - the system message and the user message.
        Intent:
        - the text fallback has to describe the verbs, because without a
          tool list the model has never seen them.
        """

        system = SYSTEM
        if not (self.native):
            system = f"{SYSTEM}\n\n{self.PROTOCOL}\n{self.describe(tools)}"

        user = (
            f"GOAL: {goal}\n\n"
            f"HISTORY (already done, do not repeat):\n{Render.history(history)}\n\n"
            f"CURRENT SCREEN:\n{observation}\n\n"
            "Choose the single next action."
        )
        return [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def describe(cls, tools: list[dict[str, Any]]) -> str:
        """
        Render the verbs as one line each.

        Inputs:
        - tools: the harness schema.
        Outputs:
        - one `- name: description` line per verb.
        """

        return "\n".join(f'- {t["name"]}: {t["description"]}' for t in tools)

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def schema(cls, tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        Convert the harness schema to the OpenAI function shape.

        Inputs:
        - tools: the harness schema, whose arguments live in `input_schema`.
        Outputs:
        - the same verbs as `{"type": "function", "function": {...}}`.
        """

        return [
            {
                "type": "function",
                "function": {
                    "name": t["name"],
                    "description": t["description"],
                    "parameters": t["input_schema"],
                },
            }
            for t in tools
        ]

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def usage(cls, reply: dict[str, Any]) -> dict[str, int]:
        """
        Read the token counts out of a reply.

        Inputs:
        - reply: the decoded response body.
        Outputs:
        - `prompt_tokens` and `completion_tokens`, zero when absent.
        Intent:
        - a zero makes the loop fall back to its character estimate, which is
          honest about a server that did not report usage.
        """

        usage = reply.get("usage") or {}
        return {
            "prompt_tokens": int(usage.get("prompt_tokens") or 0),
            "completion_tokens": int(usage.get("completion_tokens") or 0),
        }

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def read(cls, message: dict[str, Any]) -> dict[str, Any]:
        """
        Turn one reply message into the action dict the loop expects.

        Inputs:
        - message: the `message` object of `choices[0]`.
        Outputs:
        - `{"tool": name, ...arguments}`, or `{"tool": "__invalid__"}`.
        Intent:
        - the loop validates the action, so this only has to hand it a
          request-shaped dict, never to believe it.
        """

        calls = message.get("tool_calls") or []
        if calls:
            function = calls[0].get("function") or {}
            name = function.get("name")
            if name:
                return {"tool": name, **cls.arguments(function.get("arguments"))}

        return cls.parse_text(str(message.get("content") or ""))

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def arguments(cls, raw: Any) -> dict[str, Any]:
        """
        Read the argument object, whichever way the server wrote it.

        Inputs:
        - raw: a JSON string, an object, or nothing.
        Outputs:
        - the object, or an empty dict when it cannot be read.
        """

        if isinstance(raw, dict):
            return raw

        try:
            parsed = json.loads(raw or "{}")
        except (TypeError, ValueError):
            return {}

        return parsed if (isinstance(parsed, dict)) else {}

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def parse_text(cls, text: str) -> dict[str, Any]:
        """
        Recover one action from a model that answered in prose.

        Inputs:
        - text: the assistant content, fenced or plain.
        Outputs:
        - the first JSON object carrying a `tool` key, or an invalid action.
        Intent:
        - a local model wraps its JSON in a fence often enough that stripping
          the fence is cheaper than a retry.
        """

        body = text.strip()
        if "```" in body:
            parts = body.split("```")
            if len(parts) >= 2:
                fenced = parts[1]
                body = fenced.removeprefix("json")

        start, end = body.find("{"), body.rfind("}")
        if (start == -1) or (end <= start):
            return {"tool": "__invalid__"}

        try:
            parsed = json.loads(body[start:end + 1])
        except ValueError:
            return {"tool": "__invalid__"}

        if (not isinstance(parsed, dict)) or ("tool" not in parsed):
            return {"tool": "__invalid__"}

        return parsed

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def post(self, payload: dict[str, Any]) -> dict[str, Any]:
        """
        POST one request to the server and decode the reply.

        Inputs:
        - payload: the chat-completion body.
        Outputs:
        - the decoded reply.
        Intent:
        - every failure is raised as `QwenError` with its status, so the only
          place that knows about httplib lives here.
        """

        url = f"{self.base_url}/chat/completions"
        request = urllib.request.Request(
            url, data = json.dumps(payload).encode("utf-8"), method = "POST"
        )
        request.add_header("Content-Type", "application/json")
        if self.api_key:
            request.add_header("Authorization", f"Bearer {self.api_key}")

        try:
            with urllib.request.urlopen(request, timeout = self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:300]
            raise QwenError(f"POST {url} -> {exc.code}: {detail}", exc.code) from exc
        except urllib.error.URLError as exc:
            raise QwenError(
                f"POST {url} failed: {exc.reason}; is the server running?"
            ) from exc
        except ValueError as exc:
            raise QwenError(f"POST {url} returned no JSON") from exc
