# Official SDKs, APIs and developer documentation for the Hengbot Sirius

Research date: 2026-12-31. No robot was contacted and no downloaded code was run.

Evidence labels used on each claim:
- **[SRC]** read directly by me in vendor source, vendor docs or a package registry.
- **[VENDOR]** a vendor claim I could not check in source.
- **[COMM]** measured or written by an independent owner. I read their notes or code; I did not reproduce the result.
- **[INF]** my inference.

**The most important point: there are two incompatible API generations.**

| | Legacy "v1.0 generation" | Current "Sirius Core API 4.0.0" |
|---|---|---|
| Official client | `hengbot-api` 0.1.4 (PyPI/GitHub) | No client library found |
| Transport | `ws://<IP>:10710/getjson` | `ws://<IP>:8765/?audience=web`, REST `http://<IP>:8088/api/v1`, and others |
| Official docs | `python_api` page (marked legacy); WebSocket page retired 2026-08-18 | `user.hengbot.com` portal, offline (HTTP 503) on 2026-12-31 |
| Works on current firmware? | No, per vendor docs and one owner report | Yes, per several owners |

## 1. What official docs, organizations, repos and packages exist?

### Takeaway
One official GitHub organization (`Hengbot-Dynamics`) and one PyPI package (`hengbot-api`, last released 2024-11-28) exist. Both target the retired generation. Current API docs live only on `user.hengbot.com`, which was down for maintenance on the research date.

### Cited Findings

**GitHub organization**
- [SRC] `Hengbot-Dynamics`: created 2023-12-20, 5 public repos, blog field `www.hengbot.com`, contact `tech@hengbot.com`. — [GitHub API](https://api.github.com/orgs/Hengbot-Dynamics)

| Repo | Language | Licence (GitHub) | Stars | Last push | What it is |
|---|---|---|---|---|---|
| [hengbot-api](https://github.com/Hengbot-Dynamics/hengbot-api) | Python | MIT | 3 | 2024-11-28 | Legacy WebSocket SDK, plus `bt/` (Bluetooth/QR provisioning) and `gui/` demos |
| [heng-docs](https://github.com/Hengbot-Dynamics/heng-docs) | Python (as detected) | none | 3 | 2026-11-05 | Docusaurus source of the old manual |
| [MicroPython_Lvgl_Linux](https://github.com/Hengbot-Dynamics/MicroPython_Lvgl_Linux) | Python | none | 3 | 2025-07-28 | LVGL display examples for `v831` and `rdkx3` boards |
| [lv_micropython](https://github.com/Hengbot-Dynamics/lv_micropython) | n/a | NOASSERTION | 1 | 2024-06-06 | MicroPython bindings to LVGL |
| [Sparky-wish-list](https://github.com/Hengbot-Dynamics/Sparky-wish-list) | n/a | Unlicense | 1 | 2023-12-20 | Contents not inspected |

(Repo table source: [GitHub API repo list](https://api.github.com/orgs/Hengbot-Dynamics/repos))

**PyPI**
- [SRC] `hengbot-api`: 13 releases, 0.0.1 (2024-07-09) to 0.1.4 (2024-11-28), MIT, declared dependency `websocket-client` only. — [PyPI JSON](https://pypi.org/pypi/hengbot-api/json)
- [SRC] The 0.1.4 wheel's `hengbot_api/sparky.py` is identical to the GitHub copy after normalizing line endings. — [PyPI](https://pypi.org/project/hengbot-api/0.1.4/)

**Documentation sites**
- [SRC] Old manual: https://hengbot-dynamics.github.io/heng-docs/docs/intro. Its config declares a refresh redirect to `https://user.hengbot.com/en/heng-docs/intro`. — [docusaurus.config.ts](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docusaurus.config.ts)
- [SRC] The retired WebSocket page names the new portal as "The current user documentation portal". — [deploy_your_site.md](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/deploy_your_site.md)
- [SRC] On 2026-12-31 the portal returned HTTP 503 with: "The website is being upgraded and is temporarily unavailable. Service is expected to resume on January 2." — [user.hengbot.com](https://user.hengbot.com/en/heng-docs/intro)
- [COMM] The portal serves "Sirius Core API" version 4.0.0, dated 2026-04-17, without an account. Section 20 documents `TransformService` route by route. Section 20.6 says `attitude_control` is "The Legacy interface, mapped to TransformService.setAttitudeControlAsync", and likewise maps `pose_control` to `setPoseControlAsync`. — [sirius-dev-kit transform notes](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260902_transform.md)
- [SRC, search index only] The indexed portal home page lists a "Sirius Core API" document and a "2.4.8 Version AI Function Registration of Third-party API-KEY" guide. — [user.hengbot.com/en](https://user.hengbot.com/en)
- [SRC] Two live portal URLs are linked from the vendor blog: `/en/heng-docs/user-manual/action-editing` and `/en/heng-docs/user-manual/sirius-usage-temperature`. — [Hengbot blog, 2026-12-13](https://hengbot.com/blogs/news/how-to-program-a-robot-dog)

**Not official, but the best readable source for the current protocol**
- [PHCsubOceana/sirius-dev-kit](https://github.com/PHCsubOceana/sirius-dev-kit): Apache-2.0, v2.9.4, 2026-12-30, measured on firmware 2.5.0 and 2.5.5.
- [dspeers/sirius-control-panel](https://github.com/dspeers/sirius-control-panel): MIT, 2026-07-19, needs firmware 2.4.5+.
- [dspeers/sirius-voice-bridge](https://github.com/dspeers/sirius-voice-bridge): no licence detected, 2026-07-20.
- [phichua/sirius-android](https://github.com/phichua/sirius-android): no licence detected, 2026-09-02, firmware 2.4.3.

### Inferences
- [INF] `hengbot-api` is effectively abandoned: no commit or release for 25 months, across a full protocol change.

### Gaps
- I could not read the Core API 4.0.0 document. **Recheck `user.hengbot.com` after 2 January 2027; it should supersede the community payloads below.** One Wayback Machine query was refused with HTTP 429.
- No Hengbot results on npm, or in Hugging Face models, datasets or spaces (search "hengbot"). PyPI names `hengbot`, `hengbot-sirius` and `hengbot-sdk` do not exist. `sirius-sdk` on PyPI is an unrelated identity project.
- Gitee was **not** checked successfully: its search API returned a 403 firewall page.
- `docs.`, `wiki.`, `developer.`, `dev.`, `support.`, `help.`, `forum.`, `community.`, `api.` and `open.hengbot.com` did not respond.

## 2. What does the SDK expose?

### Takeaway
The official Python SDK covers motion, teach/record, keyframes, torque switches and status only. It has no camera, audio, IMU, touch, display or LLM functions. The current on-robot API is far broader, but is reachable only as raw REST, WebSocket or ROS 2.

### Cited Findings

**2a. Legacy Python SDK (`hengbot_api.sparky`)** — [sparky.py](https://github.com/Hengbot-Dynamics/hengbot-api/blob/main/hengbot_api/sparky.py)

[SRC] `robot_control(ip)` is a thread and context manager:
- `switch_mode(target, end_reset=True)`, `reset()`, `get_status()`, `close()`
- `add_` / `del_` variants of `message_callback`, `error_callback`, `close_callback`, `connected_callback`
- attributes `isconnected`, `battery_percentage`

[SRC] Mode constants and the objects they return:

| Constant | Wire value | Object | Main members |
|---|---|---|---|
| `MODE_CTRL` | `Remote_Control_Mode` | `ctrl_mode` | `movex movey movew moveh tranx trany tranz roll pitch yaw headpitch headyaw speed`, `sync()` |
| `MODE_TEACH` | `Teach_Mode` | `teach_mode` | `start_record(save_path)`, `stop_record()`, `start_play(play_path, speed)`, `set_parameter`, `get_parameter` |
| `MODE_EDIT` | `Edit_Mode` | `edit_mode` | body pose, head, 4 foot points (x/y/z), `acc`, `speed`, `save`, `read`, `play`; sends a keyframe every 10 ms |
| `MODE_WAVE` | sent as `Edit_Mode` | `wave_mode` | `bpm`, `wave_mode`, `positive_ratio`, `amplitude_1..3`, `frequency_1..3`, `phase_1..3` |

- [SRC] Torque control is per limb, not per joint: `AIA_Head`, `AIA_FrontLeft`, `AIA_FrontRight`, `AIA_BackLeft`, `AIA_BackRight`, `AIA_ALL`, with values `Enable`, `Disable`, `Limit`, `UnLimit`. — [sparky.py](https://github.com/Hengbot-Dynamics/hengbot-api/blob/main/hengbot_api/sparky.py)
- [SRC] **Safety:** the vendor warns that `set_parameter` "can disable motor torque and remove the torque limit", so the robot can collapse or move with enough force to injure. — [python_api.md](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/python_api.md)
- [SRC] Documented ranges: `movex`/`movey` in [-1, 1] with a maximum of 0.28 m/s; `movew` maximum 2 rad/s; foot points in millimetres; `tranz` 0 to 141. — [python_api.md](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/python_api.md)

[SRC] Defects found by reading the package:
- The docs use `from hengbot import Sirius`. The current wheel provides `hengbot_api.sparky`; 0.1.3 provided `hengbot.sparky`. I found no `Sirius` module in 0.0.1, 0.1.3 or 0.1.4, so **the docs examples fail on import as written**. The repo README has the right import. — [python_api.md](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/python_api.md), [README](https://github.com/Hengbot-Dynamics/hengbot-api/blob/main/README.md)
- `sparky.py` imports `numpy`, which is not a declared dependency. Install both. — [setup.py](https://github.com/Hengbot-Dynamics/hengbot-api/blob/main/setup.py)
- `battery_percentage` never updates: the status loop writes `batteryPercentage` instead. — [sparky.py](https://github.com/Hengbot-Dynamics/hengbot-api/blob/main/hengbot_api/sparky.py)

**2b. Current on-robot API (Core API 4.0.0)**

[COMM] `GET /api/v1/openapi-map` lists 125 routes on firmware 2.5.5. Its `request_schema` and `response_schema` fields are empty, so it gives paths and purposes but not payloads. — [REST verification, 2026-09-01](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260901_api_v1.md)

| Capability | Endpoint, command or topic | Status |
|---|---|---|
| Walking | WS `gait_control {linear_x, linear_y, angular_z}`; REST `/gait/move/{forward,backward,left,right,turn-left,turn-right} {speed}`, `/gait/stop` | [COMM] works |
| Counted steps | WS `gait_step_move {linear_x, linear_y, angular_z, steps}` | [COMM] works |
| Body and head pose | WS `attitude_control {body_pitch, body_yaw, head_pitch, head_yaw}` (radians) | [COMM] works; `body_roll` did nothing on 2.4.3 |
| Pose and foot points | REST `/transform/{status,body,head,foot-point/*,complete}` | [COMM] GETs answer; `status` returns the *commanded* pose, not a measured one |
| Motors | REST `/motor/torque` (0 to 2047), `/motor/mode` (0 normal, 1 gait, 2 custom) | [COMM] listed in map |
| Built-in actions | WS `ACTION_PLAY`; REST `/action/{list,play,status,stop,stop-all}` | [COMM] works; 224 actions since 2.5.5 |
| Action files | REST `/action-file/{download,upload,rename,delete}` | [COMM] listed in map |
| Camera | WebRTC, signalling on `:8766`; MJPEG at `:8080/video_stream` | [COMM] both used by clients; dev kit marks MJPEG "to be confirmed" |
| Vision | event `vision-detection` (body, head, face, skeletons) at about 30 Hz; REST `/vision/{gestures,objects,faces}` | [COMM] `faces` returned 503 when tested |
| IMU | REST `/sensor/imu` | [COMM] works; returns a quaternion |
| ToF distance | REST `/sensor/tof` (4x4 grid) | [COMM] **no valid data on 2.5.5**; worked on 2.4.8 and earlier |
| Touch | `touch_tap` inside `behavior-status` events | [COMM] event only |
| Audio | WS `USER_SET_NODE_PARAMETER` on `wmix_audio_player_node` / `audio_volume`; REST `/hardware/audio/record/control` | [COMM] volume frame captured; recording only listed |
| Display | ROS services `/lvgl_gui_node/play_gif`, `/play_lottie` (240x284 screen) | [COMM] works; eye layers over UDP do not |
| LEDs | UDP `:8768` `{"head_led": [...], "body_led": [...]}` | [COMM] works |
| LLM and character | REST `/ai/character`, `/ai/credentials`, `/ai/credentials/status` | [COMM] listed in map |
| Agent skills | REST `/skill/{list,deploy,execute,config}` ("picoclaw") | [COMM] listed, not exercised |
| Behaviour trees | REST `/tree/{list,get,save,delete,reload}` | [COMM] listed, not exercised |

(Table sources: [API reference](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/sirius-api-fr.md), [REST verification](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260901_api_v1.md), [control panel source](https://github.com/dspeers/sirius-control-panel/blob/main/sirius-panel.py), [sirius-android README](https://github.com/phichua/sirius-android), [ToF note](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260901_tof_coupe.md))

- [COMM] **ROS 2:** the robot runs Ubuntu 22.04 with ROS 2 Humble and CycloneDDS, about 30 nodes and 130 topics. Useful topics: `/gait_generation_trot/cmd_vel` (`geometry_msgs/Twist`, normalized), `/kinematics/ik_subscriber/head_euler_follow` (`geometry_msgs/Point`, radians), `/state_sensor/imu_onbody/imu_publisher/imu_data`, `/action_player/current_posture`. Custom types are in `sirius_msg`. — [API reference](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/sirius-api-fr.md), [ROS inventory](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/ros-inventory.txt)
- [COMM] ROS environment on the robot:
```bash
source /opt/ros/humble/setup.bash && source /root/sirius_ros2/install/setup.bash
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
[ -f /root/cyclonedds.xml ] && export CYCLONEDDS_URI=file:///root/cyclonedds.xml
```
  — [API reference, section 11](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/sirius-api-fr.md)

**2c. Motion editor and visual tools**
- [VENDOR] Editing an action needs Windows or Linux, a USB-C cable, Blender 4.3.2, Hengbot's project files and plug-ins, and basic Python. — [Hengbot blog, 2026-12-13](https://hengbot.com/blogs/news/how-to-program-a-robot-dog)
- [SRC] The older Blender tutorial demonstrates Blender 4.2.2 and exports a `.txt` keyframe file via `240823_udp_motions.py`. It says to download an "engineering package"; I found no download link in the page. — [blender_user.md](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/blender_user.md)
- [COMM] A vendor-hosted web console offers Material Manager, Inner World, System Update, Node Management, Gait Debug, Group Dance, Net Debug, Behavior Tree and Timeline Editor. The page is served from Hengbot's server and then connects to the robot on port 8765. — [firmware changelog notes](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/firmware-changelog-fr.md)
- [COMM] Action files are RIFF/AVI containers carrying JSON motion frames at 100 fps, and the player accepts hand-written ones. — [sirius-dev-kit README](https://github.com/PHCsubOceana/sirius-dev-kit)

### Inferences
- [INF] The behaviour-tree editor (vendor release note for 2.5.2/2.5.3) is the nearest thing to visual programming. I found no block-based tool.

### Gaps
- **No URDF or MJCF found.** Checked: file lists of `hengbot-api`, `heng-docs` and `MicroPython_Lvgl_Linux`, GitHub repo and code search for "hengbot", Hugging Face, and web search.
- Units for POST `/transform/head` and `/body` are unresolved. The control panel sends slider values up to ±40, which look like degrees, while `/transform/status` returns values that look like radians. Confirm this before sending anything.

## 3. Transport, protocol, ports and authentication

### Takeaway
Current firmware uses JSON over WebSocket on 8765 plus REST on 8088, with no authentication reported. I found no gRPC or ZMQ interface.

### Cited Findings

| Port | Protocol | Purpose | Evidence |
|---|---|---|---|
| 10710 | WebSocket `/getjson` | Legacy SDK | [SRC] in SDK; [COMM] closed on 2.4.3 |
| 8765 | WebSocket `/?audience=web` | Main commands and events | [COMM] |
| 8766 | WebSocket | WebRTC signalling | [COMM] |
| 8088 | HTTP `/api/v1` | REST, firmware 2.4.5+ | [COMM] |
| 8080 | HTTP `/video_stream` | MJPEG camera | [COMM] |
| 8768 | UDP | Keyframes and LEDs | [COMM] |
| 22 | SSH as root | ROS 2 access | [COMM] |
| 5173 | HTTP `/action-control` | Robot-hosted web UI | [SRC, search index] [portal home](https://user.hengbot.com/en) |

(Sources: [sparky.py](https://github.com/Hengbot-Dynamics/hengbot-api/blob/main/hengbot_api/sparky.py), [API reference](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/sirius-api-fr.md), [control panel README](https://github.com/dspeers/sirius-control-panel), [sirius-android README](https://github.com/phichua/sirius-android))

- [COMM] Request and response envelope on 8765:
```json
{"type":"request","request_type":"<NAME>","request_id":"<id>","data":{}}
{"type":"response","request_id":"<id>","success":true,"code":"ok","data":{},"error":""}
```
  — [API reference, section 2.1](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/sirius-api-fr.md)
- [COMM] **Command names depend on firmware.** On 2.5.x most are uppercase (`ACTION_PLAY`, `USER_SET_ROBOT_MODE`, `BEHAVIOR_SET_PAUSE`); `gait_control`, `gait_step_move`, `attitude_control`, `self_recover` and `set_motion_mode` are lowercase only. — [API reference, section 2.2](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/sirius-api-fr.md)
- [COMM] On 2.4.3 uppercase names are all rejected; use `play_motion`, `set_robot_mode`, `set_behavior_pause`, `get_actions`. — [sirius-android README](https://github.com/phichua/sirius-android)
- [COMM] No authentication: anyone on the same Wi-Fi can drive the robot. — [sirius-android README](https://github.com/phichua/sirius-android), [sirius-dev-kit README](https://github.com/PHCsubOceana/sirius-dev-kit)
- [COMM] Root SSH is enabled with one factory password shared by every unit. The author withholds it, and notes that vendor update tools expect the original value. — [explorations360](https://explorations360.com/en/sirius)
- [VENDOR] "Never expose a robot's local ports to the public internet." A network stop is not an emergency stop, and `ACTION_STOP_ALL` does not stop the gait (`GAIT_STOP` does). — [deploy_your_site.md](https://github.com/Hengbot-Dynamics/heng-docs/blob/main/docs/tutorial-basics/deploy_your_site.md)
- [COMM, relaying vendor release notes] Firmware 2.5.4 beta (2026-08-01) added app remote control with QR, SoftAP and BLE provisioning, plus WebRTC and MQTT. — [firmware changelog notes](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/firmware-changelog-fr.md)

### Inferences
- [INF] Put the robot on an isolated network segment, since nothing on it checks who is sending commands.

### Gaps
- I found no public MQTT broker, topic or credential details, and no documented USB programming protocol.

## 4. Minimal working program and required versions

### Takeaway
Check the firmware first. On 2.4.5 or newer, use REST on 8088 or WebSocket on 8765. The official Python SDK is useful only if port 10710 is open.

### Cited Findings

**Version requirements**
- [COMM] REST on 8088 needs firmware 2.4.5 or newer. — [control panel README](https://github.com/dspeers/sirius-control-panel)
- [COMM] As of 2026-08-30, the newest stable release was 2.4.8 (2026-07-17). The highest beta was 2.5.5 (2026-08-03), and a later 2.4-branch beta, 2.4.10, is dated 2026-08-07. — [firmware changelog notes](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/firmware-changelog-fr.md)
- [SRC] The legacy WebSocket guide was written for system image `hzwl831-m2dock-20240621`. — [page before retirement, commit c97c1c3](https://github.com/Hengbot-Dynamics/heng-docs/blob/c97c1c3/docs/tutorial-basics/deploy_your_site.md)

**Preconditions on current firmware** [COMM]
1. Put the robot on the floor with clear space. Nothing on it reliably detects a table edge.
2. Read its IP from the head screen. Use the Wi-Fi line, not the hotspot line (`192.168.233.1`).
3. After power-on, swipe up on the head screen; remote commands do not wake it the first time.
4. Pause autonomous behaviour, or it overrides your commands.
5. Switch from the default `desktop` mode to `ground` before walking.
6. Speeds are fractions in [-1, 1], not m/s. About 0.10 marches on the spot; 0.45 to 0.50 walks.
7. Play actions at `priority: 5`.

— [API reference](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/sirius-api-fr.md), [sirius-android README](https://github.com/phichua/sirius-android)

**Step 1, read-only check** (paths from [test_api.py](https://github.com/dspeers/sirius-control-panel/blob/main/test_api.py) and the [control panel source](https://github.com/dspeers/sirius-control-panel/blob/main/sirius-panel.py))
```bash
curl http://<IP>:8088/api/v1/system/ping
curl http://<IP>:8088/api/v1/ota/check          # data.current_version
curl http://<IP>:8088/api/v1/battery/status     # percentage is a 0-1 ratio
curl http://<IP>:8088/api/v1/openapi-map        # routes this firmware offers
```

**Step 2, minimal motion program.** [INF] I assembled this from the message shapes cited above. **It has not been run against a robot.** It uses uppercase names, so it is for 2.5.x-style firmware.
```python
# pip install websocket-client
import json, time, uuid, websocket

IP = "<robot-ip>"
ws = websocket.create_connection(f"ws://{IP}:8765/?audience=web", timeout=6)

def request(name, data=None):
    rid = uuid.uuid4().hex[:12]
    ws.send(json.dumps({"type": "request", "request_type": name,
                        "request_id": rid, "data": data or {}}))
    while True:                       # skip pushed events
        msg = json.loads(ws.recv())
        if msg.get("type") == "response" and msg.get("request_id") == rid:
            return msg

STAND = "/root/material/actions/stand_default_returnPosition_brief.avi"
try:
    print(request("BATTERY_GET_STATUS"))
    request("BEHAVIOR_SET_PAUSE", {"paused": True})
    request("ACTION_PLAY", {"file_path": STAND, "loop": False,
                            "priority": 5, "torque": 2047})
    time.sleep(3)
    request("USER_SET_ROBOT_MODE", {"robot_mode": "ground"})
    request("gait_control", {"linear_x": 0.45, "linear_y": 0, "angular_z": 0})
    time.sleep(1)
finally:
    request("gait_control", {"linear_x": 0, "linear_y": 0, "angular_z": 0})
    request("USER_SET_ROBOT_MODE", {"robot_mode": "desktop"})
    request("BEHAVIOR_SET_PAUSE", {"paused": False})
    ws.close()
```

**REST equivalent as used by a working client** [COMM]: `POST /behavior/pause {"paused":true}`, `POST /user/robot-mode {"robot_mode":"ground"}`, then `POST /gait/move/forward {"speed":...}` repeated every 350 ms, then `POST /gait/stop {}`. — [control panel source](https://github.com/dspeers/sirius-control-panel/blob/main/sirius-panel.py)

**Legacy official example, quoted from the vendor README** (v1.0 generation only; it makes the robot walk in circles at full `movex`)
```python
from hengbot_api import sparky
# set IP
IP = '192.168.8.139'
def test_circles(ip, timeout = 10):
    import time
    # connect through ip
    with sparky.robot_control(ip) as robot:
        # switch to control mode and return to control mode operation object
        ctrl = robot.switch_mode(sparky.MODE_CTRL)
        # wait for readiness
        time.sleep(0.5)
        # make it turn in circles
        ctrl.movex = 1
        ctrl.movew = 0.5
        ctrl.headyaw = 1
        ctrl.speed = ctrl.SPEED_NORMAL
        # synchronized to Sparky
        ctrl.sync()
        time.sleep(timeout)
test_circles(IP)
```
— [hengbot-api README](https://github.com/Hengbot-Dynamics/hengbot-api/blob/main/README.md). Install with `pip install hengbot-api numpy`.

### Inferences
- [INF] `success: true` is weak evidence. The dev kit found that `attitude_control` replies are identical whether or not the robot moves, so check physically. ([source](https://github.com/PHCsubOceana/sirius-dev-kit/blob/main/docs/VERIF_MACHINE_20260902_attitude.md))

### Gaps
- What happens if the link drops mid-`gait_control` is not documented in anything I read. Assume the robot may keep walking.
- Whether 2.4.5 to 2.4.10 use uppercase or lowercase names is not established. The dev kit guesses that uppercase arrived in 2.4.5.
- I found no evidence on firmware released after early August 2026.

## 5. Promised by the vendor but not found released

### Takeaway
The simulator is confirmed unreleased by Hengbot's own December 2026 blog. A C/C++ SDK, and ROS 2 material for the EDU edition, are advertised, but I found no public release of either.

### Cited Findings
- [VENDOR] **Simulator: not released.** "Yes, once Hengbot opens access to the Sirius simulator." — [Hengbot blog, 2026-12-13](https://hengbot.com/blogs/news/how-to-program-a-robot-dog)
- [VENDOR] **C/C++:** the product page advertises "Code-Friendly: Python/C/C++". — [Hengbot product page](https://hengbot.com/pages/hengbot-sirius-ai-dog-robot)
- [SRC] No repo in the vendor organization is a C/C++ SDK for Sirius. — [GitHub organization](https://github.com/Hengbot-Dynamics)
- [VENDOR, via press] **EDU edition ($1,059):** "Sirius Creator Studio Pro | Masterpiece Edition", a developer access licence, direct expert support, a private developer group, and ROS 2 C/C++ and Python APIs. — [CNX Software, 2025-08-04](https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/)
- [COMM] A backer asked where the EDU material was; Hengbot replied with an apology and EDU materials (undated). — [mia-cat review, updated 2026-11-30](https://mia-cat.com/en/pet-robot/hengbot-sirius-review/)
- [COMM] **Performance API and `sirius_robot_sdk`:** described in a vendor bundle, but all eleven `POST /performance/*` routes return 404 and the SDK file is absent from the robot. — [explorations360](https://explorations360.com/en/sirius)
- [COMM] **Mobile app:** one developer wrote their own Android app "because the official app never shipped a working build" (2026-09-02). — [sirius-android README](https://github.com/phichua/sirius-android)

### Inferences
- [INF] EDU materials may be delivered privately, so "not found publicly" does not mean "never delivered".
- [INF] "Open source" in press coverage is not supported by the public repos: I found no firmware, ROS packages, robot model or hardware files there.

### Gaps
- Kickstarter's campaign and updates pages returned HTTP 403, so original promises and stretch goals are unverified.
- I could not establish whether Creator Studio Pro has shipped as a standalone download.

## 6. Name collisions and unreliable sources

### Takeaway
Several "Sirius" results are unrelated, and one fan wiki shows SDK code that does not match the package.

### Cited Findings
- [SRC] "Sparky" (哮天) is the SDK's name for the robot. A January 2025 docs commit is titled "sparky update Sirius". — [heng-docs history](https://github.com/Hengbot-Dynamics/heng-docs/commits/main)
- [SRC] siriuswiki.com, a fan site, shows `from hengbot import Sirius; dog = Sirius(ip=...)`. No such class exists in the package versions I checked. — [siriuswiki.com/developers](https://siriuswiki.com/developers)

### Inferences
- [INF] The documented v1.0 generation is probably the earlier Sparky hardware: the legacy guide names a V831 image and the old spec comment lists a Cortex-A7, while Sirius is reported to use a Sunrise X3. A Sirius bought in 2025-2026 is therefore unlikely to accept the legacy SDK.

### Gaps
- The vendor does not state which hardware units count as "v1.0 generation".
