#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
# This is: "`scripts/probe_brains_llm.py`"
from __future__ import annotations

import asyncio
from configparser import ConfigParser
from getpass import getpass

from src.brains.llm import OpenAIBrain
from src.models.internal import DONE, RESET, State

config = ConfigParser()
config.read("./auth.ini")
API_KEY = config["TEST"]["API_KEY"]
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
NVIDIA_URL = "https://integrate.api.nvidia.com/v1"
NVIDIA_MODELS = [
    ("deepseek-ai/deepseek-v4.1-flash", "DeepSeek V4.1 Flash"),
    ("nvidia/nemotron-3-ultra-550b-a55b", "Nemotron 3 Ultra 550B"),
    ("z-ai/glm-5.3-flash", "GLM 5.3 Flash"),
    ("nvidia/nemotron-3.5-super-vl-120b-a12b", "Nemotron 3.5 Super VL 120B"),
    ("mistralai/mistral-large-4-1t-a52b", "Mistral Large 4"),
]
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class DemoState(State):
    """Minimal concrete State for live LLM testing."""
    view: str = "task_completed"
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str:
        return f"Current screen: {self.view}. All requested items are saved."
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def _pick_model() -> str:
    print("Select an NVIDIA Build model:")
    for idx, (model_id, label) in enumerate(NVIDIA_MODELS, start = 1):
        print(f"  {idx}) {label} ({model_id})")
    raw = input("Choice [2 = Nemotron 3 Ultra] or custom model id: ").strip()
    if not raw: return NVIDIA_MODELS[1][0]
    if raw.isdigit() and 1 <= int(raw) <= len(NVIDIA_MODELS):
        return NVIDIA_MODELS[int(raw) - 1][0]
    return raw
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
async def main() -> None:
    model = _pick_model()
    api_key = getpass("NVIDIA API Key (hidden): ").strip()
    if not api_key:
        if not API_KEY: raise ValueError("API key cannot be empty.")
        else: api_key = API_KEY; print("Test API key chosen by default")

    brain = OpenAIBrain(
        id = "live_nvidia",
        skills = {"done": DONE, "reset": RESET},
        url = NVIDIA_URL,
        model = model,
        api_key = api_key,
        max_tokens = 1024,
        timeout = 60,
    )

    state = DemoState()
    sysprompt = "You are a concise agent. Always respond by calling one of the provided tools."
    usrprompt = "The task is already finished. Call the appropriate tool with a short summary."

    print(f"\nSending request to \"{model}\"...")
    action = await brain.decide(state = state, sysprompt = sysprompt, usrprompt = usrprompt)

    print("\n--- Returned Action ---")
    print(action.prompt)

    if brain.client is not None and not brain.client.closed:
        await brain.client.close()
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
if __name__ == "__main__": asyncio.run(main())