# REST API

Base URL: `http://192.168.2.152:8088/api/v1`. JSON in and out, no authentication. All 110 routes are in [rest-routes.md](rest-routes.md).

The robot's own route map has empty payload schemas, so payloads come from two places:

- **Verified:** seen in a response from this robot on 2026-12-31.
- **Panel:** sent by `tools/sirius-control-panel/sirius-panel.py`, which the user ran successfully. Not every call was checked one by one.

## Response envelope (verified)

```json
{"code":"ok","data":{},"message":"Success","success":true}
```

Failures seen: `conflict` (HTTP 409) and `service_unavailable`, both with `"success": false`. `success: true` means the command was accepted, not that the robot moved.

## Reading state (verified)

| GET | Useful fields | Notes |
|---|---|---|
| `/system/ping` | `message: "pong"` | |
| `/battery/status` | `percentage` (0 to 1), `voltage`, `current`, `temperature` | Ignore `is_charging`; negative `current` means discharging |
| `/motor/status`, `/motor/temperature` | One temperature per leg, `mode_name` | An owner says there is no true motor temperature sensor, so treat these as estimates |
| `/user/robot-mode` | `desktop` or `ground` | |
| `/action/status` | `is_playing`, `file_path`, `status` | |
| `/action/list?limit=1000` | `action_base_path`, `actions[]` | 224 actions; see [actions.md](actions.md) |
| `/transform/status` | `body`, `head`, `foot_points` | Commanded pose, not measured (owner-reported). Standing: `tran_z` 151.5, body pitch -0.05, feet at x ±78, y ±75 |
| `/sensor/imu` | `orientation` quaternion, `angular_velocity` rad/s, `linear_acceleration` m/s² | |
| `/sensor/tof` | `distances_2d`, 4 rows of 4 with `distance_mm` and `valid` | 11 to 2047 mm. 2047 means nothing in range, though `valid` is true. Middle of the last row: 200 to 236 standing, 31 lying, about 1,800 sitting (2027-01-01). Answers in about 5 ms |
| `/vision/gestures`, `/vision/objects` | `count` and a list | |
| `/vision/faces` | | Returned "Face data outdated" with no face in view |
| `/emotion/history` | valence, arousal, `emotion_state`, satiety | About two samples a second over 300 s |
| `/lifecycle/states` | Node names and states | |
| `/logs`, `/logs/{node_name}` | List of logs; plain-text log | Best way to debug and to read the version |
| `/ota/status`, `/ota/config` | `IDLE`; update server and channel | Safe reads |
| `/skill/list` | Empty on this robot | |

Avoid by default: `/ota/check` hangs for about 30 s while the update server is down, and overlapping calls return 409. `/network/saved` may return Wi-Fi credentials, so it was not called.

## Commands (panel)

| POST | Body | Notes |
|---|---|---|
| `/behavior/pause` | `{"paused": true}` | Do this first, or autonomy fights your commands |
| `/behavior/random-action` | `{"enabled": false}` | Sent together with pause |
| `/user/robot-mode` | `{"robot_mode": "ground"}` | `ground` to walk, `desktop` to stay put |
| `/gait/mode` | `{"mode": "slow"}` | `default`, `slow`, `walk`, `gait` (fast), `precision`, `climb` |
| `/gait/move/forward` | `{"speed": 0.45}` | Also `backward`, `left`, `right`, `turn-left`, `turn-right`. Owners resend it every 350 ms. **It does not end by itself:** on 2027-01-01 one command walked on for 1.3 s, until `/gait/stop` |
| `/gait/stop` | `{}` | The only command here that stops walking |
| `/action/play` | `{"file_path": "/root/material/actions/<file>", "torque": 1500}` | Use a torque suited to the action |
| `/action/stop` | `{}` | Stops an action, not walking |
| `/transform/head` | `{"yaw": 10}` or `{"pitch": 10}` | Panel range: yaw ±40, pitch ±30 |
| `/transform/body` | `{"pitch": 5}`, `roll`, `yaw` | Panel range: pitch and roll ±15, yaw ±20 |
| `/vision/detection` | `{"enabled": true}` | Needed before the camera stream sends frames |
| `/motor/torque` | `{"torque": 200}` | 0 to 2047. Low torque can drop the robot |

**Pose units are unresolved.** The panel sends degree-like numbers, but `/transform/status` returns values that look like radians. Test with a small head move and compare.

**Speed** is a fraction, not m/s. Owners report 0.10 marches in place and 0.45 to 0.50 walks. Here 0.45 walked backwards.

**Starting to walk.** The first walk command after a boot can play a reset move of about 2.8 s instead of walking, while `/motor/mode` goes from 0 to 1. A walk can also be accepted and do nothing if it is stopped after 0.8 s. Check that `/transform/status` changes.

## Safe sequence for motion

1. Check battery and `/action/status`.
2. `/behavior/pause` with `true`, and `/behavior/random-action` with `false`.
3. For walking only: `/user/robot-mode` with `ground`.
4. Send commands.
5. In a `finally` block: `/gait/stop`, `/user/robot-mode` with `desktop`, then resume autonomy only if the user wants it.

## Camera

`http://192.168.2.152:8080/video_stream` is MJPEG. Enable vision detection first. Keep to one or two viewers; the panel's author warns that leaked connections can crash the camera node.

## Contract test

`python3 -I tools/sirius-control-panel/test_api.py 192.168.2.152` only sends GETs. Run it after any firmware change. Result on 2.4.5: see [verification-log.md](verification-log.md).

## Action files

`GET /action-file/download?filename=stand_default_lookLeft_brief.avi` returns the file as base64. The name must not include a path. See [control-program.md](control-program.md#reading-action-files).
