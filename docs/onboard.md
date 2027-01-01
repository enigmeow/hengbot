# The helper on the dog

A small program of ours that runs on the dog, so moves and safety checks do not depend on Wi-Fi. Code: `onboard/`.

## How it works

- The boot service `sirius-helper` runs `onboard/helper.py` from a git checkout in `/opt/hengbot`. It uses the dog's own REST API at 127.0.0.1.
- It waits at a private socket, `/run/sirius-helper/helper.sock`, and opens no network port. The Mac logs in with SSH, and `onboard/bridge.py` joins that login to the socket.
- With nobody connected it asks the robot nothing and moves nothing. Each connection has to take over the dog again.
- The Mac sends a beat five times a second. After 1 s without a fresh one, no new move starts. A move already playing is left to finish, because stopping halfway may be worse.
- A command that arrives more than 1 s late is refused. A stop is always obeyed, but it still has to cross the Wi-Fi: this is not an emergency stop.
- It runs as a restricted user, not root, and can only reach the dog itself.

## Use, from the Mac

| Do | Command |
|---|---|
| Show the dog's state, moves nothing | `.venv/bin/python -m onboard.link` |
| Moves with the camera check. **Moves the dog** | `.venv/bin/python tools/watched_session.py --onboard stand` |
| Walk back to the middle of the picture. **Moves the dog** | `.venv/bin/python tools/watched_session.py --onboard center` |
| One short step forwards, with the distance stop. **Moves the dog.** Tried three times, the stop worked in front of a box, see [verification-log.md](verification-log.md). `"forward 1"` is a step of 1 second, the longest | `.venv/bin/python tools/watched_session.py --onboard forward` |
| Turn on the spot by up to 30 degrees. **Moves the dog.** *Written 2027-01-01, pretend dog only, not installed on the dog* | `.venv/bin/python tools/watched_session.py --onboard "turn left 10"` |

A walk lasts 1.5 s at most, counted from when the legs move. If they have not moved after 2.5 s, it gives up and reports a failure. The helper times and stops it on the dog, and ends it early if the Mac goes quiet, the dog tips over or a stop arrives. If the helper itself crashed mid-walk, nothing would send the stop.

Needs `onboard/requirements.txt` in `.venv`, and the login in `.env`.

Connecting takes 4 to 9 s, and longer just after a boot, because each SSH login loads the ROS setup. The connection then stays open.

The dog's clock can be years wrong for the first minutes after a boot, because its hardware clock forgets the time at every reboot. The helper does not use it, but dates in the log can be wrong.

## Quiet radio during a session

Installed 2026-12-31 and tested standing still, and on 2027-01-01 in one short session with moves.

Two vendor programs make the dog unreachable for seconds at a time ([gotchas.md](gotchas.md)). Since 2027-01-01 they are left out at the start (see below), so this service matters mainly when everything is started again. While `tools/watched_session.py --onboard` runs, the service `sirius-quiet` (`onboard/quiet.py`, as root) pauses those that run and keeps Bluetooth off.

- Meanwhile the Bluetooth controller does not work, and Wi-Fi setup from the phone app probably does not either.
- It ends with the session, or when the Mac goes quiet, or after an hour. Usually the helper notices first, after 10 s; otherwise it runs out after 45 s. systemd then wakes both programs and switches Bluetooth on, even if our script was killed.
- It never starts at boot, so a restart also gives the normal state. No vendor file is changed.
- About every 2 minutes a gap of 2 to 4 s remains, from scans on `wlan1`. `nmcli dev set wlan1 managed no` might remove it; not tried.
- If it cannot start, the session says so and goes on. If it ends early, for example after the hour, the session is not told.
- Back to normal by hand: `systemctl stop sirius-quiet`. Check: `systemctl status sirius-quiet`.
- Install: copy `onboard/sirius-quiet.service` to `/etc/systemd/system/`, then `systemctl daemon-reload`. Do not enable it.

## Standing up after an interrupted session

When a session ends, the helper notes how the dog rests and which run of the vendor's behaviour program is going, in `/run/sirius-helper/left.json`. If the dog then sits or lies, the next session can go on from there without taking over again, so nothing can set off the vendor's reset. The program must ask for it (`prepare(resume=True)`); only `tools/watched_session.py` does, after the camera has agreed with the dog. The helper refuses, and sends nothing, if:

- the pose it was told to hold differs by more than 1 mm or 0.02 rad, or the dog does not keep still for 2 s
- its *measured* tilt differs by more than 5 degrees (median over 1.5 s). The 5 degrees are a first guess
- it moves at all while the tilt is measured
- its robot mode or motor mode is not the same
- the helper on the dog is older than this check (the Mac refuses then)

A session that goes on but moves nothing leaves the note as it was, so that small changes cannot add up. It also refuses if:

- the vendor's behaviour program was started again, because then it is no longer paused
- the battery, the leg temperatures or the balance are not good enough to move
- the last session did not have the dog, or the dog was restarted

The tilt, the two modes and having to ask are new since 2027-01-01 at noon. On the real dog, standing up from sitting and from lying both worked with them. The refusals are only tested on the pretend dog.

**It cannot notice a dog that was moved or turned while level.** If anyone handled the dog, restart it instead.

After a refusal for a change the note is gone, and only a restart helps. Do not use the app or the control panel in between: they can wake the dog's own behaviour.

## Starting without some vendor programs

**In use since the restart on 2027-01-01 at 08:37.** Exactly the ten are gone, the other 23 run, and the dog stood in a pose we know.

The vendor's start script reads one list of 33 programs. `onboard/trim.py` writes a copy without the ten below, and systemd shows that copy to the script (`onboard/sirius-trim.conf`). The vendor's file is not changed. If the list looks different from what we know, for example after a firmware update, everything starts as before.

| Left out | What is lost |
|---|---|
| `picoclaw_gateway`, `picoclaw_bridge_node` | The vendor's AI agent and its skills |
| `ai_interaction_node` | The vendor's AI voice chat |
| `ota_update_node` | Updates from the app or the API |
| `webrtc_streamer_node` | One kind of video streaming; the camera on port 8080 should stay |
| `production_test_node` | Factory tests |
| `network_config_node` | Wi-Fi setup from the phone or the screen, and the hotspot |
| `bluetooth_controller`, `ble_control_server`, `xbox_bluetooth_gamepad` | Xbox controller and phone setup over Bluetooth |

**Way back in:** the service `sirius-rescue` (`onboard/rescue.py`) starts the vendor's network program after 5 minutes without Wi-Fi, and that opens the hotspot. Not yet tested by taking the Wi-Fi away.

| Do, as root | Command |
|---|---|
| Start everything again | `touch /etc/sirius-start-everything`, then restart the dog |
| Back to the short list | `rm /etc/sirius-start-everything`, then restart |
| Remove it | delete `/etc/systemd/system/ros2_launch.service.d/sirius-trim.conf`, `systemctl daemon-reload`, `systemctl disable --now sirius-rescue`, restart |

Do not restart `ros2_launch` by itself to apply a change: it restarts the motor programs. Changing the robot's mode in the app or over the API may start some of these programs again, because the vendor's `lifecycle_manager` has its own list.

## The clock: only Cloudflare

Since 2027-01-01 the dog gets its time from `time.cloudflare.com` and nowhere else.

- `onboard/sirius-time.conf` is installed in `/etc/chrony/conf.d/`, and the four Ubuntu `pool` lines in `/etc/chrony/chrony.conf` are commented out. The original is kept as `/etc/chrony/chrony.conf.before-sirius`.
- The vendor's `/root/run.sh` also set the clock at every start, from four Chinese time servers, or else from web pages. It calls `ntpdate` and stops once that reports success, so `/usr/local/sbin/ntpdate` is a link to `/bin/true`, which is found first. The script is not changed. Its log `/var/log/sirius_time_sync.log` now says "success" for `ntp.aliyun.com` although nothing was asked.
- It still sends one ping to 223.5.5.5 at the start, to see whether there is a network.
- To undo it, as root: `rm /usr/local/sbin/ntpdate /etc/chrony/conf.d/sirius-time.conf`, copy `chrony.conf.before-sirius` back over `chrony.conf`, `systemctl restart chrony`.

## dogbot: Claude Code on the dog

The boot service `dogbot` (`onboard/dogbot.service`) runs Claude Code as the restricted user `claude` inside tmux, named dogbot and with remote control on. It waits up to 2 minutes for the clock to be corrected, then goes on with the last conversation. Tested with a real reboot on 2027-01-01: it started by itself 32 s after boot, and remote control was up within 2 minutes.

| Do | Command, as root on the dog |
|---|---|
| Look at it or type in it | `runuser -u claude -- tmux attach -t dogbot`; leave with Ctrl-B, then D |
| Stop until the next boot | `systemctl stop dogbot` |
| Start or restart | `systemctl restart dogbot` |
| No longer start at boot | `systemctl disable dogbot` |

- `/exit` inside it ends Claude, and the service starts it again after 15 s.
- tmux is the only package added (`apt-get install --no-install-recommends tmux`). Nothing else was upgraded.
- It must not move the dog. Its own rules are in `/home/claude/.claude/CLAUDE.md` on the dog.

## On the dog, as root

| Do | Command |
|---|---|
| Status | `systemctl status sirius-helper` |
| Measured joints: status, turn off | `systemctl status sirius-joints`, `systemctl disable --now sirius-joints` |
| Measured joints: install | copy `onboard/sirius-joints.service` to `/etc/systemd/system/`, `systemctl daemon-reload`, `systemctl enable --now sirius-joints` |
| Log | `journalctl -u sirius-helper` |
| Update after a push to GitHub | `cd /opt/hengbot && git pull --ff-only && systemctl restart sirius-helper` |
| Turn off | `systemctl disable --now sirius-helper` |
| Install | clone the repo to `/opt/hengbot`, copy `onboard/sirius-helper.service` to `/etc/systemd/system/`, `systemctl daemon-reload`, `systemctl enable --now sirius-helper` |
| Remove | turn off, then delete the service file and `/opt/hengbot` |

A firmware update may remove it. That has not been tried.

## Measured joints (`onboard/joints.py`)

*Installed on the dog 2027-01-01, starts at boot.*

- A second small service, `sirius-joints`, listens to `/device_modbus/read_buffer_view` and writes the 14 measured joints to `/run/sirius-joints/now.json`, ten times a second. It sends nothing to the dog.
- It listens only while the helper knocks at the socket `/run/sirius-joints/wish`, so only during a session. Not a file in the helper's folder: with `DynamicUser` and `RuntimeDirectoryPreserve`, systemd hides that from every other service.
- It is separate from the helper so that ROS can neither delay nor break a move. Without it, the helper reports no joints and works as before.
- The helper adds `joints` and `joints_named` to its reports. **They are only for the record. No move depends on them yet.**
- A reading counts as fresh only if something in the block of 85 numbers has changed. The joints alone cannot show that: at rest they stayed the same for 44 s.
- Test with real ROS 2, no dog: see the top of `tests/ros/Dockerfile`.
- On the dog it takes about 5 % of one core during a session, next to nothing otherwise, and 34 MB. It is limited to 20 %.
- Still to see: sitting and lying live, whether moves run as smoothly with it, and a start after a reboot.
