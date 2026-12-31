"""The Claude agent, with a scripted Claude and the pretend dog."""
import json
import os
import socket
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace as Block
from unittest import mock

from agent.brain import MAX_CALLS, Brain, ClaudeError
from agent.dog import MAX_MOVES, MAX_QUESTIONS, TOOLS, Dog, simulated
from agent.lines import Lines
from sirius.commands import COMMANDS, TRANSITIONS
from sirius.poses import LIE, POSES, SIT, STAND

FAST = {"poll": 0.01, "start_grace": 0.2, "settle": 0.03}
SIT_DOWN, GET_UP = TRANSITIONS[STAND, SIT], TRANSITIONS[LIE, STAND]
DANCE = next(c.action for c in COMMANDS if c.name == "dance")


def call(tool, **given):
    return Block(type="tool_use", id=f"id_{tool}_{id(given)}", name=tool, input=given)


def reply(*blocks, stop=None):
    blocks = [Block(type="text", text=b) if isinstance(b, str) else b for b in blocks]
    return Block(content=blocks, stop_reason=stop or ("tool_use" if any(b.type == "tool_use" for b in blocks) else "end_turn"))


class AgentTest(unittest.TestCase):
    def setUp(self):
        self.fake, self.controller = simulated(log=lambda text: None, action_seconds=0.1, **FAST)
        self.addCleanup(self.fake.close)
        self.questions, self.answers, self.said = [], [], []
        self.dog = Dog(self.controller, self.confirm)
        self.dog.new_request()

    def confirm(self, question):
        self.questions.append(question)
        answer = self.answers.pop(0) if self.answers else True
        return answer() if callable(answer) else answer

    def ask(self, *replies, text="please"):
        """Send one request to a Claude that answers with these replies."""
        self.sent, replies = [], list(replies)

        def claude(messages):
            self.sent.append(list(messages))
            answer = replies.pop(0)
            answer = answer() if callable(answer) else answer
            if isinstance(answer, Exception):
                raise answer
            return answer
        self.brain = Brain(claude, self.dog, self.said.append)
        self.brain.request(text)

    def results(self):
        return [b for m in self.brain.messages if m["role"] == "user" and isinstance(m["content"], list) for b in m["content"]]

    def text(self):
        return " ".join(self.said)


class Tools(AgentTest):
    def test_only_three_tools_and_only_our_commands(self):
        self.assertEqual([t["name"] for t in TOOLS], ["get_state", "do_command", "stop"])
        self.assertEqual(TOOLS[1]["input_schema"]["properties"]["name"]["enum"], [c.name for c in COMMANDS])

    def test_other_names_are_refused(self):
        for name in ("walk", "sleep", "shake left", "stand_default_returnPosition_brief.avi", DANCE, "", None, 3, ["sit"]):
            self.assertTrue(self.dog.use("do_command", {"name": name})[1], name)
        for tool, given in (("play_action", {"name": "sit"}), ("do_command", {}), ("do_command", {"name": "sit", "torque": 9}), ("do_command", "sit")):
            self.assertTrue(self.dog.use(tool, given)[1])
        self.assertEqual((self.fake.played(), self.questions), ([], []))

    def test_state_says_what_it_does_not_know(self):
        state = json.loads(self.dog.use("get_state", {})[0])
        self.assertEqual((state["commanded_posture"], state["battery_percent"]), (STAND, 90))
        self.assertIn("not a measurement", state["note"])
        self.assertIn("its own", state["note"])

    def test_unreadable_state_is_an_error(self):
        self.fake.fault = lambda path: "drop"
        self.assertTrue(self.dog.use("get_state", {})[1])

    def test_stop_does_not_claim_it_has_stopped(self):
        text, _ = self.dog.use("stop", {})
        self.assertIn("2 to 3 seconds", text)
        self.assertIn(("action/stop", {}), self.fake.calls)
        self.assertTrue(self.dog.ended)

    def test_failed_stop_says_so(self):
        self.fake.fault = lambda path: "drop"
        self.assertIn("NOT CONFIRMED", self.dog.use("stop", {})[0])

    def test_nothing_moves_if_the_dog_was_not_taken_over(self):
        self.fake.put(LIE)
        self.fake.playing_until = time.monotonic() + 9
        dog = Dog(self.controller, self.confirm)
        dog.new_request()
        self.fake.put(STAND)
        self.assertTrue(dog.use("do_command", {"name": "sit"})[1])
        self.assertEqual((self.fake.played(), self.questions), ([], []))


class Confirming(AgentTest):
    def sit(self):
        return self.dog.use("do_command", {"name": "sit"})

    def test_yes_moves(self):
        text, error = self.sit()
        self.assertEqual((error, self.fake.played()), (False, [SIT_DOWN]))
        self.assertIn("done", text)

    def test_anything_but_true_does_not(self):
        for answer in (False, None, "yes"):
            self.dog.new_request()
            self.answers = [answer]
            self.assertTrue(self.sit()[1])
            self.assertTrue(self.dog.ended)
        self.assertEqual(self.fake.played(), [])

    def test_question_shows_every_move(self):
        self.fake.put(LIE)
        self.dog.use("do_command", {"name": "dance"})
        self.assertRegex(self.questions[0], r"lie to stand.*dance")
        self.assertEqual(self.fake.played(), [GET_UP, DANCE])

    def test_already_there_needs_no_question(self):
        self.assertFalse(self.dog.use("do_command", {"name": "stand"})[1])
        self.assertEqual((self.questions, self.fake.played()), ([], []))

    def test_asks_again_if_the_pose_changed_meanwhile(self):
        self.answers = [lambda: self.fake.put(LIE) or True, False]
        self.dog.use("do_command", {"name": "dance"})
        self.assertEqual(len(self.questions), 2)
        self.assertNotIn("lie to stand", self.questions[0])
        self.assertIn("lie to stand", self.questions[1])
        self.assertEqual(self.fake.played(), [])

    def test_gives_up_if_the_pose_keeps_changing(self):
        self.answers = [lambda p=p: self.fake.put(p) or True for p in (LIE, STAND) * 5]
        self.dog.use("do_command", {"name": "dance"})
        self.assertTrue(self.dog.ended)
        self.assertEqual((len(self.questions), self.fake.played()), (MAX_QUESTIONS, []))

    def test_stop_during_the_question_beats_yes(self):
        self.answers = [lambda: self.controller.stop() and True]
        self.sit()
        self.assertEqual(self.fake.played(), [])
        self.assertIn("stop", self.dog.ended.lower())

    def test_stop_during_the_question_means_no_second_question(self):
        self.answers = [lambda: self.controller.stop() and (self.fake.put(LIE) or True)]
        self.dog.use("do_command", {"name": "dance"})
        self.assertEqual((len(self.questions), self.fake.played()), (1, []))

    def test_posture_change_just_after_yes(self):
        self.controller.settle = 0.3
        timer = threading.Timer(0.1, self.fake.put, (LIE,))
        self.addCleanup(timer.join)
        self.answers = [lambda: timer.start() or True]
        self.dog.use("do_command", {"name": "dance"})
        self.assertEqual((len(self.questions), self.fake.played()), (1, []))
        self.assertIn("from stand to lie", self.dog.ended)

    def test_stop_just_after_yes(self):
        real = self.controller.run
        self.controller.run = lambda *given: self.controller.stop() and real(*given)
        self.sit()
        self.assertEqual(self.fake.played(), [])
        self.assertTrue(self.dog.ended)

    def test_unknown_pose_advises_only_a_restart(self):
        self.fake.put({k: v + 40 for k, v in POSES[STAND].items()})
        self.sit()
        self.assertIn("Switch it off, then on again", self.dog.ended)
        self.assertEqual((self.questions, self.fake.played()), ([], []))

    def test_limit_on_moves(self):
        for name in ("sit", "stand") * MAX_MOVES:
            self.dog.use("do_command", {"name": name})
        self.assertEqual((len(self.questions), len(self.fake.played())), (MAX_MOVES, MAX_MOVES))


class Requests(AgentTest):
    def test_move_then_words(self):
        self.ask(reply(call("do_command", name="sit")), reply("It sat down."))
        self.assertEqual(self.fake.played(), [SIT_DOWN])
        self.assertIn("It sat down.", self.text())
        self.assertEqual([m["role"] for m in self.brain.messages], ["user", "assistant", "user", "assistant"])

    def test_an_unfit_dog_is_left_alone_and_the_reason_is_given(self):
        self.fake.charge, log = 0.2, []
        self.controller.took_over, self.controller.log = False, log.append
        sent = len(self.fake.calls)
        self.dog = Dog(self.controller, self.confirm)
        self.ask()
        self.assertEqual((self.sent, len(self.fake.calls)), ([], sent))
        self.assertIn("Battery", " ".join(log))
        self.assertNotIn("Switch it off", self.text())  # wrong advice for a low battery

    def test_a_problem_ends_the_request_without_asking_claude_again(self):
        self.fake.charge = 0.1
        self.ask(reply(call("do_command", name="sit"), call("do_command", name="dance")))
        self.assertEqual((len(self.sent), len(self.questions), self.fake.played()), (1, 1, []))
        self.assertIn("Battery", self.text())
        self.assertEqual(len(self.results()), 2)  # every call is answered, or the next request would be rejected

    def test_the_next_request_starts_afresh(self):
        self.answers = [False]
        self.ask(reply(call("do_command", name="sit")))
        self.ask(reply(call("do_command", name="sit")), reply("ok"))
        self.assertEqual(self.fake.played(), [SIT_DOWN])

    def test_stop_while_claude_is_thinking(self):
        self.ask(lambda: self.controller.stop() and reply(call("do_command", name="sit")))
        self.assertEqual((len(self.sent), self.questions, self.fake.played()), (1, [], []))
        self.assertIn("stop", self.text().lower())

    def test_words_after_a_stop_are_not_shown(self):
        self.ask(lambda: self.controller.stop() and reply("The dog has stopped."))
        self.assertNotIn("The dog has stopped", self.text())

    def test_a_lost_stop_is_not_reported_as_accepted(self):
        def lost():
            self.fake.fault = lambda path: "drop"
            self.controller.stop()
            return reply(call("do_command", name="sit"))
        self.ask(lost)
        self.assertNotIn("accepted", self.text())
        self.assertEqual(self.fake.played(), [])

    def test_stop_during_a_move_ends_the_request(self):
        self.fake.action_seconds = 2
        timer = threading.Timer(0.4, self.controller.stop)
        timer.start()
        self.addCleanup(timer.join)
        self.ask(reply(call("do_command", name="sit"), call("do_command", name="dance")))
        self.assertEqual((len(self.sent), self.fake.played()), (1, [SIT_DOWN]))
        self.assertIn("2 to 3 seconds", self.text())

    def test_tools_run_only_when_the_reply_is_whole(self):
        for stop in ("max_tokens", "refusal", "schema_enforcement_failed", "something new"):
            self.ask(reply(call("do_command", name="sit"), stop=stop))
            self.assertEqual(len(self.brain.messages), 1)
        self.assertEqual((self.questions, self.fake.played()), ([], []))

    def test_claude_unavailable(self):
        self.ask(ClaudeError("no connection"))
        self.assertIn("no connection", self.text())
        self.assertEqual(self.fake.played(), [])

    def test_limit_on_calls_to_claude(self):
        self.ask(*[reply(call("get_state")) for _ in range(MAX_CALLS + 5)])
        self.assertEqual(len(self.sent), MAX_CALLS)
        self.assertIn("limit", self.text())

    def test_connects_only_to_this_mac(self):
        real, hosts = socket.socket.connect, []

        def connect(sock, address):
            hosts.append(address[0])
            return real(sock, address)
        with mock.patch.dict(os.environ, SIRIUS_HOST="192.0.2.1"), mock.patch.object(socket.socket, "connect", connect):
            fake, controller = simulated(log=lambda text: None, action_seconds=0.1, **FAST)
            self.addCleanup(fake.close)
            self.dog = Dog(controller, self.confirm)
            self.ask(reply(call("get_state")), reply(call("do_command", name="sit")), reply(call("stop")))
        self.assertEqual((set(hosts), fake.played()), ({"127.0.0.1"}, [SIT_DOWN]))


class Typing(unittest.TestCase):
    def setUp(self):
        reader, writer = os.pipe()
        self.keyboard, self.stops = os.fdopen(writer, "w", buffering=1), []
        source = os.fdopen(reader)
        self.lines = Lines(source, lambda: self.stops.append(1), lambda text: None)

    def tearDown(self):
        if not self.keyboard.closed:
            self.keyboard.close()

    def later(self, text):
        timer = threading.Timer(0.1, lambda: self.keyboard.write(text))
        timer.start()
        self.addCleanup(timer.join)

    def test_only_a_plain_yes_counts(self):
        for text, expected in (("yes", True), (" Y ", True), ("", False), ("yes but slowly", False), ("no", False), ("ok", False), ("stop", False)):
            self.later(text + "\n")
            self.assertIs(self.lines.confirm("?", 5), expected, text)

    def test_silence_and_end_of_input_mean_no(self):
        self.assertIs(self.lines.confirm("?", 0.05), False)
        self.keyboard.close()
        self.assertIs(self.lines.confirm("?", 5), False)
        self.assertIsNone(self.lines.next())
        self.assertIs(self.lines.confirm("?", 5), False)  # still closed

    def test_yes_typed_before_the_question_does_not_count(self):
        self.keyboard.write("yes\n")
        time.sleep(0.1)
        self.assertIs(self.lines.confirm("?", 0.1), False)

    def test_stop_acts_at_once_and_drops_what_was_waiting(self):
        self.keyboard.write("dance\nplease STOP now\n")
        deadline = time.monotonic() + 2
        while not self.stops and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertEqual(self.stops, [1])  # nobody was asking for a line
        self.keyboard.write("sit\n")
        self.assertEqual(self.lines.next(), "sit")


try:
    import anthropic
except ImportError:
    anthropic = None


@unittest.skipUnless(anthropic, "needs the anthropic package")
class RealLibrary(AgentTest):
    """The real Claude library, talking to a pretend Claude API on this Mac."""

    def serve(self, *replies):
        from http.server import BaseHTTPRequestHandler, HTTPServer
        replies, self.received = list(replies), []
        test = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                test.received.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                status, body = replies.pop(0)
                data = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        from agent.claude import connect
        return connect(api_key="test-key", base_url=f"http://127.0.0.1:{server.server_port}", max_retries=0)

    def message(self, stop, *content):
        return 200, {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6", "content": list(content),
                     "stop_reason": stop, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}

    def test_a_whole_request(self):
        claude = self.serve(self.message("tool_use", {"type": "tool_use", "id": "toolu_1", "name": "do_command", "input": {"name": "sit"}}),
                            self.message("end_turn", {"type": "text", "text": "It sat."}))
        Brain(claude, self.dog, self.said.append).request("sit please")
        self.assertEqual(self.fake.played(), [SIT_DOWN])
        self.assertIn("It sat.", self.text())
        first, second = (body for _, body in self.received)
        self.assertEqual((first["model"], first["tools"]), ("claude-opus-5-6", TOOLS))
        self.assertEqual(second["messages"][:1], first["messages"])
        self.assertEqual(second["messages"][2]["content"][0]["tool_use_id"], "toolu_1")

    def test_no_credentials(self):
        from agent.claude import connect
        with tempfile.TemporaryDirectory() as home, mock.patch.dict(os.environ, {"HOME": home}, clear=True):
            with self.assertRaisesRegex(ClaudeError, "sign"):
                connect(base_url="http://127.0.0.1:9", max_retries=0)([{"role": "user", "content": "hi"}])

    def test_errors_become_plain_words_without_the_key(self):
        error = {"type": "error", "error": {"type": "x", "message": "bad test-key"}}
        for status in (400, 401, 429, 500):
            claude = self.serve((status, error))
            with self.assertRaises(ClaudeError) as caught:
                claude([{"role": "user", "content": "hi"}])
            self.assertNotIn("test-key", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
