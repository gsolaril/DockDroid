#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
# This is: "`tests/test_models_external.py`"
from __future__ import annotations

import json
from collections import OrderedDict
from unittest import IsolatedAsyncioTestCase, TestCase, main

from src.models.internal import Action, DONE, RESET, Response, State, Step, TAB
from src.models.external import BaseBrain, BaseInterface, FakeScriptedBrain
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ConcreteState(State):
    """Concrete implementation of State for testing."""
    view: str = "default_view"
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str: return f"State({self.view})"
    def __repr__(self) -> str: return self.prompt
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ConcreteResponse(Response):
    """Concrete implementation of Response for testing."""
    status: str = "ok"
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str: return f"Response({self.status})"
    def __repr__(self) -> str: return self.prompt
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ConcreteAction(Action):
    """Concrete implementation of Action for testing."""
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str:
        skill_name = self.skill.name if self.skill else "None"
        return f"Action({skill_name}, {self.args})"
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class DummyInterface(BaseInterface):
    """Minimal concrete BaseInterface for testing."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def reset(self) -> State:
        return ConcreteState(view = "root")
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def observe(self) -> State:
        return ConcreteState(view = "current")
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def perform(self, action: Action) -> Response:
        return ConcreteResponse(status = "performed")
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestBaseBrain(TestCase):
    """Tests for BaseBrain abstract contract and prompt rendering helpers."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_base_brain_is_abstract(self) -> None:
        with self.assertRaises(TypeError):
            BaseBrain(id = "b1", skills = {"done": DONE}) # type: ignore[abstract]
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_prompt_steps_empty_and_filled(self) -> None:
        self.assertEqual(BaseBrain._prompt_steps(None), "Nothing done yet.")
        self.assertEqual(BaseBrain._prompt_steps([]), "Nothing done yet.")

        step = Step(n = 1, source = ConcreteState(view = "home"))
        step.action = ConcreteAction(skill = DONE, args = {"summary": "ok"})
        step.response = ConcreteResponse(status = "ok")

        rendered = BaseBrain._prompt_steps([step])
        expected = f" - 1) Action: \"{step.action.prompt}\" ==> Response: \"{step.response.prompt}\""
        self.assertEqual(rendered, expected)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_prompt_current_default_and_custom(self) -> None:
        state = ConcreteState(view = "login")
        default_rendered = BaseBrain._prompt_current(state = state)
        self.assertIn("Use your best criteria and act at will.", default_rendered)
        self.assertIn("Nothing done yet.", default_rendered)
        self.assertIn("State(login)", default_rendered)

        custom_rendered = BaseBrain._prompt_current(
            state = state,
            prompt = "Sign in to the dashboard.",
            history = [],
        )
        self.assertIn("Sign in to the dashboard.", custom_rendered)
        self.assertIn("State(login)", custom_rendered)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestBaseInterface(IsolatedAsyncioTestCase):
    """Tests for BaseInterface abstract contract and workload initialization."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_base_interface_is_abstract(self) -> None:
        with self.assertRaises(TypeError):
            BaseInterface(id = "i1") # type: ignore[abstract]
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_dummy_interface_methods_and_workload(self) -> None:
        iface = DummyInterface(id = "iface_1")
        self.assertEqual(iface.id, "iface_1")
        self.assertIsInstance(iface.workload, OrderedDict)
        self.assertEqual(iface.workload, OrderedDict())

        reset_state = await iface.reset()
        self.assertIsInstance(reset_state, ConcreteState)
        self.assertEqual(reset_state.prompt, "State(root)")

        obs_state = await iface.observe()
        self.assertEqual(obs_state.prompt, "State(current)")

        resp = await iface.perform(ConcreteAction(skill = DONE, args = {"summary": "ok"}))
        self.assertIsInstance(resp, ConcreteResponse)
        self.assertEqual(resp.prompt, "Response(performed)")
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestFakeScriptedBrain(IsolatedAsyncioTestCase):
    """Tests for FakeScriptedBrain skill extraction and plan playback."""
    ID = "fake_brain"
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_init_extracts_skills_and_initializes_workload(self) -> None:
        a1 = ConcreteAction(skill = RESET, args = {"reason": "retry"})
        a2 = ConcreteAction(skill = DONE, args = {"summary": "finished"})
        a_none = ConcreteAction(skill = None, args = None)

        brain = FakeScriptedBrain(id = self.ID, plans = {"State(home)": [a1, a_none, a2]})
        self.assertEqual(brain.id, self.ID)
        self.assertEqual(set(brain.skills.keys()), {"reset", "done"})
        self.assertIsInstance(brain.workload, OrderedDict)
        self.assertEqual(brain.workload, OrderedDict())
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_decide_steps_through_plan_then_done(self) -> None:
        a1 = ConcreteAction(skill = RESET, args = {"reason": "retry"})
        a2 = ConcreteAction(skill = DONE, args = {"summary": "finished"})
        state = ConcreteState(view = "home")
        brain = FakeScriptedBrain(id = self.ID, plans = {state.prompt: [a1, a2]})

        # Step 0 (no history)
        choice_0 = await brain.decide(state = state)
        self.assertIs(choice_0, a1)

        # Step 1 (one step in history)
        step_1 = Step(n = 1, source = state)
        choice_1 = await brain.decide(state = state, history = [step_1])
        self.assertIs(choice_1, a2)

        # Step 2 (plan exhausted -> fallback DONE Action)
        step_2 = Step(n = 2, source = state)
        choice_2 = await brain.decide(state = state, history = [step_1, step_2])
        self.assertIsInstance(choice_2, Action)
        self.assertEqual(choice_2.skill, DONE)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_decide_unknown_state_raises_key_error(self) -> None:
        brain = FakeScriptedBrain(id = self.ID, plans = {"State(known)": []})
        with self.assertRaises(KeyError):
            await brain.decide(state = ConcreteState(view = "unknown"))
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    async def test_fake_action_prompt_and_json_dump(self) -> None:
        state = ConcreteState(view = "done_state")
        brain = FakeScriptedBrain(id = self.ID, plans = {state.prompt: []})
        action = await brain.decide(state = state)

        self.assertEqual(action.prompt, "done(summary = \"Plan finished.\")")

        rendered = action.model_dump_json(indent = 4)
        parsed = json.loads(rendered)

        self.assertEqual(rendered, json.dumps(parsed, indent = 4))
        self.assertIn(f"\n{TAB}\"id\":", rendered)
        self.assertTrue(parsed["success"])
        self.assertEqual(parsed["args"], {"summary": "Plan finished."})
        self.assertEqual(parsed["tokens_in"], 0)
        self.assertEqual(parsed["tokens_out"], 0)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
if (__name__ == "__main__"): main()