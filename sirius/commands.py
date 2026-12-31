"""What the dog can be told to do, and how words map to it.

To add a command, add a Command here. tests/test_commands.py checks that its
action exists on the robot and starts from the right posture.
"""
import re
from collections import deque
from dataclasses import dataclass

STAND, SIT, SIT_HAPPY, LIE, SLEEP = "stand", "sit", "sit_happy", "lie", "sleep"

# The robot's own "return to standard stance" action, at full power. Only for a settled,
# upright robot, and only when the user asks: after an interruption it made the robot jump.
RESET = "stand_default_returnPosition_brief.avi"

# Playing an action from the wrong posture can flip the robot, so changes go through these.
TRANSITIONS = {
    (STAND, SIT): "stand_default_sit_default_default_trans.avi",
    (SIT, STAND): "sit_default_stand_default_default_trans.avi",
    (STAND, SIT_HAPPY): "stand_default_sit_happy_default_trans.avi",
    (SIT_HAPPY, STAND): "sit_happy_stand_default_default_trans.avi",
    (STAND, LIE): "stand_default_lie_default_default_trans.avi",
    (LIE, STAND): "lie_default_stand_default_default_trans.avi",
    (SIT, LIE): "sit_default_lie_default_default_trans.avi",
    (LIE, SIT): "lie_default_sit_default_default_trans.avi",
    (STAND, SLEEP): "stand_default_lie_sleep_soft_off_001_trans.avi",
    (SLEEP, STAND): "lie_sleep_stand_default_stretch_trans.avi",
}


@dataclass(frozen=True)
class Command:
    name: str
    posture: str
    phrases: tuple
    action: str | None = None  # None: just move to the posture


COMMANDS = (
    Command("stand", STAND, ("stand up", "stand", "get up", "wake up")),
    Command("sit", SIT, ("sit down", "sit")),
    Command("lie down", LIE, ("lie down", "lay down", "lie", "lay")),
    Command("sleep", SLEEP, ("go to sleep", "sleep", "nap", "bedtime")),
    Command("look left", STAND, ("look left", "look to the left", "look to your left"),
            "stand_default_lookLeft_brief.avi"),
    Command("look right", STAND, ("look right", "look to the right", "look to your right"),
            "stand_default_lookRight_brief.avi"),
    Command("hello", STAND, ("say hello", "say hi", "hello", "hi"), "stand_default_hello_brief.avi"),
    Command("wave", STAND, ("wave hello", "wave"), "stand_default_waveCelebrate_brief.avi"),
    Command("dance", STAND, ("dance",), "stand_default_dance001_brief.avi"),
    Command("stretch", STAND, ("stretch",), "stand_default_stretch_brief.avi"),
    Command("bark", STAND, ("bark", "speak"), "stand_default_shortBark_brief.avi"),
    Command("good dog", STAND, ("good boy", "good girl", "good dog"),
            "stand_default_lookPleasedWithOneself_brief.avi"),
    Command("shake left", SIT_HAPPY, ("shake your left paw", "shake left paw", "shake your left", "shake left", "left paw"),
            "sit_happy_shakeLeftHand_brief.avi"),
    Command("shake right", SIT_HAPPY, ("shake your right paw", "shake right paw", "shake your right", "shake right", "right paw",
                                       "shake your paw", "shake", "paw"),
            "sit_happy_shakeRightHand_brief.avi"),
)

STOP = "stop"
STOP_WORDS = ("stop", "freeze", "halt")
WALK_WORDS = ("walk", "forward", "backward", "turn left", "turn right", "come here", "run", "follow")
NEGATIONS = ("don't", "do not", "never")
MAX_WORDS = 25
MAX_COMMANDS = 3

_PHRASES = sorted(((p, c) for c in COMMANDS for p in c.phrases), key=lambda pc: -len(pc[0]))


def _find(phrase, text):
    return re.finditer(rf"(?<![\w']){re.escape(phrase)}(?![\w'])", text)


def _has(words, text):
    return any(True for w in words for _ in _find(w, text))


def parse(text):
    """Return (commands, note). commands is STOP, or a list in spoken order."""
    text = re.sub(r"[\[(].*?[\])]", " ", text)  # Whisper notes such as [music]
    text = " ".join(re.sub(r"[^\w' ]", " ", text.lower().replace("’", "'")).split())
    if _has(STOP_WORDS, text):
        return STOP, ""
    if not text:
        return [], "heard nothing"
    if len(text.split()) > MAX_WORDS:
        return [], "too long to be a command"
    if _has(NEGATIONS, text):
        return [], "ignored, because it says not to"
    if _has(WALK_WORDS, text):
        return [], "walking is not enabled yet"
    found, taken = [], set()
    for phrase, command in _PHRASES:  # longest first, so "sit down" beats "sit"
        for match in _find(phrase, text):
            span = set(range(*match.span()))
            if not span & taken:
                taken |= span
                found.append((match.start(), command))
    found = [c for _, c in sorted(found, key=lambda f: f[0])]
    if not found:
        return [], "not a command I know"
    if len(found) > MAX_COMMANDS:
        return [], f"more than {MAX_COMMANDS} commands at once"
    return found, ""


def route(start, goal):
    """Transition files that lead from one posture to another."""
    queue, seen = deque([(start, [])]), {start}
    while queue:
        here, files = queue.popleft()
        if here == goal:
            return files
        for (a, b), name in TRANSITIONS.items():
            if a == here and b not in seen:
                seen.add(b)
                queue.append((b, files + [name]))
    raise ValueError(f"no route from {start} to {goal}")


def plan(commands, posture):
    """Turn commands into [(action file, posture afterwards)]."""
    steps = []
    if posture is None:
        raise ValueError("posture is unknown")
    after = {name: b for (_, b), name in TRANSITIONS.items()}
    for command in commands:
        steps += [(name, after[name]) for name in route(posture, command.posture)]
        posture = command.posture
        if command.action:
            steps.append((command.action, posture))
    return steps
