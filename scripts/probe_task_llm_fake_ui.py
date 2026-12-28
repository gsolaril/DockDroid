#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
# This is: "`scripts/probe_task_llm_fake_ui.py`"
from __future__ import annotations

import asyncio
from configparser import ConfigParser
from getpass import getpass

from src.brains.llm import OpenAIBrain
from src.interfaces.base_ui import FakeUI
from src.models.internal import DONE, Skill
from src.models.task import Task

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

SYS_PROMPT = """
You are a highly experienced job counselor looking for my next professional
opportunity on my behalf. Use the given skills on each situation to manipulate
the FakeUIApp, navigating over the available jobs and choosing the most fitting
according to my CV and profile. Then follow the steps to fill the application
form. When you are completely done, call the "done" skill with a concise summary.
""".strip()

USR_PROMPT = """
Start from the jobs' screen and apply to any job related to quant development
using a short markdown CV tailored for a Python/C++ quant developer, and finish
by calling "done".
""".strip()
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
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
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def _build_skills() -> dict[str, Skill]:
    """Expose FakeUI skills plus universal DONE."""
    skills: dict[str, Skill] = {s.name: s for s in FakeUI.SKILLS}
    skills[DONE.name] = DONE
    return skills
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def _print_report(task: Task, ui: FakeUI) -> None:
    print("\n" + "=" * 80)
    print(f"Task:       {task.alias}")
    print(f"Success:    {task.success}")
    print(f"Error:      {None if task.error is None else f'[{type(task.error).__name__}] {task.error}'}")
    print(f"Summary:    {task.summary}")
    print(f"Applied:    {list(ui.applied.keys())}")
    print(f"Calls:      {task.calls} | Errors: {task.errors}")
    print(f"Tokens:     in={task.tokens_in}, out={task.tokens_out}")
    print(f"Delay:      {task.delay} us | Duration: {task.duration} us")
    print("\nHistory:")
    for step in task.history:
        status = "OK" if step.success else "ERR"
        err = f" | error=[{type(step.error).__name__}] {step.error}" if step.error else ""
        print(f"  [{status}] {step.prompt}{err}")
    print("=" * 80)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
async def main() -> None:
    model = _pick_model()
    api_key = getpass("NVIDIA API Key (hidden): ").strip()
    if not api_key:
        if not API_KEY: raise ValueError("API key cannot be empty.")
        else: api_key = API_KEY; print("Test API key chosen by default")

    brain = OpenAIBrain(
        id = "probe_openai",
        skills = _build_skills(),
        url = NVIDIA_URL,
        model = model,
        api_key = api_key,
        max_tokens = 1024,
        timeout = 60,
    )
    ui = FakeUI(id = "probe_fake_ui", user = "dev@dockdroid.io", password = "secret")
    task = Task(
        alias = "apply_QD1024",
        sysprompt = SYS_PROMPT,
        usrprompt = USR_PROMPT,
        check = lambda iface: "QD1024" in getattr(iface, "applied", {}),
        retries = 5,
    )

    print("\n=== Running Task: OpenAIBrain <-> FakeUI ===")
    await task.run(brain = brain, interface = ui)
    _print_report(task, ui)
    if brain.client is not None and not brain.client.closed:
        await brain.client.close()
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
if __name__ == "__main__": asyncio.run(main())