"""Command line: python3 -m sirius {status,do,type,hear,mics,talk}"""
import argparse
import os
import sys
import threading
import time
import wave

from . import speech
from .commands import COMMANDS, STOP, parse
from .controller import Controller
from .fake import FakeRobot
from .keys import Keys, wait_for_end
from .poses import STAND, matches
from .robot import DEFAULT_HOST, Robot, RobotError, Unreachable

LOW_BATTERY = 0.3
STOPPING = "  Stop accepted. It can keep moving for 2 to 3 seconds."
DEFAULT_MIC = "C920"  # the webcam on this desk; override with --mic or SIRIUS_MIC


def show_status(robot):
    robot.ping()
    try:
        charge, charging = robot.battery()
    except Unreachable:
        raise
    except RobotError as exc:
        raise RobotError(f"{exc}\nThe dog is probably still starting up. Try again in a few seconds.") from exc
    temps = robot.temperatures()
    print(f"Battery {charge:.0%}{' (charging)' if charging else ''}, mode {robot.mode()}, "
          f"legs up to {max(temps.values(), default=0)} °C")
    if charging:
        print("It is plugged in. Unplug it before it moves.")
    if charge < LOW_BATTERY:
        print("Battery is low. Charge it soon.")


def confirm(args):
    if args.yes or args.simulate:
        return
    input("Dog on the floor, unplugged, clear space, within reach? Press Enter to continue, Ctrl-C to cancel. ")


def handle(controller, text, epoch=None):
    """Act on some words. Returns True if something was started."""
    commands, note = parse(text)
    if commands == STOP:
        print(STOPPING if controller.stop() else "  Stop failed!")
    elif not commands:
        print(f"  ({note})")
    else:
        print("  -> " + ", then ".join(c.name for c in commands))
        return controller.submit(commands, epoch)
    return False


def finish(controller, args):
    if controller.busy:
        controller.stop()
    if not controller.took_over:
        return
    try:
        if not matches(controller.robot.pose(), STAND):
            print("The dog is not standing, so the next session can't take over. Switch it off and on first.")
    except RobotError:
        pass
    if args.resume_autonomy:
        controller.robot.set_autonomy(True)
        print("Autonomous behaviour is back on.")
    else:
        print("Autonomous behaviour stays paused. Use --resume-autonomy to turn it back on when finishing.")


def cmd_status(robot, args):
    show_status(robot)


def cmd_do(robot, args):
    text = " ".join(args.words)
    commands, note = parse(text)
    controller = Controller(robot)
    if commands == STOP:  # no questions, no preparation
        stopped = controller.stop()
        print(STOPPING if stopped else "Stop failed!")
        return 0 if stopped else 1
    if not commands:
        print(f"({note})")
        return 1
    show_status(robot)
    confirm(args)
    try:
        if not controller.prepare():
            return 1
        if handle(controller, text):
            controller.wait()
    finally:
        finish(controller, args)


def cmd_type(robot, args):
    """Typed commands in one session. Stop works while the dog is moving."""
    show_status(robot)
    confirm(args)
    controller = Controller(robot)
    try:
        if not controller.prepare():
            return 1
        print("Say: " + ", ".join(c.name for c in COMMANDS) + ", or stop. quit ends. Say stand before you quit.", flush=True)
        for line in sys.stdin:
            if line.strip().lower() in ("q", "quit", "exit"):
                break
            if line.strip():
                handle(controller, line)
                sys.stdout.flush()
    finally:
        finish(controller, args)


def cmd_hear(robot, args):
    """Transcribe a 16 kHz mono WAV and show what it would do. Never contacts the robot."""
    whisper = speech.Whisper(args.model)
    try:
        for name in args.files:
            with wave.open(name) as w:
                if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (speech.RATE, 1, 2):
                    print(f"{name}: needs to be 16 kHz mono 16-bit")
                    continue
                pcm = w.readframes(w.getnframes())
            if not speech.is_speechlike(pcm):
                print(f"{name}: too quiet or too short, ignored")
                continue
            start = time.monotonic()
            text = whisper.transcribe(pcm)
            took = time.monotonic() - start
            commands, note = parse(text)
            result = commands if commands == STOP else ", ".join(c.name for c in commands) or f"({note})"
            print(f'{name}: "{text}" -> {result} [{took:.2f}s]')
    finally:
        whisper.close()


def cmd_mics(robot, args):
    """Show each microphone and how loud it is right now. Nothing is kept."""
    for index, name in speech.microphones():
        mic = None
        try:
            mic = speech.Microphone(("-f", "avfoundation", "-i", f":{index}"))
            mic.wait_ready(8)
            mic.start()
            time.sleep(args.seconds)
            result = f"level {speech.level(mic.finish()):.0f}"
        except speech.SpeechError as exc:
            result = str(exc).splitlines()[0]
        finally:
            if mic:
                mic.close()
        print(f"  {name}: {result}", flush=True)
    print(f"Speech needs a level of at least {speech.MIN_LEVEL}. Talk while this runs to compare them.")


def cmd_talk(robot, args):
    show_status(robot)
    device, name = speech.choose_microphone(args.mic, speech.microphones())
    print(f"Microphone: {name}")
    print("Loading speech recognition...")
    whisper = mic = None
    try:
        whisper = speech.Whisper(args.model)
        mic = speech.Microphone(("-f", "avfoundation", "-i", device))
        mic.wait_ready()
        confirm(args)
        controller = Controller(robot)
        try:
            if not controller.prepare():
                return 1
            talk_loop(controller, whisper, mic, args.tail)
        finally:
            finish(controller, args)
    finally:
        if mic:
            mic.close()
        if whisper:
            whisper.close()


def talk_loop(controller, whisper, mic, tail):
    print("Say: " + ", ".join(c.name for c in COMMANDS))
    print("Hold SPACE and speak, then let go.  s = STOP  q = quit")

    def understand(pcm, epoch, released):
        try:
            text = whisper.transcribe(pcm)
        except speech.SpeechError as exc:
            print(f"  {exc}")
            return
        heard = time.monotonic() - released
        print(f'  "{text}"  [{heard:.2f}s after you let go]')
        handle(controller, text, epoch)

    with Keys() as keys:
        while True:
            key = keys.get(0.5)
            if not mic.running:
                print("The microphone stopped.")
                return
            if key == " ":
                mic.start()
                print("Listening...")
                key = wait_for_end(keys, tail=tail)
                released = time.monotonic() - tail
                pcm = mic.finish()
                if key is None:
                    if speech.is_speechlike(pcm):
                        threading.Thread(target=understand, args=(pcm, controller.epoch, released), daemon=True).start()
                    else:
                        print(f"  (too quiet or too short: {len(pcm) / 2 / speech.RATE:.1f}s, level {speech.level(pcm):.0f}, "
                              f"needs {speech.MIN_LEVEL}. See: python3 -m sirius mics)")
            if key in ("s", "S", "\x1b"):
                print(STOPPING if controller.stop() else "  Stop failed!")
            elif key in ("q", "Q", "\x04"):
                return


def main(argv=None):
    options = argparse.ArgumentParser(add_help=False)
    options.add_argument("--host", default=os.environ.get("SIRIUS_HOST", DEFAULT_HOST))
    options.add_argument("--interface", help="network interface to use, such as en0, if a VPN hides the dog")
    options.add_argument("--simulate", action="store_true", help="use a pretend dog")
    options.add_argument("--model", default="small", help="Whisper model: base, small, large-v3-turbo")
    options.add_argument("--yes", action="store_true", help="skip the floor check question")
    options.add_argument("--resume-autonomy", action="store_true", help="let the dog act on its own when finished")
    parser = argparse.ArgumentParser(prog="sirius", description="Control a Hengbot Sirius robot dog.")
    sub = parser.add_subparsers(required=True)
    sub.add_parser("status", parents=[options], help="battery, mode, temperature").set_defaults(run=cmd_status)
    p = sub.add_parser("do", parents=[options], help='run typed words, such as: do "sit then shake"')
    p.add_argument("words", nargs="+")
    p.set_defaults(run=cmd_do)
    sub.add_parser("type", parents=[options], help="type commands one at a time").set_defaults(run=cmd_type)
    p = sub.add_parser("hear", parents=[options], help="show what recordings would do, without moving")
    p.add_argument("files", nargs="+")
    p.set_defaults(run=cmd_hear)
    p = sub.add_parser("mics", parents=[options], help="list microphones and their sound levels")
    p.add_argument("--seconds", type=float, default=2)
    p.set_defaults(run=cmd_mics)
    p = sub.add_parser("talk", parents=[options], help="hold space to give voice commands")
    p.add_argument("--mic", default=os.environ.get("SIRIUS_MIC", DEFAULT_MIC), help="part of a microphone name, or default")
    p.add_argument("--tail", type=float, default=0.2, help="seconds to keep recording after you let go; raise it if last words get cut off")
    p.set_defaults(run=cmd_talk)
    args = parser.parse_args(argv)

    fake = FakeRobot() if args.simulate else None
    robot = Robot("127.0.0.1", fake.port) if fake else Robot(args.host, interface=args.interface)
    try:
        return args.run(robot, args) or 0
    except (RobotError, speech.SpeechError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        if isinstance(exc, Unreachable) and not fake:
            print("Is the dog on? If a VPN is on, try --interface en0. See docs/connect.md.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nCancelled.")
        return 130
    finally:
        if fake:
            fake.close()


if __name__ == "__main__":
    sys.exit(main())
