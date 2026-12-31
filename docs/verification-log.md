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

## 2026-12-31, action files decoded, and a correction about the fall

- `GET /action-file/download?filename=NAME` works on 2.4.5. NAME must be bare; a path is refused. All 21 actions we use were downloaded and decoded. The format matches the explorations360 description.
- Files use two sets of axes, turned by 90 degrees and marked by a body yaw near -1.57. Some frames are blank.
- Standing, sitting and lying moves join exactly (within 0.02). **Shake left does not match on paper:** a front foot starts and ends about 133 units from the sitting pose. Its body pitch and foot heights differ too, so it may describe the same pose in another way. Unresolved; treat it as unsafe. Shake right matches. Stand to sleep is off by 10, sleep to stand by 97.
- The reset file **assumes the dog is already standing**. Its first frame is 121 units above the lying body height, and 86 (a back foot) from sitting.
- `GET /transform/status` gives commanded body, head and foot positions, so a pose can be compared with a file's first frame before playing it.

**Correction to the fall entry above.** It says moves were "cut off after 0.2 s". That was when the stop was *requested*. The player's log shows the cancels finished 2.3 s and 3.3 s later, so "lie down" (0.91 s) probably played in full. "Stand up" may not have: afterwards the commanded body height was 40.6, which is that move's lying first frame. The behaviour log also reports lie down as completed at 01:31:21.934.

- The player has a "transition phase" (转换阶段) before some moves, and resets take 1.6 s from standing but 2.5 to 3.6 s after other moves. It probably blends into the first pose. Not confirmed.
- "Stand up" from the lying pose was sent to a dog that had just finished a reset to standing, so it was told to drop 121 units, and it may never have been told to rise again. The IMU reported a shake 0.15 s after that move started, and again at 01:31:34.4.
- Best current explanation: wrong posture tracking caused the violent drop; the repeated stops and resets added to it.

## 2026-12-31, pose check added (simulated dog only)

- Every move is now refused unless the dog's commanded pose matches the move's first frame, and the end pose is checked too. A replay of the fall plays only lie down and stand up, once each, from the right poses.
- Removed our own use of the reset action. Switched off shake left and sleep.
- **Not yet known:** whether `/transform/status` keeps showing a move's last frame once it ends on the real dog. If not, moves will be refused, not played wrongly.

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
