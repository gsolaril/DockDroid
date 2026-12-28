#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
# This is: "`scripts/probe_interfaces_fake_ui.py`"
from __future__ import annotations

import ast, asyncio, re
from typing import Any

from src.interfaces.base_ui import FakeUI
from src.models.external import BaseBrain
from src.models.internal import Action, DONE, RESET, Skill, Step
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████

SKILLS: dict[str, Skill] = {s.name: s for s in FakeUI.SKILLS}
SKILLS[DONE.name] = DONE
SKILLS[RESET.name] = RESET

CALL_RE = re.compile(r"^\s*([a-zA-Z_]\w*)\s*\((.*)\)\s*$")
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def _parse_action(raw: str) -> Action:
    """
    Parse a compact action string such as:
      - tap(id = "nav_jobs")
      - type(id = "form_cv", text = "# My CV")
      - press(key = "back")
      - done(summary = "All set")
    """
    match = CALL_RE.match(raw)
    if not match:
        raise ValueError("Expected format: skill(arg = \"val\", ...)")

    skill_name, raw_args = match.group(1), match.group(2).strip()
    skill = SKILLS.get(skill_name)
    if skill is None:
        # Build a placeholder Skill so FakeUI.perform can return UnknownSkill
        skill = Skill(name = skill_name, description = "unknown",
            input_type = "object", properties = {})

    args: dict[str, Any] = {}
    if raw_args:
        tree = ast.parse(f"f({raw_args})", mode = "eval")
        call = tree.body
        if not isinstance(call, ast.Call) or call.args:
            raise ValueError("Use keyword arguments only: arg = \"val\"")
        for kw in call.keywords:
            if kw.arg is None:
                raise ValueError("Unpacking (**kwargs) is not supported.")
            args[kw.arg] = ast.literal_eval(kw.value)

    return Action(skill = skill, args = args)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
def _print_help() -> None:
    print("Available skills:")
    for name, skill in SKILLS.items():
        props = ", ".join(skill.properties.keys())
        print(f"  - {name}({props}): {skill.description}")
    print("Special commands: help | reset | quit | exit")
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
async def main() -> None:
    ui = FakeUI(id = "probe_ui", user = "dev@dockdroid.io", password = "secret")
    objective = """
    You are a highly experienced job counselor looking for my next professional
    opportunity on my behalf. Use the given skills on each situation to manipulate
    the FakeUIApp, navigating over the available jobs and choosing the most fitting
    according to my CV and profile. Then follow the steps to fill the application
    form. Apply to as many jobs as possible. Good luck.
    """
    state = await ui.reset()
    history: list[Step] = []

    print("\n=== Interactive FakeUI Probe ===")
    _print_help()

    while True:
        print("\n" + "=" * 80)
        print(BaseBrain._prompt_current(state = state, prompt = objective, history = history))
        try: raw = input("\nNext action > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting probe."); break
        if not raw: continue
        if raw.lower() in {"quit", "exit"}:
            print("Exiting probe.")
            break
        if raw.lower() == "help":
            _print_help()
            continue

        try:
            action = _parse_action(raw)
        except Exception as exc:
            print(f"[ParseError] {type(exc).__name__}: {exc}")
            continue

        if action.skill == DONE:
            print(f"\n[DONE] {action.prompt}")
            break
        if action.skill == RESET:
            state = await ui.reset()
            history.clear()
            print(f"\n[RESET] {action.prompt}")
            continue

        step = Step(n = len(history) + 1, source = state)
        step.action = action
        response = await ui.perform(action)
        step.response = response
        state = await ui.observe()
        step.result = state
        history.append(step)

        err = None if response.error is None else f"[{type(response.error).__name__}] {response.error}"
        print(f"\n-> Action:   {action.prompt}")
        print(f"-> Response: {response.prompt} | success={response.success} | error={err}")
        print(f"-> Delays:   {step.delays} (total={step.delay} us)")
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
if (__name__ == "__main__"): asyncio.run(main())