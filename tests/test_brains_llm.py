#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
# This is: "`tests/test_brains_llm.py`"
from __future__ import annotations

import json
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, main
from unittest.mock import AsyncMock, MagicMock

from aiohttp import ClientError

from src.brains.llm import AnthropicBrain, OpenAIBrain
from src.models.internal import Action, DONE, RESET, State
from src.models.external import BaseBrain
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ConcreteState(State):
    """Concrete implementation of State for testing."""
    view: str = "home"
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str:
        return f"State({self.view})"
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def _mock_aiohttp_session(json_data: dict | None = None,
  side_effect: Exception | None = None, status: int = 200,
  text_data: str = "") -> MagicMock:
    """Build a mock aiohttp ClientSession supporting async context manager post()."""
    resp = MagicMock()
    resp.status = status
    resp.json = AsyncMock(return_value = json_data)
    resp.text = AsyncMock(return_value = text_data)

    post_cm = MagicMock()
    if side_effect is not None:
        post_cm.__aenter__ = AsyncMock(side_effect = side_effect)
    else:
        post_cm.__aenter__ = AsyncMock(return_value = resp)
    post_cm.__aexit__ = AsyncMock(return_value = False)

    session = MagicMock()
    session.closed = False
    session.post = MagicMock(return_value = post_cm)
    session.close = AsyncMock()
    return session
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestAnthropicBrain(IsolatedAsyncioTestCase):
    """Mock unit tests for Anthropic brain schema and decide() lifecycle."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _make_brain(self) -> AnthropicBrain:
        skills = {"done": DONE, "reset": RESET}
        return AnthropicBrain(id = "anth_1", skills = skills, model = "claude-test", api_key = "fake-key")
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_schema_built_correctly(self) -> None:
        brain = self._make_brain()
        self.assertEqual(len(brain.schema), 2)
        done_schema = next(item for item in brain.schema if item["name"] == "done")
        self.assertEqual(done_schema["input_schema"]["type"], "object")
        self.assertEqual(done_schema["input_schema"]["required"], ["summary"])
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_decide_tool_use_success(self) -> None:
        brain = self._make_brain()
        mock_resp = SimpleNamespace(
            usage = SimpleNamespace(input_tokens = 120, output_tokens = 35),
            content = [
                SimpleNamespace(type = "text", text = "thinking..."),
                SimpleNamespace(type = "tool_use", name = "done", input = {"summary": "all good"}),
            ],
        )
        brain.client.messages.create = AsyncMock(return_value = mock_resp)

        action = await brain.decide(state = ConcreteState(), sysprompt = "Be brief.")
        self.assertIsInstance(action, Action)
        self.assertTrue(action.success)
        self.assertIsNone(action.error)
        self.assertEqual(action.skill, DONE)
        self.assertEqual(action.args, {"summary": "all good"})
        self.assertEqual(action.tokens_in, 120)
        self.assertEqual(action.tokens_out, 35)
        self.assertIn("prompt", action.delays)
        self.assertIn("parse", action.delays)
        self.assertEqual(action.prompt, "done(summary = \"all good\")")
        self.assertEqual(json.loads(action.model_dump_json())["success"], True)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_decide_no_tool_use_returns_failed_action(self) -> None:
        brain = self._make_brain()
        mock_resp = SimpleNamespace(
            usage = SimpleNamespace(input_tokens = 50, output_tokens = 10),
            content = [SimpleNamespace(type = "text", text = "no tool here")],
        )
        brain.client.messages.create = AsyncMock(return_value = mock_resp)

        action = await brain.decide(state = ConcreteState())
        self.assertIsInstance(action, Action)
        self.assertFalse(action.success)
        self.assertIsInstance(action.error, BaseBrain.EmptyResponse)
        self.assertIsNone(action.skill)
        self.assertEqual(action.tokens_in, 50)
        self.assertEqual(action.tokens_out, 10)
        self.assertIn("prompt", action.delays)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_decide_unknown_skill_returns_failed_action(self) -> None:
        brain = self._make_brain()
        mock_resp = SimpleNamespace(
            usage = SimpleNamespace(input_tokens = 10, output_tokens = 5),
            content = [SimpleNamespace(type = "tool_use", name = "nonexistent", input = {})],
        )
        brain.client.messages.create = AsyncMock(return_value = mock_resp)

        action = await brain.decide(state = ConcreteState())
        self.assertFalse(action.success)
        self.assertIsInstance(action.error, BaseBrain.UnknownSkill)
        self.assertIsNone(action.skill)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_decide_api_error_returns_failed_action(self) -> None:
        brain = self._make_brain()
        brain.client.messages.create = AsyncMock(side_effect = RuntimeError("API down"))

        action = await brain.decide(state = ConcreteState())
        self.assertIsInstance(action, Action)
        self.assertFalse(action.success)
        self.assertIsInstance(action.error, RuntimeError)
        self.assertIn("API down", json.loads(action.model_dump_json())["error"])
        self.assertIsNone(action.skill)
        self.assertEqual(action.delays, {})
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestOpenAIBrain(IsolatedAsyncioTestCase):
    """Mock unit tests for OpenAI brain schema and decide() lifecycle."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def _make_brain(self) -> OpenAIBrain:
        skills = {"done": DONE, "reset": RESET}
        return OpenAIBrain(id = "oai_1", skills = skills, url = "http://localhost:8000/v1/", model = "gpt-test")
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_schema_built_correctly(self) -> None:
        brain = self._make_brain()
        self.assertEqual(brain.url, "http://localhost:8000/v1")
        self.assertEqual(len(brain.schema), 2)
        done_schema = next(item for item in brain.schema if item["function"]["name"] == "done")
        self.assertEqual(done_schema["type"], "function")
        self.assertEqual(done_schema["function"]["parameters"]["required"], ["summary"])
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_decide_tool_calls_success(self) -> None:
        brain = self._make_brain()
        payload = {
            "usage": {"prompt_tokens": 80, "completion_tokens": 20},
            "choices": [{
                "message": {
                    "tool_calls": [{
                        "function": {
                            "name": "reset",
                            "arguments": json.dumps({"reason": "retry"}),
                        }
                    }]
                }
            }],
        }
        brain.client = _mock_aiohttp_session(json_data = payload)

        action = await brain.decide(state = ConcreteState(), sysprompt = "System", usrprompt = "Go")
        self.assertTrue(action.success)
        self.assertIsNone(action.error)
        self.assertEqual(action.skill, RESET)
        self.assertEqual(action.args, {"reason": "retry"})
        self.assertEqual(action.tokens_in, 80)
        self.assertEqual(action.tokens_out, 20)
        self.assertIn("prompt", action.delays)
        self.assertIn("parse", action.delays)

        call_args = brain.client.post.call_args
        self.assertEqual(call_args.args[0], "http://localhost:8000/v1/chat/completions")
        self.assertIn("messages", call_args.kwargs["json"])
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_decide_fenced_json_fallback_success(self) -> None:
        brain = self._make_brain()
        fenced = "Here you go:\n```json\n{\"name\": \"done\", \"arguments\": {\"summary\": \"ok\"}}\n```"
        payload = {
            "usage": {"prompt_tokens": 40, "completion_tokens": 15},
            "choices": [{"message": {"content": fenced}}],
        }
        brain.client = _mock_aiohttp_session(json_data = payload)

        action = await brain.decide(state = ConcreteState())
        self.assertTrue(action.success)
        self.assertIsNone(action.error)
        self.assertEqual(action.skill, DONE)
        self.assertEqual(action.args, {"summary": "ok"})
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_decide_http_error_returns_failed_action(self) -> None:
        brain = self._make_brain()
        brain.client = _mock_aiohttp_session(status = 404, text_data = "{\"detail\": \"Not found\"}")

        action = await brain.decide(state = ConcreteState())
        self.assertIsInstance(action, Action)
        self.assertFalse(action.success)
        self.assertIsInstance(action.error, BaseBrain.HTTPError)
        self.assertEqual(action.error.status, 404)
        self.assertIsNone(action.skill)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_decide_connection_error_closes_session(self) -> None:
        brain = self._make_brain()
        session = _mock_aiohttp_session(side_effect = ClientError("connection dropped"))
        brain.client = session

        action = await brain.decide(state = ConcreteState())
        self.assertFalse(action.success)
        self.assertIsInstance(action.error, BaseBrain.ConnectionError)
        self.assertIsNone(action.skill)
        session.close.assert_awaited_once()
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_decide_unknown_skill_returns_failed_action(self) -> None:
        brain = self._make_brain()
        payload = {
            "usage": {"prompt_tokens": 12, "completion_tokens": 4},
            "choices": [{
                "message": {
                    "tool_calls": [{
                        "function": {"name": "missing_skill", "arguments": "{}"}
                    }]
                }
            }],
        }
        brain.client = _mock_aiohttp_session(json_data = payload)

        action = await brain.decide(state = ConcreteState())
        self.assertFalse(action.success)
        self.assertIsInstance(action.error, BaseBrain.UnknownSkill)
        self.assertIsNone(action.skill)
        self.assertEqual(action.tokens_in, 12)
        self.assertEqual(action.tokens_out, 4)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
if (__name__ == "__main__"): main()