# Gotchas

Read this before working on the real dog. All seen on this robot (firmware 2.4.5) on 2026-12-31 and 2027-01-01 unless marked. Details: [verification-log.md](verification-log.md).

## Moving

- **"Success" only means the request arrived.** It says so for a play it ignores and for a walk it never starts. Check `/action/status` for plays, and that `/transform/status` changes for walks.
- **Never play a move from the wrong pose, or over another move.** This made it jump and fall.
- **A new session cannot take over a dog that is lying or sitting.** The program refuses, on purpose. Do "lie down" and "stand" in one session, or switch the dog off and on so that it stands up.
- **After we take over, its own behaviour stays paused.** It will not lie down by itself on low battery. Say so to the user whenever a session ends.
- **It moves by itself at other times:** it stands up after a boot, stretches and bows. Wait until it stands still before taking over. `/action/status` does not show these moves.
- **Never write to `/device_modbus/*` topics or services, or to servo registers.** Motor torque is in the same buffer, and there may be no way to read back or undo it.
- **The dog's ROS programs use channel 71 (`ROS_DOMAIN_ID`), only inside the dog, and settings in `/root/cyclonedds.xml`.** An SSH login as root gets all that by itself, a service does not. Without it a program starts and hears nothing. See `onboard/joints-dds.xml`.
- **systemd hides the folder of a service with `DynamicUser` and `RuntimeDirectoryPreserve` from all others** (`/run/private`). A file there cannot signal another service. A container without systemd does not show this.
- **Anything on the mat that touches or passes behind the dog in the webcam picture becomes part of its outline**, and the webcam check then names no pose. A box well apart from it is fine.
- **While it walks, its heading swings by about 5 degrees.** At rest it is steady to 0.1. So measure a turn only when it stands still.
- **Measured joints at rest do not change at all**, for 44 s in one recording. Judge whether they are fresh by the whole block of 85 numbers.
- **`data_age_ms` of the distance sensor is the age of the message, not of the picture.** A stuck sensor looks fresh. Compare pictures: real ones never repeat exactly.
- **The distance sensor says `valid` for 2047, which means nothing in range.** Its lower two rows see the floor and jump while the dog sways. A bigger thing in front hides the floor in them.
- **A walk back of 0.8 s can go about 25 cm** and leave the dog turned, so that the camera check says "unsure". Push it straight by hand, holding the body.
- **Standing up from a sit is a forward leap,** about 0.14 of the camera picture's width. Repeating it walks the dog off the mat.
- **The first walk command after a boot plays a reset move** of about 2.8 s (`/motor/mode` goes from 0 to 1). **Then the dog walks as that command told it, until `/gait/stop`.** One backward command moved it about 20 cm and turned it 15 degrees.
- **A walk command does not end by itself.** Whatever sends one must stop it even if it hangs or crashes.
- **A walk stopped 0.8 s after the command may do nothing.** Count from when the legs move.
- **One tilted reading is not a fall.** Landing jolts do it. Ask for several in a row.
- A stop can take 2 to 3 s to act.
- **Keep pets away from the mat.** A cat walked up to the dog during a session. The camera check stops the next move, not one already playing.
- **Before a restart: cable out, dog on the mat, someone beside it.** It moves by itself afterwards. Restarted while standing, it froze and stayed standing (seen by the user on 2027-01-01); its legs did not go limp. Switching the power off may be different. Once it was found lying on its belly, still plugged in, some minutes after a start, in a pose our program does not know. Don't start a move from there; restart it instead.

## Readings

- `/transform/status` is the pose it is told to hold, not a measurement.
- The charging flag is wrong. Use the sign of `current`; near 0 at full charge, so a plugged-in dog can look unplugged. Clearly negative, about -1.7 to -2.0 A when standing, means it runs on battery.
- Battery falls quickly with it on: 73% to 35% in about 25 minutes, with two reboots and a few moves.

## Connection

- **The link goes silent for 2 to 12 s, several times a minute when there is little traffic.** Two vendor programs cause nearly all of it by keeping the one radio chip busy: `network_config_node` runs `nmcli dev wifi` in a loop, which makes both Wi-Fi interfaces scan about every 30 to 35 s, and `bluetooth_controller_node` searches for a controller without end. With both paused and Bluetooth off, silences fell from 3.5 to 0.4 a minute and came back afterwards (two runs of about 5 minutes). Pausing only the first was not enough. Our sessions now do this by themselves ([onboard.md](onboard.md)); expect one gap of 2 to 4 s about every 2 minutes even then. Busy traffic hides most silences, so test with one ping every 5 s. Do anything time-critical on the dog, through the helper ([onboard.md](onboard.md)).
- **Wi-Fi power saving switches itself back on,** probably at a reconnect: NetworkManager's `default-wifi-powersave-on.conf` asks for it.
- Did not help: tying the dog to its strongest access point, and stopping the hotspot. Stopping `hostapd` also ends the vendor node's log until a restart. `hciconfig hci0 down` alone lasts only about 40 s: the vendor's software brings Bluetooth back. It stays down while `bluetooth_controller_node` is paused.
- During a session ask only the helper, not the API over Wi-Fi.
- Each SSH login takes 4 to 9 s because it loads the ROS setup. Log in once and keep it open.
- A VPN can take over the route. See [connect.md](connect.md).

## The dog's Linux

- Ubuntu 22.04, Python 3.10, systemd, git already there. Files in `/opt` and our service survive a reboot.
- **The journal keeps only warnings and worse.** A service needs `SyslogLevel=warning` or its messages vanish.
- **The hardware clock forgets the time at every reboot.** It starts in November 2023 and the time service corrects it after about 28 s. Now and then it jumps to 2030 instead: the vendor's `run.sh` and chrony correct it at the same moment, so the missing 3.1 years are added twice. `chronyc makestep` as root repairs it, and our `dogbot` service does that while it waits. Never use wall-clock time for safety, and don't trust log dates near a boot.
- The robot's own logs are in `/var/log/sirius_robot/nodes/`. They show what it really did with a command; read them before believing our program.
- After asking for a reboot, the API still answers for some seconds. Compare `/proc/sys/kernel/random/boot_id`.

## Screen and microphone

Details: [screen-and-mic.md](screen-and-mic.md).

- The recording status says `is_recording: true` even when it is stopped. Read the message beside it.
- About a quarter of the recorded sound was missing in both tests.
- Other programs on the dog listen to the microphone channel too. Ask the user before every recording.

## Camera

- **Take a new empty-mat picture whenever the background has been touched** (`python -m vision background`). A shift in the blanket too small to notice made 319 of 1128 pictures "unsure"; a new picture cut that to 19.
- The mat hides the grey lower legs, so a standing dog can measure close to a lying one. Never loosen the "lying" rule without rechecking the saved videos: naming a standing dog as lying is the dangerous mistake.
- A dog turned away from the camera looks shorter. Keep it side-on.
- Pose limits come from one dog, one camera spot and one day.

## Our own mistakes to avoid

- "Our program said done" and "the dog did it" are different claims. Check the video and the dog's log before reporting a move as working.
- Test a theory before building on it: the clock service was wrong, and Wi-Fi scans were dismissed too early on one measurement.
- **The pose check only fits one distance.** Put the dog at the back of the mat, close to the blanket, side-on with its head to the left. Nearer to the camera, a lying dog is "unsure" or even "standing" (seen 2027-01-01).
- **Never take over a sitting or lying dog.** Taking over makes the vendor's program play its reset, which assumes a standing dog (its log shows it each time). If a session stops while the dog sits or lies, run `tools/watched_session.py --onboard stand`: it sends nothing before the move, and only works if the dog is exactly as the last session left it. Otherwise restart the dog.
