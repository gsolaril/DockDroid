# tests/test_models_internal.py
#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
from __future__ import annotations

from unittest import TestCase, main
from dataclasses import FrozenInstanceError
from unittest.mock import patch

from pandas import Timestamp
from pydantic import ValidationError
from src.models.internal import *

MODEL_ERRORS = (ValidationError, FrozenInstanceError)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ConcreteState(State):
    """Concrete implementation of State for testing."""
    view: str = "default_view"
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str:
        return f"State({self.view})"
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ConcreteResponse(Response):
    """Concrete implementation of Response for testing."""
    status: str = "ok"
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str:
        return f"Response({self.status})"
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ConcreteAction(Action):
    """Concrete implementation of Action for testing."""
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str:
        skill_name = self.skill.name if self.skill else "None"
        return f"Action({skill_name}, {self.args})"
    
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestHelpersAndDecorators(TestCase):
    """Tests for module-level helper functions and custom class decorators."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_validatormethod_bare_and_targeted(self) -> None:
        @modelclass
        class SampleBare:
            a: int | None = None
            b: int | None = None
            #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
            @validatormethod#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
            def lock_all(cls, value: object, info):
                return final(value, info)

        obj_bare = SampleBare()
        obj_bare.a = 1
        with self.assertRaises(ValidationError): obj_bare.a = 2
        obj_bare.b = 10
        with self.assertRaises(ValidationError): obj_bare.b = 20

        #▄▄▄▄▄▄▄▄▄▄▄▄
        @modelclass#█▄▄▄▄▄▄▄
        class SampleTargeted:
            locked: int | None = None
            mutable: int | None = None
            #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
            @validatormethod("locked")#█▄▄▄▄▄▄▄▄▄▄
            def lock_one(cls, value: object, info):
                return final(value, info)

        obj_targeted = SampleTargeted()
        obj_targeted.locked = 5
        with self.assertRaises(ValidationError):
            obj_targeted.locked = 6
        obj_targeted.mutable = 1
        obj_targeted.mutable = 2
        self.assertEqual(obj_targeted.mutable, 2)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_modelclass_arbitrary_types_and_kwargs(self) -> None:
        #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
        class CustomArbitrary: pass
        #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
        @modelclass(kw_only = True)
        class SampleModel:
            item: CustomArbitrary

        arb = CustomArbitrary()
        inst = SampleModel(item = arb)
        self.assertIs(inst.item, arb)
        with self.assertRaises(TypeError):
            SampleModel(arb) # type: ignore[misc]

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_frozenclass_immutability(self) -> None:
        #▄▄▄▄▄▄▄▄▄▄▄▄▄
        @frozenclass#█▄▄▄▄
        class SampleFrozen:
            x: int

        inst = SampleFrozen(x = 42)
        self.assertEqual(inst.x, 42)
        with self.assertRaises(MODEL_ERRORS):
            inst.x = 99 # type: ignore[misc]
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestBase(TestCase):
    """Tests for Base model initialization, Base36 ID generation, and set-once fields."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_base_post_init_timestamp_and_base36_id(self) -> None:
        patch_ts = "src.models.internal.Timestamp.now"
        fixed_ts = Timestamp("2026-01-01 00:00:00", tz = "UTC")
        with patch(patch_ts, return_value = fixed_ts): b = Base()

        self.assertEqual(b.ts, fixed_ts)
        self.assertEqual(b.id, "2986G4W000")
        self.assertIsNone(b.success)
        self.assertEqual(b.delays, {})
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_base_set_once_enforcement(self) -> None:
        b = Base()
        b.success = True
        self.assertTrue(b.success)
        with self.assertRaises(ValidationError) as ctx: b.success = False
        self.assertIn('"success" is already set', str(ctx.exception))

        with self.assertRaises(ValidationError) as ctx_id: b.id = "NEWID"
        self.assertIn('"id" is already set', str(ctx_id.exception))
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_base_set_once_edge_case_setting_none_again(self) -> None:
        b = Base()
        b.success = None
        self.assertIsNone(b.success)
        b.success = False
        self.assertFalse(b.success)
        with self.assertRaises(ValidationError): b.success = True
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_base_delays_mutable_dict_and_reassignment_lock(self) -> None:
        b1, b2 = Base(), Base()
        b1.delays["parse"] = 120
        self.assertEqual(b1.delays, {"parse": 120})
        self.assertEqual(b2.delays, {})
        with self.assertRaises(ValidationError):
            b1.delays = {"other": 10}

#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestSkill(TestCase):
    """Tests for Skill frozen dataclass and built-in DONE/RESET constants."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_skill_creation_and_frozen_behavior(self) -> None:
        sk = Skill(name = "type_text", description = "Replace text",
            properties = {"text": {"type": "string", "required": True}},
            input_type = "object")
        self.assertEqual(sk.name, "type_text")
        with self.assertRaises(MODEL_ERRORS):
            sk.name = "click" # type: ignore[misc]
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_builtin_skills_done_and_reset(self) -> None:
        self.assertEqual(DONE.name, "done")
        self.assertIn("summary", DONE.properties)
        self.assertEqual(RESET.name, "reset")
        self.assertIn("reason", RESET.properties)

#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestInteractions(TestCase):
    """Tests for Interaction, Action, State, and Response classes."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_abstract_classes_cannot_instantiate_directly(self) -> None:
        with self.assertRaises(TypeError): Interaction() # type: ignore[abstract]
        with self.assertRaises(TypeError): Action()      # type: ignore[abstract]
        with self.assertRaises(TypeError): State()       # type: ignore[abstract]
        with self.assertRaises(TypeError): Response()    # type: ignore[abstract]
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_concrete_action_fields_and_set_once(self) -> None:
        act = ConcreteAction(skill = DONE, args = {"summary": "Finished"})
        self.assertEqual(act.skill, DONE)
        self.assertEqual(act.args, {"summary": "Finished"})
        self.assertIsNone(act.tokens_in)
        self.assertIsNone(act.tokens_out)

        act.tokens_in, act.tokens_out = 150, 45
        self.assertEqual(act.tokens_in, 150)
        self.assertEqual(act.tokens_out, 45)

        with self.assertRaises(ValidationError): act.tokens_in = 200
        with self.assertRaises(ValidationError): act.skill = RESET
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_concrete_state_and_response_prompts(self) -> None:
        st = ConcreteState(view = "login_page")
        resp = ConcreteResponse(status = "submitted")
        self.assertEqual(st.prompt, "State(login_page)")
        self.assertEqual(resp.prompt, "Response(submitted)")

#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestStep(TestCase):
    """Tests for Step lifecycle, delay aggregation, and prompt formatting."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_step_initialization_and_empty_prompt(self) -> None:
        src = ConcreteState(view = "home")
        src.delays["observe_src"] = 50
        step = Step(n = 1, source = src)

        self.assertEqual(step.n, 1)
        self.assertIs(step.source, src)
        self.assertIsNone(step.action)
        self.assertIsNone(step.response)
        self.assertIsNone(step.result)
        self.assertEqual(step.delays, {})
        self.assertEqual(step.delay, 0)
        self.assertEqual(step.prompt, f'{TAB}1) Action: "None" ==> Result: "None"')
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_step_delay_aggregation_from_delaying_fields(self) -> None:
        step = Step(n = 2, source = ConcreteState(view = "start"))

        act = ConcreteAction(skill = DONE, args = {"summary": "ok"})
        act.delays["llm_think"] = 1200

        resp = ConcreteResponse(status = "done_ack")
        resp.delays["browser_exec"] = 300

        res_state = ConcreteState(view = "end")
        res_state.delays["observe_end"] = 150

        step.action = act
        test_delays = {"llm_think": 1200}
        self.assertEqual(step.delays, test_delays)
        self.assertEqual(step.delay, 1200)

        step.response = resp
        test_delays = {"llm_think": 1200, "browser_exec": 300}
        self.assertEqual(step.delays, test_delays)
        self.assertEqual(step.delay, 1500)

        step.result = res_state
        test_delays = {"llm_think": 1200,
          "browser_exec": 300, "observe_end": 150}
        self.assertEqual(step.delays, test_delays)
        self.assertEqual(step.delay, 1650)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_step_delay_overwrite_when_key_collides(self) -> None:
        step = Step(n = 3, source = ConcreteState())

        act = ConcreteAction()
        act.delays["shared_op"] = 100
        resp = ConcreteResponse()
        resp.delays["shared_op"] = 250

        step.action = act
        step.response = resp
        self.assertEqual(step.delays["shared_op"], 250)
        self.assertEqual(step.delay, 250)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_step_prompt_uses_response_not_result(self) -> None:
        step = Step(n = 4, source = ConcreteState(view = "v1"))
        step.action = ConcreteAction(skill = RESET, args = {"reason": "stuck"})
        step.response = ConcreteResponse(status = "restarted")
        step.result = ConcreteState(view = "v0")

        expected = (
            f'{TAB}4) Action: "Action(reset, {{\'reason\': \'stuck\'}})" '
            f'==> Result: "Response(restarted)"'
        )
        self.assertEqual(step.prompt, expected)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_step_set_once_on_delaying_fields_and_n(self) -> None:
        step = Step(n = 5, source = ConcreteState())
        step.action = ConcreteAction()
        with self.assertRaises(ValidationError): step.n = 6
        with self.assertRaises(ValidationError): step.action = ConcreteAction()
        with self.assertRaises(ValidationError): step.source = ConcreteState()

#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
if (__name__ == "__main__"): main()
