# Gotchas

Read this before working on the real dog. All seen on this robot (firmware 2.4.5) on 2026-12-31 unless marked. Details: [verification-log.md](verification-log.md).

## Moving

- **"Success" only means the request arrived.** It says so for a play it ignores and for a walk it never starts. Check `/action/status` for plays, and that `/transform/status` changes for walks.
- **Never play a move from the wrong pose, or over another move.** This made it jump and fall.
- **A new session cannot take over a dog that is lying or sitting.** The program refuses, on purpose. Do "lie down" and "stand" in one session, or switch the dog off and on so that it stands up.
- **After we take over, its own behaviour stays paused.** It will not lie down by itself on low battery. Say so to the user whenever a session ends.
- **It moves by itself at other times:** it stands up after a boot, stretches and bows. Wait until it stands still before taking over. `/action/status` does not show these moves.
- **Standing up from a sit is a forward leap,** about 0.14 of the camera picture's width. Repeating it walks the dog off the mat.
- **The first walk command after a boot can play a reset move** of about 2.8 s instead of walking (`/motor/mode` goes from 0 to 1). It shifts the dog and looks like a walk.
- **A walk stopped 0.8 s after the command may do nothing.** Count from when the legs move.
- **One tilted reading is not a fall.** Landing jolts do it. Ask for several in a row.
- A stop can take 2 to 3 s to act.

## Readings

- `/transform/status` is the pose it is told to hold, not a measurement.
- The charging flag is wrong. Use the sign of `current`; near 0 at full charge, so a plugged-in dog can look unplugged.
- Battery falls quickly with it on: 73% to 35% in about 25 minutes, with two reboots and a few moves.

## Connection

- **The link goes silent for 2 to 10 s, several times a minute when there is little traffic.** One cause is proven: the vendor's `network_config_node` keeps running `nmcli dev wifi`, which makes the radio scan about every 35 s, and every scan seen came with a silence. Pausing that program stopped the regular scans, but not all silences. The rest is not explained; Bluetooth searches on the same chip are the best candidate. Busy traffic hides most of it, so test with one ping every 5 s. Do anything time-critical on the dog, through the helper ([onboard.md](onboard.md)).
- Did not help: tying the dog to its strongest access point, and stopping the hotspot. Stopping `hostapd` also ends the vendor node's log until a restart. `hciconfig hci0 down` lasts only about 40 s: the vendor's software brings Bluetooth back.
- During a session ask only the helper, not the API over Wi-Fi.
- Each SSH login takes 4 to 9 s because it loads the ROS setup. Log in once and keep it open.
- A VPN can take over the route. See [connect.md](connect.md).

## The dog's Linux

- Ubuntu 22.04, Python 3.10, systemd, git already there. Files in `/opt` and our service survive a reboot.
- **The journal keeps only warnings and worse.** A service needs `SyslogLevel=warning` or its messages vanish.
- **The hardware clock forgets the time at every reboot.** It starts in November 2023 and the time service corrects it after about 28 s. Once it then jumped to 2030 for some minutes. Never use wall-clock time for safety, and don't trust log dates near a boot.
- The robot's own logs are in `/var/log/sirius_robot/nodes/`. They show what it really did with a command; read them before believing our program.
- After asking for a reboot, the API still answers for some seconds. Compare `/proc/sys/kernel/random/boot_id`.

## Camera

- **Take a new empty-mat picture whenever the background has been touched** (`python -m vision background`). A shift in the blanket too small to notice made 319 of 1128 pictures "unsure"; a new picture cut that to 19.
- The mat hides the grey lower legs, so a standing dog can measure close to a lying one. Never loosen the "lying" rule without rechecking the saved videos: naming a standing dog as lying is the dangerous mistake.
- A dog turned away from the camera looks shorter. Keep it side-on.
- Pose limits come from one dog, one camera spot and one day.

## Our own mistakes to avoid

- "Our program said done" and "the dog did it" are different claims. Check the video and the dog's log before reporting a move as working.
- Test a theory before building on it: the clock service was wrong, and Wi-Fi scans were dismissed too early on one measurement.
