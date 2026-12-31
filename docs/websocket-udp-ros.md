# WebSocket, UDP and ROS 2

Nothing on this page has been used on this robot. It is owner-reported, mostly from [sirius-dev-kit](https://github.com/PHCsubOceana/sirius-dev-kit) on 2.5.x. Prefer [REST](rest-api.md) unless you need pushed events or streaming.

## WebSocket, port 8765 (open here)

`ws://192.168.2.152:8765/?audience=web`

```json
{"type":"request","request_type":"USER_GET_ROBOT_MODE","request_id":"r1","data":{}}
{"type":"response","request_id":"r1","success":true,"code":"ok","data":{},"error":""}
```

The socket also pushes events, so match replies by `request_id`.

| Firmware | Command names |
|---|---|
| 2.4.3 | Lowercase only: `play_motion`, `set_robot_mode`, `set_behavior_pause`, `get_actions` |
| **2.4.5 (this robot)** | **Unknown.** The dev kit guesses uppercase arrived in 2.4.5 |
| 2.5.x | Mostly uppercase: `ACTION_PLAY`, `USER_SET_ROBOT_MODE`, `BEHAVIOR_SET_PAUSE`, `BATTERY_GET_STATUS` |

Lowercase on 2.5.x: `gait_control`, `gait_step_move`, `attitude_control`, `self_recover`, `set_motion_mode`.

To settle it, send the read-only `BATTERY_GET_STATUS` and `USER_GET_ROBOT_MODE`.

| Command | Data |
|---|---|
| `gait_control` | `linear_x`, `linear_y`, `angular_z` from -1 to 1; zeros to stop |
| `gait_step_move` | Same plus `steps`; a limited move |
| `attitude_control` | `body_pitch`, `body_yaw`, `head_pitch`, `head_yaw` in radians |
| `ACTION_PLAY` | `file_path`, `loop`, `priority: 5`, `torque` |

Events include `vision-detection` (about 30 Hz) and `behavior-status`, which carries `touch_tap`.

## UDP, port 8768

LEDs: `{"head_led": [...], "body_led": [...]}`. Also accepts pose keyframes.

## ROS 2 Humble (over SSH)

About 30 nodes and 130 topics. Setup is in [connect.md](connect.md).

- `/gait_generation_trot/cmd_vel`: `geometry_msgs/Twist`, normalized
- `/kinematics/ik_subscriber/head_euler_follow`: `geometry_msgs/Point`, radians
- `/state_sensor/imu_onbody/imu_publisher/imu_data`
- `/action_player/current_posture`
- Face screen services: `/lvgl_gui_node/play_gif`, `/lvgl_gui_node/play_lottie` (240x284)

## Action files

RIFF/AVI containers holding JSON motion frames at 100 fps. The dev kit has a compiler, and its author says the robot plays hand-made files.
