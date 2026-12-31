"""python3 -m agent: type requests to Claude, which moves a pretend dog."""
import sys

from sirius.robot import RobotError

from .brain import Brain
from .dog import STOP_LOST, STOP_SENT, Dog, simulated
from .lines import Lines


def say(text):
    print(text, flush=True)


def main():
    try:
        from .claude import connect
    except ImportError:
        say("This needs the Claude library: python3 -m pip install -r agent/requirements.txt")
        return 1
    fake, controller = simulated(log=say)
    try:
        lines = Lines(sys.stdin, lambda: say(STOP_SENT if controller.stop() else STOP_LOST))
        brain = Brain(connect(), Dog(controller, lines.confirm), say)
        say("PRETEND DOG: nothing real will move.\n"
            "What you type, and the pretend dog's state, go to the Claude API, which bills your API account.\n"
            "Type a request. stop works at any time. quit ends.")
        while (text := lines.next()) is not None and text.lower() not in ("q", "quit", "exit"):
            brain.request(text)
        return 0
    except RobotError as exc:
        say(f"Error: {exc}")
        return 1
    except KeyboardInterrupt:
        say("Cancelled.")
        return 130
    finally:
        if controller.busy:
            controller.stop()
        fake.close()


if __name__ == "__main__":
    sys.exit(main())
