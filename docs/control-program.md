# Our control program

`sirius/` controls the dog by voice or typed words. It uses only Python's standard library, plus `ffmpeg` for the microphone and `whisper-server` for speech. Speech is processed on this Mac.

**Status: caused a fall on 2026-12-31. The fixed program has since done "look left" and "sit then stand" on the real dog. The first sit raised a false fall alarm; after a fix, the next run was clean. Everything else is tested only on the simulated dog.** Before that, typed commands worked on the real dog (look left, look right). The user also reports voice working, using the webcam microphone. See [verification-log.md](verification-log.md).

## Use

Run from the repo folder, with the dog on the floor, unplugged and within reach.

```bash
python3 -m sirius status                          # read-only
python3 -m sirius do "look left then look right"  # typed
python3 -m sirius type                            # typed, one session
python3 -m sirius talk                            # voice
python3 -m sirius talk --simulate                 # practise without the dog
python3 -m sirius mics                            # list microphones and sound levels
python3 -m sirius hear recording.wav              # show what a recording would do
```

In `talk`: hold **space** and speak, then let go. **s** or Esc stops, **q** quits. If macOS cannot see the key being held, press space once to start and again to finish.

Options: `--model base|small|large-v3-turbo` (default `small`), `--mic NAME` (part of a name, or `default` for the macOS input; the webcam C920 unless `SIRIUS_MIC` is set), `--tail 0.4` if last words get cut off, `--interface en0` if a VPN hides the dog, `--host`, `--resume-autonomy`.

macOS asks for microphone access for the terminal app the first time. The microphone stays open while `talk` runs, but audio is kept only while you hold the key, apart from a rolling 0.3 s buffer. Nothing is saved.

## Behaviour

- On start it stops the dog, pauses its autonomy and sets `desktop` mode. Autonomy stays paused at exit unless you pass `--resume-autonomy`.
- **In place only.** Walking words are recognised and refused.
- Only stop interrupts a move. Commands given while the dog is busy are ignored. Up to three can be chained: "sit then shake".
- Stop beats everything, including "don't stop". Speech from before a stop is discarded.
- Sentences with "don't" or "never", and long ones, are ignored.
- It is not an emergency stop. If it prints `STOP NOT CONFIRMED`, pick the dog up.
- Do not use the control panel at the same time; posture tracking would be wrong.

## Design

| File | Role |
|---|---|
| `poses.py` | The four resting poses, and which one the dog is in |
| `commands.py` | Commands, phrases, postures and transitions. No I/O |
| `controller.py` | Runs steps in the background; stop and posture logic |
| `robot.py` | REST client |
| `speech.py` | Microphone and Whisper |
| `keys.py` | Hold-to-talk key |
| `fake.py` | Simulated dog |
| `actionfile.py` | Downloads and decodes the dog's action files. Read-only |
| `__main__.py` | Command line |

Postures matter: playing an action from the wrong posture can flip the dog. The controller never assumes the posture. Before every move it reads the pose the dog is told to hold (`/transform/status`), compares it with the pose that move starts from, and refuses if they differ. It checks again at the end. This is the commanded pose, not a measurement, so it also checks with the IMU that the dog is upright.

If the pose is not one of the four in `poses.py`, for example after a stop midway, nothing moves. Switch the dog off and on: it stands up by itself when it starts. It takes over only from standing, and only once the pose has held still for 2 seconds after its own behaviour is paused. `/action/status` cannot show that, because it leaves out the dog's own actions. So say "stand" before you quit. We never play the reset action, which assumes the dog is already standing.

It also refuses to take over or move when the battery is under 30%, the dog is charging, a leg is at 55 °C or more, or any of those can't be read. **Always unplug it yourself:** near full charge the current can be close to 0, so a plugged-in dog can look unplugged. If the battery or heat limit is reached after it has taken over, support the dog and switch it off, because its own lie-down is paused.

`Controller.run()` returns a `Result`: done, refused, failed or stopped, with the reason and the moves that finished.

Switched off until their poses are understood: shake left and sleep. A stop can take 2 to 3 seconds to take effect.

## Reading action files

```bash
python3 -m sirius.actionfile fetch       # download the actions we use; moves nothing
python3 -m sirius.actionfile show FILE   # tracks, and the range of every motion value
python3 -m sirius.actionfile check       # do poses match where one move follows another?
```

Files go in `action_files/`, which is not in git because they are Hengbot's. The format was decoded by [explorations360](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/PUBLICATION_ACTION_FORMAT_EN.md) on firmware 2.5.5. It works on the 21 files downloaded from this dog on 2.4.5.

## Adding a command

1. Pick an action from [actions.md](actions.md) whose name starts with a posture we support: `stand_`, `sit_happy_`, `sit_` or `lie_`.
2. Add a `Command` to `COMMANDS` in `sirius/commands.py`.
3. Run `python3 -m sirius.actionfile fetch`, then `python3 -m tests`. They check that the action exists and that its first and last frames match the posture.
4. Try it with `do --simulate`, then on the dog.

Later ideas: short self-ending walks and a wake word. [`agent/`](../agent/README.md) lets Claude turn free-form requests into these commands, on the simulated dog only.
