""" Tests for the model objects: skills, actions, states, responses, steps, brains."""

from __future__ import annotations

import asyncio
import json
import unittest
from src.models.internal import DONE, RESET, Action, Record, Response, Skill, State, Step
from src.models.external import BaseBrain, FakeScriptedBrain


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ProbeState(State):
    """ Minimal state whose prompt is a fixed line."""
    @property
    def prompt(self) -> str:
        return "screen"


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ProbeResponse(Response):
    """ Minimal response whose prompt is a fixed line."""
    @property
    def prompt(self) -> str:
        return "reply"


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class ProbeBrain(BaseBrain):
    """ Brain that always picks `DONE`."""
    async def decide(self, prompt_ctx: str, prompt_act: str,
            state: State, history: list[Step]) -> Action:
        return Action(skill = DONE, args = {})


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestModels(unittest.TestCase):
    """ Each model object and method, alone."""

    def test_skill_defaults(self):
        """ A skill needs only a name and a description."""
        skill = Skill(name = "tap", description = "tap a button")
        self.assertEqual(skill.properties, {})
        self.assertEqual(skill.required, [])
        self.assertEqual(DONE.name, "done")
        self.assertEqual(RESET.name, "reset")

    def test_action_prompt(self):
        """ An action renders as JSON, also when the skill is missing."""
        tap = Skill(name = "tap", description = "tap")
        action = Action(skill = tap, args = {"id": "nav_jobs"})
        self.assertEqual(json.loads(action.prompt),
            {"skill": "tap", "args": {"id": "nav_jobs"}})
        empty = Action(skill = None, args = {})
        self.assertIsNone(json.loads(empty.prompt)["skill"])

    def test_action_from_response_dict(self):
        """ A dict of skills resolves the skill name."""
        skills = {"tap": Skill(name = "tap", description = "tap")}
        action = Action.from_response({"skill": "tap", "id": "nav_jobs",
            "tokens_ctx": 5, "tokens_act": 2, "delays": {"request": 3}}, skills)
        self.assertEqual(action.skill.name, "tap")
        self.assertEqual(action.args, {"id": "nav_jobs"})
        self.assertEqual((action.tokens_in, action.tokens_out), (5, 2))
        self.assertEqual(action.delays, {"request": 3})

    def test_action_from_response_list_unknown(self):
        """ A list of skills resolves too; an unknown name stays `None`."""
        skills = [Skill(name = "tap", description = "tap"), DONE]
        action = Action.from_response({"skill": "done", "args": {"summary": "x"}},
            skills)
        self.assertIs(action.skill, DONE)
        self.assertEqual(action.args, {"summary": "x"})
        bad = Action.from_response({"skill": "fly"}, skills)
        self.assertIsNone(bad.skill)

    def test_record_and_step(self):
        """ A step gets an id and a timestamp, and adds up its delays."""
        record = Record()
        self.assertTrue(len(record.id) > 0)
        action = Action(skill = DONE, args = {})
        response = ProbeResponse()
        step = Step(1, ProbeState(), action, response, {"a": 10, "b": 5})
        self.assertEqual(step.delay, 15)
        self.assertIn("Action:", step.prompt)
        self.assertIn("Result:", step.prompt)
        bare = Step(1)
        self.assertIn("None", bare.prompt)

    def test_brain_helpers(self):
        """ Brain prompt helpers render history and current state."""
        brain = ProbeBrain(skills = [DONE])
        self.assertFalse(brain.multitask)
        self.assertEqual(brain._prompt_steps([]), "Nothing done yet.")
        text = brain._prompt_current(ProbeState(), "Open jobs", [])
        self.assertIn("GOAL: Open jobs", text)
        self.assertIn("screen", text)
        with self.assertRaises(AssertionError):
            brain.set_main("new goal")
        multi = ProbeBrain(skills = [DONE], main = "main goal")
        self.assertTrue(multi.multitask)
        self.assertEqual(multi.set_main("new goal"), "new goal")

    def test_fake_scripted_brain(self):
        """ The scripted brain returns its plan in order, then `done`."""
        tap = Skill(name = "tap", description = "tap")
        plan = [Action(skill = tap, args = {"id": "nav_jobs"})]
        brain = FakeScriptedBrain({"goal": plan})
        self.assertIs(plan[0].skill, brain.skills[0])
        self.assertIn(DONE, brain.skills)
        first = asyncio.run(brain.decide("ctx", "goal", ProbeState(), []))
        self.assertIs(first, plan[0])
        done = asyncio.run(brain.decide("ctx", "goal", ProbeState(), [Step(1)]))
        self.assertIs(done.skill, DONE)
        self.assertEqual(done.args["summary"], "plan exhausted")


if (__name__ == "__main__"):
    unittest.main()
