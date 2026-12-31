"""One conversation with Claude: words in, tool calls out. It knows nothing about the network."""

MAX_CALLS = 8  # to Claude, for one request

SYSTEM = """You control a small robot dog for its owner, who types requests to you. Turn each request into the dog's known commands.

- You have only the commands in do_command. The dog cannot walk or do anything else here. If a request needs more, say so briefly, and offer something close if there is one.
- The program asks the owner to approve every move and shows them the steps, so don't ask for approval yourself.
- Do only what was asked for, one command at a time.
- Say something happened only if a tool result says so. After a stop, never say the dog has stopped: it may still be moving.
- You cannot see the dog. Its posture is what it was told to hold, not a measurement.
- Answer in one or two short plain sentences."""


class ClaudeError(Exception):
    """Claude could not be reached or would not answer. The text is safe to show."""


class Brain:
    def __init__(self, claude, dog, say):
        """claude(messages) returns the API's message, or raises ClaudeError."""
        self.claude, self.dog, self.say = claude, dog, say
        self.messages = []  # only ever added to: Claude's thinking blocks depend on what came before

    def request(self, text):
        self.dog.new_request()
        if self.dog.ended:
            self.say(self.dog.ended)
            return
        self.messages.append({"role": "user", "content": text})
        for _ in range(MAX_CALLS):
            try:
                reply = self.claude(self.messages)
            except ClaudeError as exc:
                self.say(f"Claude is unavailable, so nothing new will start: {exc}")
                return
            if reply.stop_reason not in ("end_turn", "tool_use"):
                self.say(f"Claude's answer was incomplete ({reply.stop_reason}), so I ran nothing from it.")
                return
            self.messages.append({"role": "assistant", "content": reply.content})
            if not self.dog.check_stop():
                for block in reply.content:
                    if block.type == "text" and block.text.strip():
                        self.say(f"Claude: {block.text.strip()}")
            if reply.stop_reason == "tool_use":
                self.messages.append({"role": "user", "content": [self._use(b) for b in reply.content if b.type == "tool_use"]})
            if self.dog.ended:
                self.say(f"Request over. {self.dog.ended}")
                return
            if reply.stop_reason == "end_turn":
                return
        self.say(f"Request over. The limit is {MAX_CALLS} calls to Claude for one request.")

    def _use(self, block):
        text, error = self.dog.use(block.name, block.input)
        return {"type": "tool_result", "tool_use_id": block.id, "content": text, "is_error": error}
