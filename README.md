# Hengbot Sirius: local control and notes

Control a [Hengbot Sirius](https://www.kickstarter.com/projects/hengbot/sirius-the-worlds-most-dynamic-robotic-dog-for-endless-fun) robot dog from a Mac, by typing or by voice, over its local network API. This repo also collects what I have learned about programming the robot: how to connect, the API, the built-in actions, the safety traps and who else is working on it.

This is an unofficial hobby project. It is not affiliated with or endorsed by Hengbot.

> [!WARNING]
> **An earlier version of this program made a real dog jump violently and fall over.** It lost track of the dog's posture and played a getting-up move on a dog that was most likely already standing, with repeated stops and resets on top. That has been fixed, but **the fixes have been tested only on a simulated dog so far.**
>
> - Try everything with `--simulate` first.
> - Run the real dog on a non-slip floor, unplugged, with clear space around it and someone within reach. Keep fingers away from the legs.
> - **There is no network emergency stop.** A stop command can be lost, and can take 2 to 3 seconds to work. To cut power, hold the back button for 3 seconds while supporting the body.
>
> The full account is in the [verification log](docs/verification-log.md). Use this at your own risk.

## What is here

| Path | Contents |
|---|---|
| [`sirius/`](sirius/) | The control program: typed and voice commands, with a simulated dog |
| [`tests/`](tests/) | Tests, which never contact a real robot |
| [`docs/`](docs/) | Reference: connecting, safety, 110 REST routes, 224 built-in actions, troubleshooting |
| [`reports/`](reports/) | A sourced programming guide to the Sirius |
| [`research_notes/`](research_notes/) | The raw notes behind that guide |
| [`tools/sirius-control-panel/`](tools/sirius-control-panel/) | An unmodified copy of [Dan Speers' web control panel](https://github.com/dspeers/sirius-control-panel) |
| [`CLAUDE.md`](CLAUDE.md) | Instructions for the AI coding assistant used on this project |

## The control program

You hold the space bar, say something like "sit then shake", and let go. Speech is recognised on the Mac by [whisper.cpp](https://github.com/ggml-org/whisper.cpp), with no cloud service. In rehearsal on an M1 Max, words were understood about 0.35 seconds after releasing the key.

**Commands:** stand, sit, lie down, look left, look right, hello, wave, dance, stretch, bark, good dog, shake right, and stop. Up to three can be chained with "then".

**It deliberately does not walk.** Walking commands are recognised and refused.

### How it tries to stay safe

- Only stop interrupts a move. Anything else said while the dog is busy is ignored.
- The robot's API answers "success" even when it ignores a request, so the program checks which action is really playing.
- Playing an action from the wrong posture can flip the dog. Before every move the program compares the pose the dog is holding with the pose that move starts from, and refuses if they differ.
- If the pose is not one it knows, as after a stop midway, nothing moves until the dog has been restarted.
- It checks that the dog is upright before each move.

### Requirements

- A Sirius on the same network. I have used only firmware **2.4.5**; other versions may behave differently.
- Python 3.10 or newer, with no packages to install. Tested only on 3.15.
- For voice: macOS, `ffmpeg`, `whisper-cpp` and a speech model.

```bash
brew install ffmpeg whisper-cpp
mkdir -p ~/.cache/whisper.cpp
curl -L -o ~/.cache/whisper.cpp/ggml-small.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin
```

### Try it without a robot

```bash
git clone https://github.com/enigmeow/hengbot.git
cd hengbot
python3 -m sirius do --simulate "sit then shake"
python3 -m sirius talk --simulate --mic default
python3 -m tests
```

### Use it with a robot

Read [docs/safety.md](docs/safety.md) first. The built-in address is my dog's, so set yours:

```bash
export SIRIUS_HOST=192.168.1.50              # your robot's address
python3 -m sirius status                     # read-only
python3 -m sirius do "look left"             # one typed command
```

Get typed commands working one at a time before trying voice:

```bash
python3 -m sirius mics                       # find your microphone
python3 -m sirius talk --mic "part of its name"
```

In `talk`, hold **space** to speak. **s** stops and **q** quits. The program turns off the dog's autonomous behaviour and leaves it off unless you pass `--resume-autonomy`. All options, the design and how to add commands are in [docs/control-program.md](docs/control-program.md).

### Watch it with a camera (early)

`vision/` finds the dog in a fixed camera's picture by comparing it with the empty floor, and measures its tilt from the red rings on its legs. It only watches. It names standing, sitting and lying in saved videos of my dog, but that has not been tried live. It needs `ffmpeg` and macOS; setup is in [docs/vision-plan.md](docs/vision-plan.md).

```bash
uv venv && uv pip install -r vision/requirements.txt
.venv/bin/python -m vision background        # with the floor empty
.venv/bin/python -m vision watch
```

## Documentation

| Read this | For |
|---|---|
| [Safety and firmware](docs/safety.md) | What to know before it moves or you update it |
| [Connecting](docs/connect.md) | Wi-Fi, hotspot, SSH, USB, VPN problems |
| [REST API](docs/rest-api.md) and [all routes](docs/rest-routes.md) | Payloads, responses, motion, camera |
| [Built-in actions](docs/actions.md) | Every action file on the robot |
| [Other interfaces](docs/websocket-udp-ros.md) | WebSocket, UDP and ROS 2, not tested here |
| [Camera plan](docs/vision-plan.md) | Watching the dog with a camera |
| [Troubleshooting](docs/troubleshooting.md) | Symptoms and fixes |
| [Ecosystem](docs/ecosystem.md) | Other projects, vendor docs and community |
| [Programming guide](reports/Hengbot%20Sirius%20programming%20guide.md) | The long version, with sources |

Two things worth knowing early:

- **The robot's API has no password.** Anyone on the same network can control it. Never forward its ports to the internet.
- **Be careful with firmware updates.** Some owners report that 2.4.8 bricked their robots. See the safety page.

## How reliable is this?

The notes describe **one robot on firmware 2.4.5**, seen at the end of 2026. The docs try to keep three things apart: what was observed on this robot, what other owners report, and what the vendor claims. The [verification log](docs/verification-log.md) lists what was tested and what is still open.

Most of the code and documentation was written with [Claude Code](https://claude.com/claude-code), so check anything important before relying on it.

## Status

Early and experimental. Next is retesting the fixes on the real dog, one typed command at a time.

## License

[MIT](LICENSE) for the work in this repo. `tools/sirius-control-panel/` is by Dan Speers, under [its own MIT license](tools/sirius-control-panel/LICENSE). Hengbot and Sirius are names belonging to their owner.
