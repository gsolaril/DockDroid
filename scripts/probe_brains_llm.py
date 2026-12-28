#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
# This is: "`scripts/probe_brains_llm.py`"
from __future__ import annotations

import asyncio
from configparser import ConfigParser
from getpass import getpass
from typing import Any

from src.brains.llm import OpenAIBrain
from src.models.internal import Action, DONE, RESET, Response, Skill, State, Step

config = ConfigParser()
config.read("./auth.ini")
API_KEY = config.get("TEST", "API_KEY", fallback = "")
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████

NVIDIA_URL = "https://integrate.api.nvidia.com/v1"
NVIDIA_MODELS = [
    ("deepseek-ai/deepseek-v4.1-flash", "DeepSeek V4.1 Flash"),
    ("nvidia/nemotron-3-ultra-550b-a55b", "Nemotron 3 Ultra 550B"),
    ("z-ai/glm-5.3-flash", "GLM 5.3 Flash"),
    ("nvidia/nemotron-3.5-super-vl-120b-a12b", "Nemotron 3.5 Super VL 120B"),
    ("mistralai/mistral-large-4-1t-a52b", "Mistral Large 4"),
]

TYPE_TEXT = Skill(
    name = "type_text",
    description = "Replace or append contents of a text input field.",
    input_type = "object",
    properties = {
        "element": {"required": True, "type": "string",
            "description": "ID or CSS selector of the text field."},
        "text": {"required": True, "type": "string",
            "description": "Text to type into the field."},
        "clear_first": {"required": False, "type": "boolean",
            "description": "Whether to clear existing text before typing."},
    },
)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class DemoState(State):
    """Minimal concrete State for live LLM testing."""
    view: str = "task_completed"
    detail: str = "All requested items are saved."
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str:
        return f"Current screen: {self.view}. {self.detail}"
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class DemoResponse(Response):
    """Minimal concrete Response for history rendering."""
    status: str = "ok"
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str:
        return f"Response({self.status})"
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class DemoAction(Action):
    """Minimal concrete Action for history rendering."""
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str:
        name = self.skill.name if self.skill else "None"
        return f"Action({name}, {self.args})"
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def _pick_model() -> str:
    print("Select an NVIDIA Build model:")
    for idx, (model_id, label) in enumerate(NVIDIA_MODELS, start = 1):
        print(f"  {idx}) {label} ({model_id})")
    raw = input("Choice [4 = Nemotron 3.5 Super VL] or custom model id: ").strip()
    if not raw: return NVIDIA_MODELS[3][0]
    if raw.isdigit() and 1 <= int(raw) <= len(NVIDIA_MODELS):
        return NVIDIA_MODELS[int(raw) - 1][0]
    return raw
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
async def _run_case(label: str, brain: OpenAIBrain, state: State, sysprompt: str | None = None,
  usrprompt: str | None = None, history: list[Step] | None = None, expect_success: bool = True,
  expect_skill: str | None = None) -> bool:
    
    print(f"\n=== [{label}] ===")
    action = await brain.decide(state = state, sysprompt = sysprompt, usrprompt = usrprompt, history = history)
    if brain.client is not None and not brain.client.closed: await brain.client.close()
    got_skill = action.skill.name if action.skill else None
    passed = (action.success is expect_success) and (expect_skill is None or got_skill == expect_skill)
    status = "PASS" if passed else "FAIL"
    err = None if action.error is None else f"[{type(action.error).__name__}] {action.error}"
    print(f"Result: {status} | success={action.success} | skill={got_skill} | args={action.args}")
    print(f"Tokens: in={action.tokens_in}, out={action.tokens_out} | delays={action.delays} | error={err}")
    return passed
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
async def main() -> None:
    model = _pick_model()
    api_key = getpass("NVIDIA API Key (hidden): ").strip()
    if not api_key:
        if not API_KEY: raise ValueError("API key cannot be empty.")
        else: api_key = API_KEY; print("Test API key chosen by default")

    skills = {"done": DONE, "reset": RESET, "type_text": TYPE_TEXT}
    sysprompt = "You are a concise agent. Always respond by calling exactly one of the provided tools."

    # Build a fake prior step so history formatting is exercised live
    prev_step = Step(n = 1, source = DemoState(view = "login", detail = "Empty form."))
    prev_step.action = DemoAction(skill = TYPE_TEXT, args = {"element": "#user", "text": "admin"})
    prev_step.response = DemoResponse(status = "Error: session corrupted, please reset state.")

    cases: list[dict[str, Any]] = [
        {
            "label": "1) Happy path -> done",
            "brain": OpenAIBrain(id = "probe_done", skills = skills, url = NVIDIA_URL,
                model = model, api_key = api_key, max_tokens = 1024, timeout = 60),
            "state": DemoState(view = "task_completed", detail = "All requested items are saved."),
            "sysprompt": sysprompt,
            "usrprompt": "The task is already finished. Call the appropriate tool with a short summary.",
            "expect_success": True,
            "expect_skill": "done",
        },
        {
            "label": "2) With history -> reset",
            "brain": OpenAIBrain(id = "probe_reset", skills = skills, url = NVIDIA_URL,
                model = model, api_key = api_key, max_tokens = 1024, timeout = 60),
            "state": DemoState(view = "error_page", detail = "Session corrupted."),
            "sysprompt": sysprompt,
            "usrprompt": "Recover by resetting the state and explaining the reason.",
            "history": [prev_step],
            "expect_success": True,
            "expect_skill": "reset",
        },
        {
            "label": "3) Multi-arg skill -> type_text",
            "brain": OpenAIBrain(id = "probe_type", skills = skills, url = NVIDIA_URL,
                model = model, api_key = api_key, max_tokens = 1024, timeout = 60),
            "state": DemoState(view = "search_page", detail = "Input #search_box is empty."),
            "sysprompt": sysprompt,
            "usrprompt": "Type \"DockDroid\" into #search_box.",
            "expect_success": True,
            "expect_skill": "type_text",
        },
        {
            "label": "4) Forced HTTP 404 -> bad model",
            "brain": OpenAIBrain(id = "probe_404", skills = skills, url = NVIDIA_URL,
                model = "nvidia/this-model-does-not-exist", api_key = api_key,
                max_tokens = 256, timeout = 30),
            "state": DemoState(),
            "sysprompt": sysprompt,
            "usrprompt": "Call done.",
            "expect_success": False,
        },
        {
            "label": "5) Forced HTTP 401 -> bad API key",
            "brain": OpenAIBrain(id = "probe_401", skills = skills, url = NVIDIA_URL,
                model = model, api_key = "nvapi-invalid-key-for-probe",
                max_tokens = 256, timeout = 30),
            "state": DemoState(),
            "sysprompt": sysprompt,
            "usrprompt": "Call done.",
            "expect_success": False,
        },
        {
            "label": "6) Forced connection error -> unreachable URL",
            "brain": OpenAIBrain(id = "probe_conn", skills = skills, url = "http://127.0.0.1:9/v1",
                model = model, api_key = api_key, max_tokens = 256, timeout = 2),
            "state": DemoState(),
            "sysprompt": sysprompt,
            "usrprompt": "Call done.",
            "expect_success": False,
        },
    ]

    results = [await _run_case(**case) for case in cases]
    passed = sum(results)
    print(f"\n--- Summary: {passed}/{len(results)} probe cases passed ---")
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
if __name__ == "__main__": asyncio.run(main())