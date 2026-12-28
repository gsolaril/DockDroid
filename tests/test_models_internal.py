#▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀
# This is: "`tests/test_models_internal.py`"
from __future__ import annotations

from pandas import Timestamp
from unittest.mock import patch
from unittest import TestCase, main
from dataclasses import FrozenInstanceError
from pydantic import ValidationError
from src.models.internal import *

MODEL_ERRORS = (ValidationError, FrozenInstanceError, ValueError)
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ConcreteState(State):
    """Concrete implementation of State for testing."""
    view: str = "default_view"
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def prompt(self) -> str: return f"State({self.view})"
    def __repr__(self) -> str: return self.prompt
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ConcreteResponse(Response):
    """Concrete implementation of Response for testing."""
    status: str = "ok"
    #▄▄▄▄▄▄▄▄▄▄
    @property#█▄▄▄▄▄▄▄▄▄▄▄▄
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
    def __repr__(self) -> str: return self.prompt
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
        self.assertEqual(b.id, "HEFG8DTS00")
        self.assertIsNone(b.success)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_base_explicit_ts_and_id(self) -> None:
        fixed_ts = Timestamp("2026-01-01 00:00:00", tz = "UTC")
        b_ts = Base(ts = fixed_ts)
        self.assertEqual(b_ts.ts, fixed_ts)
        self.assertEqual(b_ts.id, "HEFG8DTS00")

        b_id = Base(id = "CUSTOM123")
        self.assertEqual(b_id.id, "CUSTOM123")
        self.assertIsNotNone(b_id.ts)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_base_set_once_enforcement(self) -> None:
        b = Base()
        b.success = True
        self.assertTrue(b.success)
        with self.assertRaises(ValueError) as ctx: b.success = False
        self.assertIn("\"success\" is already set", str(ctx.exception))

        with self.assertRaises(ValueError) as ctx_id: b.id = "NEWID"
        self.assertIn("\"id\" is already set", str(ctx_id.exception))
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_base_set_once_edge_case_setting_none_again(self) -> None:
        b = Base()
        b.success = None
        self.assertIsNone(b.success)
        b.success = False
        self.assertFalse(b.success)
        with self.assertRaises(ValueError): b.success = True
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_base_type_validation_on_assignment(self) -> None:
        b = Base()
        with self.assertRaises(ValidationError):
            b.success = "not_a_bool" # type: ignore[assignment]
        self.assertIsNone(b.success)

        b.success = True
        self.assertTrue(b.success)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_base_error_set_once_and_default(self) -> None:
        b = Base()
        self.assertIsNone(b.error)
        err = RuntimeError("boom")
        b.error = err
        self.assertIs(b.error, err)
        with self.assertRaises(ValueError):
            b.error = ValueError("other")
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestSkill(TestCase):
    """Tests for Skill frozen model and built-in DONE / RESET skills."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_builtin_skills_and_immutability(self) -> None:
        self.assertEqual(DONE.name, "done")
        self.assertEqual(DONE.input_type, "object")
        self.assertIn("summary", DONE.properties)
        self.assertTrue(DONE.properties["summary"]["required"])
        self.assertEqual(DONE.schema["required"], ["summary"])
        self.assertNotIn("required", DONE.schema["properties"]["summary"])

        self.assertEqual(RESET.name, "reset")
        self.assertEqual(RESET.input_type, "object")
        self.assertIn("reason", RESET.properties)
        self.assertTrue(RESET.properties["reason"]["required"])
        self.assertEqual(RESET.schema["required"], ["reason"])
        self.assertNotIn("required", RESET.schema["properties"]["reason"])

        with self.assertRaises(MODEL_ERRORS):
            DONE.name = "other" # type: ignore[misc]
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_skill_missing_required_fields(self) -> None:
        with self.assertRaises(ValidationError):
            Skill(name = "incomplete") # type: ignore[call-arg]
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestInteraction(TestCase):
    """Tests for abstract Interaction and its concrete subclasses."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_interaction_is_abstract(self) -> None:
        with self.assertRaises(TypeError): Interaction() # type: ignore[abstract]
        with self.assertRaises(TypeError): State() # type: ignore[abstract]
        with self.assertRaises(TypeError): Response() # type: ignore[abstract]
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_action_prompt_formatting(self) -> None:
        self.assertEqual(Action().prompt, "None")
        self.assertEqual(Action(skill = DONE).prompt, "done()")
        a = Action(skill = DONE, args = {"summary": "ok"})
        self.assertEqual(a.prompt, "done(summary = \"ok\")")
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_interaction_delays_mutable_dict_and_reassignment_lock(self) -> None:
        s1, s2 = ConcreteState(), ConcreteState()
        s1.delays["observe"] = 120
        self.assertEqual(s1.delays, {"observe": 120})
        self.assertEqual(s2.delays, {})
        with self.assertRaises(ValueError):
            s1.delays = {"other": 10}
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_action_fields_and_set_once_tokens(self) -> None:
        a = ConcreteAction(skill = DONE, args = {"summary": "ok"})
        self.assertEqual(a.skill, DONE)
        self.assertEqual(a.args, {"summary": "ok"})
        self.assertIsNone(a.tokens_in)
        self.assertIsNone(a.tokens_out)

        a.tokens_in = 100
        a.tokens_out = 25
        with self.assertRaises(ValueError): a.tokens_in = 200
        with self.assertRaises(ValueError): a.tokens_out = 50
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_action_type_validation_on_assignment(self) -> None:
        a = ConcreteAction()
        with self.assertRaises(ValidationError):
            a.skill = "done" # type: ignore[assignment]
        with self.assertRaises(ValidationError):
            a.args = "not_a_dict" # type: ignore[assignment]
        with self.assertRaises(ValidationError):
            a.tokens_in = "invalid" # type: ignore[assignment]
        with self.assertRaises(ValidationError):
            a.tokens_out = [1, 2] # type: ignore[assignment]

        self.assertIsNone(a.skill)
        self.assertIsNone(a.args)
        self.assertIsNone(a.tokens_in)
        self.assertIsNone(a.tokens_out)

        a.tokens_in = 50
        self.assertEqual(a.tokens_in, 50)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_subclass_inherits_set_once_and_validation(self) -> None:
        #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
        class CustomState(ConcreteState):
            extra: int | None = None

        cs = CustomState(view = "custom")
        with self.assertRaises(ValidationError):
            cs.extra = "bad" # type: ignore[assignment]
        self.assertIsNone(cs.extra)

        cs.extra = 42
        self.assertEqual(cs.extra, 42)
        with self.assertRaises(ValueError):
            cs.extra = 99
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestStep(TestCase):
    """Tests for Step fields, delay aggregation, and prompt formatting."""
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_step_defaults_and_empty_prompt(self) -> None:
        src = ConcreteState(view = "home")
        step = Step(n = 1, source = src)

        self.assertEqual(step.n, 1)
        self.assertIs(step.source, src)
        self.assertIsNone(step.action)
        self.assertIsNone(step.response)
        self.assertIsNone(step.result)
        self.assertEqual(step.delays, {})
        self.assertEqual(step.delay, 0)
        self.assertEqual(step.prompt,
            " - 1) Action: \"None\" ==> Response: \"None\"")
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_step_delays_propagation_and_sum(self) -> None:
        src = ConcreteState(view = "s0")
        src.delays["source_op"] = 999
        step = Step(n = 2, source = src)

        # source is not in DELAYING_FIELDS
        self.assertEqual(step.delays, {})

        action = ConcreteAction(skill = DONE, args = {"summary": "done"})
        action.delays["decide"] = 100
        step.action = action

        resp = ConcreteResponse(status = "ok")
        resp.delays["execute"] = 250
        step.response = resp

        res = ConcreteState(view = "s1")
        res.delays["observe"] = 50
        step.result = res

        test_delays = {"decide": 100, "execute": 250, "observe": 50}
        self.assertEqual(step.delays, test_delays)
        self.assertEqual(step.delay, 400)
        prompt = f" - 2) Action: \"{action.prompt}\" ==> Response: \"{resp.prompt}\""
        self.assertEqual(step.prompt, prompt)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_step_set_once_fields(self) -> None:
        step = Step(n = 1, source = ConcreteState())
        step.action = ConcreteAction(skill = RESET, args = {"reason": "retry"})
        with self.assertRaises(ValueError):
            step.action = ConcreteAction(skill = DONE, args = {"summary": "x"})

        step.delays["extra"] = 10
        with self.assertRaises(ValueError): step.delays = {"other": 1}
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_step_type_validation_on_assignment(self) -> None:
        step = Step(n = 1, source = ConcreteState())
        wrong_state = ConcreteState(view = "wrong")
        wrong_state.delays["should_not_leak"] = 500

        with self.assertRaises(ValidationError):
            step.action = wrong_state # type: ignore[assignment]
        with self.assertRaises(ValidationError):
            step.response = "not_a_response" # type: ignore[assignment]
        with self.assertRaises(ValidationError):
            step.result = ConcreteResponse() # type: ignore[assignment]

        self.assertIsNone(step.action)
        self.assertIsNone(step.response)
        self.assertIsNone(step.result)
        self.assertEqual(step.delays, {})
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_step_delays_key_overwrite_and_init_validation(self) -> None:
        with self.assertRaises(ValidationError):
            Step(n = "bad", source = ConcreteState()) # type: ignore[arg-type]
        with self.assertRaises(ValidationError):
            Step(n = 1, source = "not_a_state") # type: ignore[arg-type]

        step = Step(n = 1, source = ConcreteState())
        action = ConcreteAction(skill = DONE, args = {"summary": "ok"})
        action.delays["parse"] = 100
        step.action = action

        resp = ConcreteResponse(status = "ok")
        resp.delays["parse"] = 250
        step.response = resp

        self.assertEqual(step.delays, {"parse": 250})
        self.assertEqual(step.delay, 250)
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_step_partial_prompt(self) -> None:
        action = ConcreteAction(skill = DONE, args = {"summary": "ok"})
        resp = ConcreteResponse(status = "ok")

        step_a = Step(n = 1, source = ConcreteState())
        step_a.action = action
        self.assertEqual(step_a.prompt,
            f" - 1) Action: \"{action.prompt}\" ==> Response: \"None\"")

        step_r = Step(n = 2, source = ConcreteState())
        step_r.response = resp
        self.assertEqual(step_r.prompt,
            f" - 2) Action: \"None\" ==> Response: \"{resp.prompt}\"")
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
#███████████████████████████████████████████████████████████████████████████████████
#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
if (__name__ == "__main__"): main()