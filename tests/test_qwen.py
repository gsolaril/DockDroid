"""
The self-hosted brain: tool calls, text JSON, and a real run end to end.

Everything runs against a loopback server that speaks the OpenAI shape, so the
suite stays offline and still exercises the path a GPU would take.
"""

import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from src.brains import QwenBrain
from src.harness import TOOLS, Harness
from src.phone.fake import FakePhone
from src.tasks import PLANS, Tasks


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class FakeModel:
    """
    An OpenAI-compatible endpoint with either a queue or a plan behind it.

    Inputs:
    - replies: `(status, message)` pairs, consumed one per request; the last
      one repeats once the queue runs out.
    - plan: when True, answer each request with the next action of the plan
      for the goal found in the prompt, the way the oracle would.
    Outputs:
    - `addr`: the `/v1` root to hand to `QwenBrain`.
    - `bodies`: every decoded request, in order.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def __init__(
        self,
        replies: list[tuple[int, dict[str, Any]]] | None = None,
        plan: bool = False,
    ) -> None:
        """
        Start the server on a free loopback port, in a daemon thread.

        Inputs:
        - replies: the queue of queued answers.
        - plan: whether answers come from the oracle's plan table instead.
        """

        self.replies = list(replies or [])
        self.plan = plan
        self.bodies: list[dict[str, Any]] = []
        self.counts: dict[str, int] = {}
        outer = self

        class Handler(BaseHTTPRequestHandler):
            """
            Answer one POST per call, from the queue or from the plan.
            """

            #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
            def do_POST(self) -> None:
                """
                Read the body, pick a reply, write it back as JSON.
                """

                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length) or b"{}")
                outer.bodies.append(body)
                status, message = outer.answer(body)
                payload = json.dumps(
                    {
                        "choices": [{"message": message}],
                        "usage": {"prompt_tokens": 100, "completion_tokens": 20},
                    }
                ).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
            def log_message(self, format: str, *args: object) -> None:
                """
                Stay quiet: a test server has nothing to say.
                """

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target = self.server.serve_forever)
        self.thread.daemon = True
        self.thread.start()

    @property
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def addr(self) -> str:
        """
        The OpenAI root the brain should be pointed at.

        Outputs:
        - `http://127.0.0.1:<port>/v1`.
        """

        host, port = self.server.server_address[:2]
        return f"http://{host}:{port}/v1"

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def close(self) -> None:
        """
        Stop serving and release the socket.
        """

        self.server.shutdown()
        self.server.server_close()

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def answer(self, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        """
        Pick the reply for one request.

        Inputs:
        - body: the decoded request.
        Outputs:
        - the HTTP status, and the `message` object to send back.
        """

        if self.plan:
            return 200, self.planned(body.get("messages") or [])

        if self.replies:
            status, message = self.replies[0]
            if len(self.replies) > 1:
                self.replies.pop(0)
            return status, message

        return 200, {"role": "assistant", "content": "{}"}

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def planned(self, messages: list[dict[str, Any]]) -> dict[str, Any]:
        """
        Answer with the next action of the plan for the goal in the prompt.

        Inputs:
        - messages: the request's message list.
        Outputs:
        - one `tool_calls` message, then `done` once the plan is spent.
        """

        text = "\n".join(str(m.get("content") or "") for m in messages)
        goal = ""
        for line in text.splitlines():
            if line.startswith("GOAL: "):
                goal = line[len("GOAL: "):]
                break

        plan = PLANS.get(goal, [])
        i = self.counts.get(goal, 0)
        self.counts[goal] = i + 1
        if i < len(plan):
            action = plan[i]
        else:
            action = {"tool": "done", "summary": "plan exhausted"}

        return self.call(action)

    @classmethod
    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def call(cls, action: dict[str, Any]) -> dict[str, Any]:
        """
        Wrap one action as the `tool_calls` message a server would send.

        Inputs:
        - action: the harness action, tool name included.
        Outputs:
        - the message object with one function call in it.
        """

        args = {k: v for k, v in action.items() if k != "tool"}
        return {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": action["tool"],
                        "arguments": json.dumps(args),
                    },
                }
            ],
        }


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestsReadingTheReply(unittest.TestCase):
    """
    Three shapes a real self-hosted server returns, read the same way.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def started(self, replies: list[tuple[int, dict[str, Any]]]) -> QwenBrain:
        """
        Start a fake server and a brain pointed at it.

        Inputs:
        - replies: what the server should answer.
        Outputs:
        - the brain, with the server registered for cleanup.
        """

        self.fake = FakeModel(replies)
        self.addCleanup(self.fake.close)
        return QwenBrain(base_url = self.fake.addr, model = "qwen3-27b")

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_a_native_tool_call_becomes_an_action(self) -> None:
        """
        The function name and its arguments are unpacked into one dict.
        """

        tap = {"tool": "tap", "element": "nav_jobs"}
        brain = self.started([(200, FakeModel.call(tap))])
        action, usage = brain.decide("Open the list of jobs.", "s", [], TOOLS)
        self.assertEqual(action, tap)
        self.assertEqual(usage["prompt_tokens"], 100)
        self.assertEqual(usage["completion_tokens"], 20)

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_a_fenced_json_reply_is_accepted(self) -> None:
        """
        A model that answers in a ```json fence is read, not refused.
        """

        text = '```json\n{"tool": "tap", "element": "nav_jobs"}\n```'
        brain = self.started([(200, {"role": "assistant", "content": text})])
        action, _ = brain.decide("Open the list of jobs.", "s", [], TOOLS)
        self.assertEqual(action, {"tool": "tap", "element": "nav_jobs"})

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_prose_without_json_is_an_invalid_action(self) -> None:
        """
        A sentence instead of a call is a refusal the loop can count.
        """

        prose = "I would tap the jobs button if I could."
        brain = self.started([(200, {"role": "assistant", "content": prose})])
        action, _ = brain.decide("Open the list of jobs.", "s", [], TOOLS)
        self.assertEqual(action, {"tool": "__invalid__"})

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_a_rejected_tool_list_falls_back_to_text(self) -> None:
        """
        A server without a function-call parser gets the JSON protocol instead.
        """

        text = '{"tool": "tap", "element": "nav_jobs"}'
        brain = self.started(
            [
                (400, {"error": "no tool parser"}),
                (200, {"role": "assistant", "content": text}),
            ]
        )
        action, _ = brain.decide("Open the list of jobs.", "s", [], TOOLS)
        self.assertEqual(action, {"tool": "tap", "element": "nav_jobs"})
        self.assertFalse(brain.native)
        self.assertIn("tools", self.fake.bodies[0])
        self.assertNotIn("tools", self.fake.bodies[1])


#▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
class TestsDrivingTheLoop(unittest.TestCase):
    """
    The brain is a plug-in: a fake server can score a real run.
    """

    #▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄
    def test_a_planned_server_passes_a_task_through_the_harness(self) -> None:
        """
        Ten steps of HTTP produce the same verdict as the scripted oracle.
        """

        fake = FakeModel(plan = True)
        self.addCleanup(fake.close)
        brain = QwenBrain(base_url = fake.addr, model = "qwen3-27b")
        phone = FakePhone()
        task = Tasks.by_id("open_jobs")

        task_result = Harness.run_task(
            phone, task, brain, max_steps = task.max_steps
        )

        self.assertTrue(task.check(phone))
        self.assertTrue(task_result.claimed_done)
        self.assertEqual(task_result.steps[-1].action["tool"], "done")
        self.assertEqual(task_result.prompt_tokens, 100 * len(task_result.steps))
        self.assertEqual(task_result.errors, 0)


if __name__ == "__main__":
    unittest.main()
