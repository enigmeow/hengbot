# Our control program

`sirius/` controls the dog by voice or typed words. It uses only Python's standard library, plus `ffmpeg` for the microphone and `whisper-server` for speech. Speech is processed on this Mac.

**Status: caused a fall on 2026-12-31. The fixes are tested only on the simulated dog.** Before that, typed commands worked on the real dog (look left, look right). The user also reports voice working, using the webcam microphone. See [verification-log.md](verification-log.md).

## Use

Run from the repo folder, with the dog on the floor, unplugged and within reach.

```bash
python3 -m sirius status                          # read-only
python3 -m sirius do "look left then look right"  # typed
python3 -m sirius talk                            # voice
python3 -m sirius talk --simulate                 # practise without the dog
python3 -m sirius mics                            # list microphones and sound levels
python3 -m sirius hear recording.wav              # show what a recording would do
```

In `talk`: hold **space** and speak, then let go. **s** or Esc stops, **r** resets to standing, **q** quits. If macOS cannot see the key being held, press space once to start and again to finish.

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
| `commands.py` | Commands, phrases, postures and transitions. No I/O |
| `controller.py` | Runs steps in the background; stop and posture logic |
| `robot.py` | REST client |
| `speech.py` | Microphone and Whisper |
| `keys.py` | Hold-to-talk key |
| `fake.py` | Simulated dog |
| `__main__.py` | Command line |

Postures matter: playing an action from the wrong posture can flip the dog. The controller tracks posture and plays the dog's own transitions between them. At the start it checks that the dog is upright and standing. After a stop or a failure the posture is unknown and nothing moves until you set the dog upright and ask for a reset (**r** in `talk`, `--reset` with `do`).

## Adding a command

1. Pick an action from [actions.md](actions.md) whose name starts with a posture we support: `stand_`, `sit_happy_`, `sit_` or `lie_`.
2. Add a `Command` to `COMMANDS` in `sirius/commands.py`.
3. Run `python3 -m unittest`. It checks that the action exists and matches the posture.
4. Try it with `do --simulate`, then on the dog.

Later ideas: short self-ending walks, a wake word, and a language model for free-form requests.
