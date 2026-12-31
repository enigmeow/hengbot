# Verification log and open questions

Add a dated entry whenever something is tested on this robot, then update the page it affects.

## 2026-12-31, firmware 2.4.5

- Found the robot at 192.168.2.152. The first attempt failed because a VPN had the route.
- Ports, read-only endpoints and version recorded in [robot.md](robot.md) and [rest-api.md](rest-api.md).
- `/ota/check` timed out. The robot's log confirms its request to the update server failed. `/ota/status` was `IDLE`, so nothing was installing.
- Control panel reviewed and started. The user drove the robot and reported success, with poor walking on a slippery floor.
- Saved the route map and action list to `docs/robot/`.
- Contract test: 10 of 11 passed. `ai/credentials/status` returned 404; that route is not in the 2.4.5 route map.

No motion commands were sent by Claude. SSH, WebSocket and UDP were not used.

## 2026-12-31, control program (simulated dog only)

- Wrote `sirius/`. Tests pass, and talk mode was rehearsed with the simulated dog and recorded computer speech: about 0.35 s from releasing the key to understanding, with the `small` model.
- **Not yet tried:** the real dog, the real microphone, or real key release. The dog was off the network.
- ffmpeg's `-fflags nobuffer` drops the first seconds of audio. Do not add it back.
- whisper.cpp: `-nt` on long recordings drops or repeats sentences.

## 2026-12-31, first run on the real dog

- The user ran `do "look left then look right"`. The dog looked left, then right, as intended.
- Timings from the dog's `action_player_node` log: it starts an action 6 to 22 ms after receiving it. Reset takes 2.0 s, each look 2.5 s, with about 0.15 s between steps.
- REST replies took about 20 ms (median of 40), with one slow reply that failed shortly after boot.
- Pausing autonomy makes the dog play its own reset action. Ours then queues as well, so the reset started twice; the second was cut off after 0.2 s by the next step. Harmless here, but it wastes time on the first command.
- REST plays actions at priority 1. With autonomy paused, nothing overrode them.
- After boot, `/battery/status` reports "Waiting for first battery data" for a while.
- Microphones: the macOS default was the MacBook's built-in mic, which gave pure silence (level 0). The C920 webcam gave 1392, so `talk` now uses it by default.
- The user then ran `talk` with the webcam and reported that it worked. Which commands were spoken was not recorded.

## 2026-12-31, the dog jumped violently and fell (our program's fault)

About 11:31 local time, in `talk`. Sequence from the dog's log:

1. "Lie down" started, was stopped 0.2 s later, and the full-power reset (`stand_default_returnPosition_brief`) was forced twice over the cut-off move.
2. The next "lie down" request was **rejected** because the reset was still running, but REST still answered success. The program counted it as done and believed the dog was lying down.
3. "Stand up" then played the lying-to-standing move, most likely on a dog that was already standing. It was cut off after 0.2 s and two more resets were forced over it.

The same stutter happened with "sit" and "stand up" at 11:15 without a reported fall.

Causes: (a) phantom repeat commands, most likely key repeats from holding space plus reused audio (inferred from the 0.2 s spacing); (b) a new command interrupted the running move; (c) unknown posture triggered an automatic reset; (d) REST success was trusted.

Fixes, tested on the simulated dog only: only stop interrupts; the playing file is checked; nothing moves from an unknown posture; reset only when the user asks; repeats are swallowed and audio is never reused; an upright check runs before each move.

Afterwards: idle, upright, front legs 44 to 46 °C against 32 °C at the back, battery 32%. The user checked it afterwards and found no damage.

## Open questions

1. Are `/transform/head` and `/transform/body` in degrees or radians?
2. Does the 2.4.5 WebSocket use uppercase or lowercase names?
3. What happens to walking when the connection drops? Test only with someone ready to catch it.
4. What do the gait modes change, and which copes best with a slippery floor?
5. Which edition and hardware batch is this?
6. Does any USB port enumerate on a Mac?
7. Is the reset action safe from a settled lying or sitting posture? Forced over a cut-off move, it is not.
8. Does stock voice send audio to the cloud on 2.4.5?

## Next steps

1. With the dog charged and off the charger, retest one typed command at a time before using `talk` again.
2. React to something, such as turning the head toward a detected face.
3. After 2027-01-02, recheck the vendor portal for the Core API reference, pose units and update guidance.
4. Ask Hengbot support for a recovery kit that matches 2.4.5.
