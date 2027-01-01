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

## 2026-12-31, read-only SSH look (by a second Claude session)

- Root login works on 2.4.5. `/root/VERSION` reads 2.4.5. System details and the `/root` layout are in [robot.md](robot.md).
- That session reports that it wrote nothing and restarted nothing. Its second look, also read-only, added the programs and load in robot.md. The only remote connection at that moment was its own; that does not show the dog never contacts outside servers.

## 2026-12-31, first real run of the pose check: refused, nothing sent

- "Look left" was attempted at 33% battery. The dog was lying down by itself, so `prepare()` refused and sent no commands.
- **`/action/status` does not show the dog's own actions.** It said idle with an empty file name while the player's log shows `stand_lowbattery_idle`. "Not playing" therefore does not mean the dog is still.
- **Gap in our code:** `prepare()` accepts a dog that is sitting or lying and "not playing" as left over from our last command, without pausing its behaviour. This dog held the exact lying pose for about 0.9 s while acting on its own, so a slightly later start could have been accepted. Fixed the same day, tested on the simulated dog only: it takes over only from standing, and "settled" now also means the pose is holding still.
- With a low battery the dog switches to its own low-battery behaviour: it lies down, grooms and gets up by itself.
- The player blends into a move's first pose: the commanded pose slid smoothly from the end of grooming to lying over about 2 s, then stood up in about 0.7 s.
- Not answered yet: whether the last frame is kept after one of our moves, and whether swaying stops once its behaviour is paused.

## 2026-12-31, read-only pose and timing checks (by the second session)

- With the dog's own behaviour on and `/action/status` idle, the commanded body height swayed from 138.8 to 158.4 in 9 samples over about 2 minutes. `poses.identify()` returned None in 6 of the 9 (standing score 1.06 to 1.52; over 1 is refused). Not measured with its behaviour paused. Do not loosen the tolerance to get round this without looking at the data.
- 655 `GET /action/status` requests: no errors, median 22 ms, slowest 135 ms.

## 2026-12-31, camera: still photos of the dog, switched off

- Comparing with a picture of the empty mat outlined the whole lying dog, and both red leg rings were found inside the outline. Searching the whole picture for red had failed. Details in [vision-plan.md](vision-plan.md).
- The camera program sends nothing to the dog. It has not been run live, and has not seen the dog move, stand or sit.
- All 71 tests pass, on drawn scenes and the simulated dog.

## 2026-12-31, camera: first live test, dog switched off

- 20 s with a lift by hand: still, moving and put-down were seen at 30 frames a second. Flickering afterwards was fixed and checked on the saved video only. No tilt while an arm was in view. Details in [vision-plan.md](vision-plan.md).

## 2026-12-31, fitness checks and a simulated agent (simulated dog only)

- The controller now checks battery, charging and leg temperature before taking over and before each move, and sends a stop after an unexpected error.
- `agent/` lets Claude pick commands for the simulated dog. It has not yet talked to the real Claude API.
- **Not seen on the real dog:** whether the current falls to about 0 when it is full and still plugged in, which would hide that from the charging check.

## 2026-12-31, first real move by the fixed program: "look left" worked

- Battery 93%, unplugged, legs 29 to 30 °C, standing after switching itself on. The user saw it stretch by itself, stop when the program took over, then look left. The video and the dog's reported pose agree.
- Taking over took about 5 s, the move about 2.5 s, and the program called it done 4.3 s after sending it.
- **Answered:** its own swaying stops once its behaviour is paused (no movement seen by the camera for about 3 s before the move and 10 s after it), and `/transform/status` returns to the standing pose after this move and stays there (height 161.6 for 5 s). Checked for this one move only.
- The move turns and leans the body too (yaw up to about 0.23, roll about -0.19 in the reported pose).
- Its behaviour stays paused afterwards, as designed.

## 2026-12-31, "sit then stand" on the real dog: sat correctly, then a false fall alarm

- It sat down in about 1 s. Straight after, one tilt reading said "not upright", so the program reported a fall, sent a stop and did not play "stand". 0.1 s later the reading was normal, and the video shows a proper sit.
- Likely cause: the jolt of landing. The sensor measures jolts as well as gravity, and we read it once. Sitting still, z reads 7.9; under 4 counts as not upright.
- Fixed, on the simulated dog only: after a move it counts as a fall only if five readings over 0.4 s agree. The check before a move still refuses on one bad reading.
- The commanded pose after the real sit matches our sit pose.
- **Gap:** the program only takes over a standing dog, so after a stop in a sit it cannot stand it up again. Switch it off and on.

## 2026-12-31, "sit then stand" worked on the real dog

- Battery 91%, unplugged, legs 33 °C. Taking over took about 6 s, because it was stretching; sit and stand together took 5.4 s including the checks. Every pose check passed, and there was no false fall alarm. The video agrees, with no slip or stumble visible in the frames looked at.
- The camera program, run afterwards on the new video, named it standing, sitting, standing, with "unsure" during the two changes. This video was not used to tune it.
- That is one run. The fall check has not been tried on a real fall.
- Twice in this session the dog took more than 4 s to answer a request. Not explained. A stop could be late in the same way.

## 2026-12-31, camera check, lying down, and a helper on the dog

- `watch` ran live for 30 s with the dog standing still: standing in 891 of 901 pictures, unsure in the first 10.
- "Lie down" worked on the real dog and matched the stored lying pose. The camera program said "unsure", so the session stopped there as designed and "stand" was not tried. Pose naming needs work for this lying pose.
- The dog went quiet for about 4 s once more, at 15:05. In 4 minutes of logging on both sides afterwards there was no such pause: 1126 answers, slowest 0.36 s. Cause still unknown.
- Its own `network_config_` program asks for the Wi-Fi list about twice a second, and the chip scans in pairs roughly every 30 s. Answers during scans were no slower than at other times, so this is not shown to be the cause. Wi-Fi power saving is on.
- Installed `sirius-helper` as a boot service (docs/onboard.md). Git was already on the dog. After `kill -9` systemd started it again. A beat and its answer took 0.15 s (median), 0.25 s at most, over 37.
- Rebooted the dog: the helper started by itself about 8 s into the boot. The dog stood up by itself about 90 s after the reboot command.
- Connecting failed three times in the first minutes. Each SSH login loads the ROS setup from `/root/.bashrc`, which took 9.1 s when measured, and our limit was 10 s. It is now 40 s.
- About 33 s into that boot the system clock jumped forward to February 2030, after the dog's time service (chrony) had set it correctly. It was right again within about 4 minutes, without our help. What makes it jump was not found.
- A second reboot: helper up by itself again, no jump. The hardware clock forgets the time at every reboot (it reads 1970), so a boot service that set the time from it could not work and was removed. The dog starts in November 2023 and chrony corrects it at about 28 s.
- First move through the helper: "lie down" worked and matched the stored pose. The camera said "unsure" because the dog had turned partly away, so "stand" was not tried. Rule since widened, checked only on saved videos.

## 2026-12-31 evening, stand up and what looked like a first walk

- Battery 98%, legs 24 °C. "Lie down" then "stand" both worked through the helper, and the video shows a clean stand-up. The camera said "unsure" afterwards, so the session reported a failure: the outline missed the grey lower legs, and a moved blanket added bits. Rule corrected.
- Walk command, backwards for 0.8 s at speed 0.45, in `ground` mode: the dog moved from 0.41 to 0.46 across the picture. Its own log (`/var/log/sirius_robot/nodes/`) shows this was mostly or only its reset move: the first walk command after a boot switches the motors to walking mode (`/motor/mode` 0 to 1) and plays `stand_default_returnPosition_brief.avi`, about 2.8 s in all.
- Later, already in walking mode, the same 0.8 s command was logged as received but the dog did not move, and our program said "done". It now counts time from when the legs move, and fails if they don't.
- Sit, stand, lie down, stand in one session: all worked, with the camera agreeing before and after each. Standing up from a sit is a forward leap of about 0.14 of the picture's width.
- With that fix, the first real walk: motors already in walking mode, 0.8 s counted from the first leg movement, from 0.31 to 0.45 across the picture, ending in the stand pose. No slip or stumble seen in the pictures looked at.
- Just before it, the link went silent for about 5 s and the helper refused to start the walk, as designed. The silences are still unexplained.
- Two more requests over the direct Wi-Fi route timed out after 4 s. The session now asks only the helper.
- The empty-mat picture is out of date. The camera wavered between standing and unsure for about 24 s before that session could start. With a new picture taken at 17:42, the same video went from 319 unsure pictures of 1128 to 19. Take a new one whenever the background has been touched.

## 2026-12-31, Claude Code on the dog

- Claude Code 2.1.358 installed for a separate user `claude` without admin rights, with its own checkout in `/home/claude/hengbot`. It starts; nobody has logged in to it yet. For development and diagnostics, not for moving the dog. The simulated-dog tests are very slow there: 7 took 40 s while it was installing.

## 2026-12-31, looking for the silences

- Seen from the dog (by the Claude session there): its computer kept running through the silences, and its Wi-Fi link had not dropped since boot. Wi-Fi, its hotspot and a constant Bluetooth search share one radio.
- Exact silences in the evening's sessions: 17:34:26, 17:39:06, 17:43:52 and 17:49:06, each 4 to 5 s. Five of eleven recorded sessions that day had one.
- Test at 18:20 to 18:29, dog plugged in and still, Wi-Fi power saving off: webcam alone, 14 logins alone, both together. No silence; slowest answer 0.46 s.
- Not explained. Still different in the sessions: the dog unplugged, power saving on, moves and their commands.

## 2026-12-31 night, more on the silences

Measured on the dog by the Claude session there, one ping to the router every 2 s, dog plugged in and still. "Silence" is pings lost or over 1 s late.

| Condition | Silences a minute | wlan0 scans |
|---|---|---|
| Unchanged, 9 min | 3.4 | 17 |
| Hotspot off, Bluetooth off for the first 39 s only, 11 min | 3.6 | 19 |
| Also tied to one access point, 9 min | 4.4 | 16 |
| Same, 4.8 min | 3.3 | 7 |
| Same, `network_config_node` paused, 4.5 min | 2.4 | 2 |
| Same, running again, 7.7 min | 4.2 | 15 |

- The scans every 35 s stopped with the pause and came back as soon as it ended, so that program causes them. The silences did not stop.
- Six of the 11 silences in the pause had no scan or reconnection; all six fell almost wholly in Bluetooth searches, which run 64% of the time. That could still be chance (about 1 in 15).
- The Mac's pings to the router were never lost, so the fault is between the router and the dog.

### Both programs paused and Bluetooth off

Access point tie removed first. `network_config_node` and `bluetooth_controller_node` stopped with SIGSTOP and `hci0` down for 5 minutes, resumed by a timer on the dog. The first 30 s after each switch are left out.

| | Before, 4.3 min | Paused, 4.5 min | After, 11.1 min |
|---|---|---|---|
| Silences a minute | 3.5 | 0.4 | 3.4 |
| Share of time silent | 33% | 3% | 24% |
| wlan0 scans | 7 | 0 | 19 |
| Mac's pings missed or over 1 s late | 21 of 48 | 0 of 59 | 16 of 59 |

- The two silences left in the pause each ended at a scan on `wlan1`, the hotspot's interface.
- `hci0` stayed down for the whole pause, and both programs ran normally afterwards.
- Not known: how much Bluetooth causes alone. One run only; repeat it in the next real session, unplugged and moving.
- Wi-Fi power saving was found on again, at an unknown time, so runs from different hours do not compare strictly.

### The quiet radio service on the dog

`sirius-quiet` at f781403, dog standing still and plugged in. Nothing moved.

| Test | Result |
|---|---|
| Normal session | Quiet during it, normal after it |
| `kill -9` of the script | Restored within 4 s |
| Mac's program frozen | Restored within 30 s, because the helper hung up first |
| No renewal at all | Restored after 48 s |

Second measurement, Mac's pings every 5 s, missed or over 1 s late: 9 of 60 before, 3 of 60 quiet (none missed, slowest 3.2 s), 18 of 62 after. So the gain is repeatable, but the quiet part was not free of silences this time.

The same run measured on the dog, one ping to the router every 2 s, 30 s after each switch left out:

| | Before, 4.8 min | Quiet, 4.6 min | After, 5.6 min |
|---|---|---|---|
| Silences a minute | 3.1 | 0.4 | 2.7 |
| Share of time silent | 17% | 2% | 16% |
| wlan0 scans | 8 | 0 | 5 |

- In both quiet runs, every silence left ended within about a second of a scan on `wlan1`. In this run they came every 2 minutes and lasted 2 to 4 s.
- Not tested: moves while quiet, a quiet time much over 5 minutes, and the one-hour limit.

## 2027-01-01, dogbot starts at boot

- Reboot by `systemctl reboot`, dog unplugged and lying on the mat. It answered pings again about a minute later.
- `sirius-helper` and `ros2_launch` started 6 s after boot, `dogbot` after 32 s, once the clock had been corrected. No service needed a second try.
- dogbot went on with its last conversation. Remote control refused a message about 1 minute after boot and was listed as online before 2 minutes.
- The hotspot came back after a restart, as expected. `sirius-quiet` stayed off, as designed.

## 2027-01-01, first session with moves and a quiet radio

- 08:05, unplugged, on the mat, user beside the dog: sit, stand, lie down, stand all done, with the camera agreeing each time.
- 331 readings in 27.7 s, longest gap 0.18 s, no errors. Short: a gap is expected only about every 2 minutes, so this does not prove there are none.
- Both vendor programs and Bluetooth were back to normal afterwards.
- 08:02, an earlier try: a cat walked in front of the camera, the camera became unsure, and the session ended before any move.

## 2027-01-01, screen and microphone

- A message and a GIF of ours were sent to the face screen; the user saw the GIF blinking and saying hello. `stop_gif` removed it.
- Microphone: 13 s in a quiet room, and 13 s with loud music beside the dog. Both reached the Mac, and the music was about ten times louder. About 27% of the sound was missing both times. Speech was not tested.
- No other program on the dog had a connection to the outside during the recordings.

## 2027-01-01, second reboot of the day

- Dog on battery, reboot at 08:19, answering pings at 08:20:15. The helper, the vendor's programs and dogbot all came back by themselves.

## 2027-01-01, first start without ten vendor programs

- Restart at 08:37, dog on battery and standing. It froze and stayed standing during the restart.
- After 76 s: 23 vendor programs running, none of the ten. Load 8.9, against more than 20 at the earlier starts.
- Screen, sound and camera functions are still offered; not used yet. Ports 8088, 8080 and 8765 answer.
- The clock jumped to 2030. `chronyd` stepped it by 98,214,025 s, and the vendor's `run.sh` added the same again a moment later. `chronyc makestep` put it right.
- **No Wi-Fi silences.** Mac, 5.5 min from 08:41: 0 of 66 pings missed or over 1 s, slowest 0.32 s. Logger on the dog, 6 min from 08:42: 0 silences and no lost ping, against 3.1 to 3.5 a minute the day before. No scan on wlan0; wlan1 still scanned every 2 min, this time without a silence. `sirius-quiet` was not running.
- Not a clean comparison: one run, soon after a start, and the signal was much better (-34 dBm against about -60). Runs at -47 dBm the day before still had 3 to 4 silences a minute, so the signal alone does not explain it. To be repeated.
- Load some minutes later: 7 to 9, much as before. The shorter list makes the start lighter, not clearly the running dog.
- Bluetooth is still switched on and discoverable, but no longer searches.
- Moves at 08:51 through the helper: sit and stand done, camera and dog agreed. Lie down was carried out properly too, but the camera said "unsure" and the session stopped itself as designed. The dog stood much closer to the camera than before and turned towards it: lying, it was 0.54 of the picture high instead of 0.36. The limits in `vision/pose.py` only fit the farther spot. Checked again on the saved film, the lying dog was even named "standing", so the camera alone must never decide. Back at the farther spot, the camera named it "lying" at once (0.33 high). It could not be made to stand again, because a session only starts from standing; nothing was sent, and it stayed lying.

## 2027-01-01, filmed restart with time from Cloudflare only

- Restart at 10:18 while lying, on battery, filmed with `tools/watched_reboot.py`. It held its pose the whole time and got up by itself 70 s after the restart was asked for, in one move of about 4 s, without sliding. After that it moved by itself every 20 to 25 s.
- Network: gone 36 s after the restart was asked for, back after 64 s.
- The clock was corrected once, 30.5 s after the start, and did not jump to 2030. The vendor's script was satisfied after 0.07 s by the stand-in for `ntpdate`.
- The film did not end by itself, because it waited for a dog that stands still. Its moves of its own make that rare.
- The blanket moved when the dog was pushed against it, and the camera check then said "unsure" for a dog standing in a good place. A new picture of the empty mat is needed after that.

## 2027-01-01, standing up without a restart, and a film from both cameras

- At 10:31 and 10:38 the session ended after the first sit, because the camera check was too strict: it asked for a slope of 48° and a fixed height, and the sits had 46° and, farther away, less height. Now only slope and shape count. 153 of 153 pictures of sitting are named right, and nothing else is called sitting.
- **At 10:54 the dog stood up from sitting without a restart,** 16 minutes after the session that left it there. That first time the note of its pose was written by hand from the recording, because the old helper did not keep one. Nothing was sent before the move.
- In the same session: sit, stand, lie down, stand, all done, filmed by the webcam and by the dog, side by side and in step. The helper then wrote its own note.
- The last camera check said "unsure", rightly: the blanket behind the dog had slid down while the dog lay still.
- Not tested yet: a real refusal. Standing up from lying was tested later that day.

## 2027-01-01, stricter check before standing up without a restart (simulated dog only)

- Two reviews found that `Controller.resume` compared only the pose the dog was told to hold. On the pretend dog, the old code stood up a dog that had been tipped by 8 degrees, and one whose mode had been changed.
- Now it also compares the measured tilt and both modes, and a program has to ask for it. A tilt that is not a number stops it too.
- The helper also reports tilt, the 4x4 distance sensor and the battery current, so that every session records them.
- In the two old logs with tilt (245 readings, dog swaying), measured and commanded pitch differed by 0.5 and 1.6 degrees on average, single readings by up to 6.7, roll by up to 10.
- A second review of that code found five more problems, each confirmed by a failing test and fixed: a slow distance sensor would have ended sessions, small tilts could add up over sessions without a move, a move during the measurement went unnoticed, one bad tilt reading hid the pose, and a new Mac program with the old helper would have gone on by the pose alone.
- All tests pass. **Not installed on the dog.** Until then the Mac refuses to go on from a low pose: restart the dog instead. Not known: how much the real tilt drifts while it sits or lies for a long time, whether the motor mode changes by itself, and how long the distance sensor takes to answer.

## 2027-01-01, new helper installed (11:58)

- Version 021c201 copied to `/opt/hengbot` without GitHub, helper restarted, nothing moved. Only our own connection is in its log since this start.
- 69 reports in 15 s, none with an error, 0.22 s apart, longest gap 0.25 s. Now with tilt, distances and current (-1.35 standing, unplugged).
- Distance sensor: 5 ms an answer, slowest 31 ms. While the dog moved by itself, single cells changed by 1.3 to 2 m within seconds.
- While its own behaviour runs, tilt swings by more than 10 degrees. Compare it only at rest.

## 2027-01-01, first session with tilt and distances (12:06)

Sit, stand, lie down, stand through the new helper: all done, the camera agreed each time. At rest:

| Pose | Measured tilt | Told | Distance sensor, middle of the lowest row |
|---|---|---|---|
| Stand (three times) | -3 to 1.5° | -3 to 0° | 200 to 236 mm |
| Sit | -39° | -35° | about 1,800 mm |
| Lie | -4° | -2° | 31 mm, and the same in the row above |

- So tilt shows sitting, and the lowest rows tell standing from lying. One session, one place. Something a few centimetres in front of a standing dog would probably look like lying.
- At rest the tilt is steady: medians of 8 readings differ by less than 0.1°. The jumps of 10° and more seen before came while the dog was moving or swaying. The limit of 5° has plenty of room, seen over seconds; longer rests are not measured.
- Battery current does not tell the poses apart: -1.2 to -2.0 standing, -1.3 to -1.7 sitting, -1.5 to -2.9 lying.
- 2047 in the distance sensor means "nothing in range", though it says `valid`.
- At 12:01 one walk back of 0.8 s moved the dog by 0.28 of the picture's width, roughly 25 cm, estimated from its own length. Its motors were not in walking mode, so it played its reset move first. It then stood turned by a little, its outline sloped 19.2° (limit 18.5), and the session ended itself. Turning it straight by hand fixed that.

## 2027-01-01, standing up without a restart, with the stricter check (12:12)

- Four sessions, each with its own login: sit; stand up; lie down; stand up. All done, the camera agreed each time. **The first time the real dog stood up from lying without a restart.**
- Between the sessions, 11 to 13 s apart, the measured tilt changed by at most 0.04° (limit 5°). Both modes stayed the same.
- Naming the pose from tilt and the distance sensor alone, on the resting reports of five sessions: 242 reports, none wrong, 4 standing ones "unsure". The rule was made after seeing the first of these sessions, all in one place, so this is a good sign and not a proof.
- Battery: 97% at 12:01, 83% at 12:14.
- Not tested on the real dog: a refusal, and a rest of many minutes.

## 2027-01-01, a box in front of the distance sensor (12:25)

The dog stood still, a person held a shoebox-sized box at roughly these distances. Readings are the nearest one in the upper two rows.

| Box | Reading in mm | Seen |
|---|---|---|
| None | 589 to 605 (the door frame) | |
| 12 inches from the nose | 396 to 397 | 13 of 13 |
| 9 inches | 264 to 301 | 13 of 13 |
| 6 inches | 217 to 218 | 13 of 13 |
| 2 inches | 93 to 114 | 12 of 12 |
| On the floor, 12 inches from the front feet | 351 to 396 | 13 of 13 |
| On the floor, 4 inches from the front feet | 81 to 99 | 9 of 9 |

- At nose height it reads roughly 5 to 10 cm more than the distance from the nose, so it probably sits behind the nose. The box was held by hand, so this is not exact.
- The box never made a standing dog look like a lying one. Lying reads 31 mm in the lowest row with the upper rows clear (over 530); a box fills all rows. Closer than 2 inches, and something low such as a paw or a shoe, were not tried.
- Only one box was tried; its colour and surface were not noted. Not tried: black, shiny, glass, thin table legs, a cat, the edge of a step, and anything while the dog walks.

## 2027-01-01, walking forwards with a distance stop (simulated dog only)

- Written test first: without the stop, ten of the new tests failed, as they should.
- The limits come from recordings of the real dog. In the walk back at 12:01 the upper two rows of the sensor never read under 430 mm, while the lower two jumped with the swaying. The lowest reading of the lower two without anything in front was 129 mm, standing.
- The rule, run over those recordings, flags all 73 readings with the box at the measured places. Without the box it flags some too, mostly because the door frame really was 430 to 450 mm away. So near that door frame it will refuse to walk.
- **Nothing of this has run on the real dog.** Not known: how far and how fast it walks forwards, how long it takes to stop, and whether its own front feet come into view.
- A second session reviewed it and found gaps, each reproduced by a failing test and fixed: a picture could be 0.8 s old, a walk of 1 s could last 3.5 s if the legs were seen to move late, one old picture ended the distance reports for the session, and one stray cell ended a walk. A forward walk now ends at most 0.5 s after its planned length, counted from the first command.

## 2027-01-01, distance pictures and motor numbers, real dog, no moves of ours

- Installed cb10c32 at 12:44: clean, active, 68 reports in 15 s without errors. The dog stood and moved a little by itself.
- **The age that `/sensor/tof` gives is that of the message, not of the picture.** It said 0 to 35 ms, while the same picture stayed for 81 ms on average and 235 ms at worst. So a stuck sensor would look fresh, and the age limit in cb10c32 does not notice it. Fixed after that by comparing the pictures: in 867 pairs, 0.22 s apart, the real sensor never repeated one exactly.
- Measured joint positions found, see [motors-and-simulation.md](motors-and-simulation.md).
- Where it stood, the upper rows read 406 to 450 mm, so it would refuse to walk forwards from there.

## 2027-01-01, first step forwards, real dog

- Installed 72d963c at 12:51. Own behaviour had turned the dog and brought it close to the blanket, so the user placed it again.
- 12:52: sit, stand, lie down, stand, all done and agreed by the webcam, with the joints recorded.
- 12:55: first `forward`, 0.5 s. **The step went forwards, but the dog ended further back than it began.** In order, from the film, the heading and the distance sensor:
  - Reset move for 2.7 s, in place.
  - Then 1.3 s walking backwards, about 20 cm, turning 15 degrees to the right. We had sent one backward command to start the reset, and it went on until our stop.
  - Then the step: about 0.8 s of leg movement, 3 cm by the picture, 7 cm by the distance sensor, turning 5 degrees to the right.
  - The session ended itself, because the camera was unsure of the pose and the dog was further right than before.
- So a walk command does not end by itself. Until now we had relied on that if an answer hangs. Since then, on the pretend dog only: a second thread stops the walk if a round of checks takes over 0.5 s, systemd stops it if the helper dies, and the wait for the reset is 3.2 instead of 4 s.
- The distance stop never had to act. It still has not been seen working on the real dog.

## 2027-01-01, naming the pose from measured joints alone (offline, today's recordings)

- Installed 6b86938 at 13:02, with the new ExecStopPost. 71 reports in 15 s, no errors, no movement.
- The middle of the 12 leg joints for standing, sitting and lying was learned from the 12:52 session. A pose counts if no joint is more than 120 steps (10.5 degrees) away from it. Standing and sitting, the closest two, are 379 steps apart.
- At rest in the same session: 208 of 208 samples agreed with the webcam.
- At rest in the 12:55 session, which it had not learned from: 172 samples, all named standing. The webcam said standing in 112 and was unsure in 60, because the dog had turned. So this works where the background method does not.
- Not shown yet: sitting and lying in a second session, other days, a dog that is held, pushed or has slipped. One resting reading was 129 steps away from standing, so the limit of 120 is tight.
- To use it live, the helper needs the numbers from a ROS topic. Written the same day, on the Mac only: [onboard.md](onboard.md#measured-joints-onboardjointspy). In a container with ROS 2 Humble and a pretend motor program it gave ten readings a second, at most 0.1 s old, as a user without rights.
- Installed on the dog at 13:14, while it charged. It took three tries, each found by measuring and not by an error message: systemd hid the helper's signal file from the reader, then the reader was not on the channel of the dog's ROS programs (71). At 13:21: joints in 115 of 117 reports, the first after 0.4 s, all named standing, as the dog was. No moves.
- The limit is now 170 steps instead of 120, because the dog stood up to 113 steps differently after a walk.

## 2027-01-01, pose from joints in a second session, and the distance stop with a close box (13:24 to 13:39)

- Sit, stand, lie down, stand through the helper, with the live joint reader: all done. At rest the joints named the pose right in all 87 reports (62 standing, 13 sitting, 12 lying), also in the 16 where the webcam was unsure. Furthest joint from its usual place: standing 91 steps, sitting 12, lying 13; the limit is 170.
- **Box in front, 248 mm from the sensor, about 20 cm from the nose: it refused to walk, and nothing moved** (no joint changed by even one step, the heading stayed the same).
- The first try did not count: a tape measure on the mat joined the box and the dog into one outline, the webcam check found no pose, and the step was never requested.
- Then one step of 1 second toward the box, from 496 mm (13:48). It ran its full time and ended by itself on time, 462 mm from the box. **The distance stop did not act and did not have to**: nothing came nearer than 450 mm. Joints, dog and webcam agreed on standing before and after.
- By the webcam it went forward about 4 cm, by the sensor 3.5 cm, and turned about 4 degrees right. For the first half second the legs move but the dog does not get forward; after that it does roughly 8 cm a second. So a step of 1 second covers hardly more than one of half a second (3 cm by the webcam at 12:55).
- The pretend dog walks at full speed at once, so it promised a stop that the real dog did not need. To predict distances, set its `lag` to 0.5 and its `pace` to 80.
- Within steps of 1 second the check before each step does most of the work. The stop during a walk matters for longer walks.
- **Then the distance stop acted during a walk, for the first time on the real dog** (13:52). One step of up to 1 second from 462 mm: at 436 mm the dog ended the walk by itself and came to rest at 425 mm, upright, all three agreeing on standing. It had walked about 4.5 cm by the webcam. The step was nearly over by then, so this shows that the stop works, not how much it saves.
- Asked again from 426 mm, it refused and stayed still (joints within 5 steps, heading the same).
- **All three steps forwards today turned the dog right, by 5, 4 and 5 degrees.** After the last one, part of the sensor's picture already looked past the box. So it needs steering before longer walks.
- Not shown yet: the stop in a longer or faster walk, other objects, and something that appears suddenly.

## Open questions

1. Are `/transform/head` and `/transform/body` in degrees or radians?
2. Does the 2.4.5 WebSocket use uppercase or lowercase names?
3. What happens to walking when the connection drops? Test only with someone ready to catch it.
4. What do the gait modes change, and which copes best with a slippery floor?
5. Which edition and hardware batch is this?
6. Does any USB port enumerate on a Mac?
7. Is the reset action safe from a settled lying or sitting posture? Forced over a cut-off move, it is not.
8. Does stock voice send audio to the cloud on 2.4.5? Being looked into since 2027-01-01.
9. Why is about a quarter of the microphone's sound missing?
10. Why does the dog sometimes drop off the Wi-Fi and rejoin?

## Next steps

0. Report the measured joint positions from the helper, and find out which number is which joint during ordinary moves.
1. Done: the cause of the silences is known and the quiet radio is installed. Still to do: a session of several minutes with moves.
2. Repeat the walk on another day. The four-move session has now worked on two days.
3. Check fall detection, by camera and by the dog's tilt sensor. It has never seen a real fall.
4. Connect voice (`sirius talk`) to the helper instead of the API over Wi-Fi.
5. After 2027-01-02, recheck the vendor portal for the Core API reference, pose units and update guidance.
6. Ask Hengbot support for a recovery kit that matches 2.4.5, and report the radio problem to them.
7. Switch off vendor programs we do not need, after checking what depends on each.
